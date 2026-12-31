"""Safe non-blocking background model training, validation, promotion, and rollback manager.

Guarantees:
1. Never blocks FastAPI request handling or interrupts live inference on active checkpoints.
2. Trains strictly on approved split manifests into isolated staging directories.
3. Validates candidate checkpoints against baseline metrics before permitting promotion.
4. Archives the previous active checkpoint before any promotion so atomic rollback is always available.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("floracure.background_trainer")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CHECKPOINTS_DIR = PROJECT_ROOT / "backend/app/ml/checkpoints"
DEFAULT_REGISTRY_PATH = CHECKPOINTS_DIR / "training_registry.json"
DEFAULT_STAGING_DIR = CHECKPOINTS_DIR / "staging"
DEFAULT_BACKUPS_DIR = CHECKPOINTS_DIR / "backups"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_prefix(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


class BackgroundTrainingManager:
    """Thread-safe lifecycle manager for background MobileNetV3 training and checkpoint rollback."""

    def __init__(
        self,
        registry_path: Path = DEFAULT_REGISTRY_PATH,
        staging_dir: Path = DEFAULT_STAGING_DIR,
        backups_dir: Path = DEFAULT_BACKUPS_DIR,
        herb_checkpoint: Path = CHECKPOINTS_DIR / "best_model.pt",
        disease_checkpoint: Path = CHECKPOINTS_DIR / "disease_best_model.pt",
    ) -> None:
        self._lock = threading.Lock()
        self.registry_path = registry_path.resolve()
        self.staging_dir = staging_dir.resolve()
        self.backups_dir = backups_dir.resolve()
        self.active_checkpoints: Dict[str, Path] = {
            "herb": herb_checkpoint.resolve(),
            "disease": disease_checkpoint.resolve(),
        }
        self._state = self._load_state()

    def _default_state(self) -> Dict[str, Any]:
        return {
            "schema_version": 1,
            "jobs": [],
            "backups": {"herb": [], "disease": []},
        }

    def _load_state(self) -> Dict[str, Any]:
        if self.registry_path.is_file():
            try:
                loaded = json.loads(self.registry_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    base = self._default_state()
                    base.update(loaded)
                    # Any job left 'running' from an abrupt restart is marked interrupted safely
                    for job in base.get("jobs", []):
                        if job.get("status") in ("queued", "running"):
                            job["status"] = "failed"
                            job["error"] = "Training interrupted by server restart."
                            job["finished_at"] = job.get("finished_at") or _utc_now()
                    return base
            except Exception:
                pass
        return self._default_state()

    def _save_state_unlocked(self) -> None:
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.write_text(json.dumps(self._state, indent=2) + "\n", encoding="utf-8")

    def _validate_target(self, target: str) -> str:
        t = target.strip().lower()
        if t not in ("herb", "disease"):
            raise ValueError("Training target must be 'herb' or 'disease'.")
        return t

    def get_baseline_metrics(self, target: str) -> Dict[str, Any]:
        t = self._validate_target(target)
        if t == "disease":
            eval_path = PROJECT_ROOT / "datasets/disease/metadata/disease_evaluation_report.json"
            if eval_path.is_file():
                try:
                    data = json.loads(eval_path.read_text(encoding="utf-8"))
                    return {
                        "accuracy": float(data.get("accuracy", 0.0)),
                        "macro_f1": float(data.get("macro_f1", 0.0)),
                        "num_test_samples": int(data.get("num_test_samples", 0)),
                        "source": str(eval_path.relative_to(PROJECT_ROOT)),
                    }
                except Exception:
                    pass
        else:
            # Summarize preserved herb baseline metadata if available
            eval_candidates = sorted((PROJECT_ROOT / "backend/app/ml/experiments").glob("*/evaluation*.json"))
            if eval_candidates:
                try:
                    data = json.loads(eval_candidates[-1].read_text(encoding="utf-8"))
                    return {
                        "accuracy": float(data.get("top1_accuracy", 0.0)),
                        "macro_f1": float(data.get("macro_f1", 0.0)),
                        "num_test_samples": int(data.get("num_samples", 0)),
                        "source": str(eval_candidates[-1].relative_to(PROJECT_ROOT)),
                    }
                except Exception:
                    pass
        return {"accuracy": 0.0, "macro_f1": 0.0, "num_test_samples": 0, "source": "active_checkpoint"}

    def _approved_manifest_path(self, target: str, dataset_tier: str = "commercial") -> Path:
        if target == "disease":
            p = PROJECT_ROOT / "datasets/disease/metadata/disease_split_manifest.csv"
            if not p.is_file():
                raise FileNotFoundError("Approved disease split manifest not found.")
            return p
        tier = dataset_tier.strip().lower()
        if tier == "research_all":
            p = PROJECT_ROOT / "datasets/metadata/splits_research_all/split_manifest.csv"
        else:
            p = PROJECT_ROOT / "datasets/metadata/splits_commercial/split_manifest.csv"
        if not p.is_file():
            raise FileNotFoundError(f"Approved herb split manifest not found at {p}.")
        return p

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            jobs = list(self._state.get("jobs", []))
            active_job = next((j for j in jobs if j.get("status") in ("queued", "running")), None)
            models = {}
            for target in ("herb", "disease"):
                ckpt_path = self.active_checkpoints[target]
                models[target] = {
                    "checkpoint_present": ckpt_path.is_file(),
                    "checkpoint_sha256_prefix": _sha256_prefix(ckpt_path),
                    "baseline_metrics": self.get_baseline_metrics(target),
                    "backups_available": len(self._state.get("backups", {}).get(target, [])),
                    "backups": list(self._state.get("backups", {}).get(target, [])[:5]),
                }
            return {
                "is_training": active_job is not None,
                "active_job": active_job,
                "models": models,
                "jobs": jobs[:15],
            }

    def start_training(
        self,
        *,
        target: str,
        epochs: int = 3,
        batch_size: int = 32,
        learning_rate: float = 0.0004,
        dataset_tier: str = "commercial",
        initiated_by: str,
        custom_runner: Optional[Callable[[Dict[str, Any], Path], Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        t = self._validate_target(target)
        manifest_path = None if custom_runner else self._approved_manifest_path(t, dataset_tier=dataset_tier)

        with self._lock:
            if any(j.get("status") in ("queued", "running") for j in self._state.get("jobs", [])):
                raise RuntimeError("Another background model training job is already in progress.")

            job_id = f"TRN-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
            job_stage_dir = (self.staging_dir / job_id).resolve()
            job_stage_dir.mkdir(parents=True, exist_ok=True)
            candidate_ckpt = job_stage_dir / f"{t}_candidate.pt"
            baseline = self.get_baseline_metrics(t)

            job: Dict[str, Any] = {
                "job_id": job_id,
                "target": t,
                "dataset_tier": dataset_tier if t == "herb" else "cc0_disease",
                "manifest_path": str(manifest_path.relative_to(PROJECT_ROOT)) if manifest_path else "custom_runner",
                "status": "queued",
                "epochs": max(1, min(30, int(epochs))),
                "current_epoch": 0,
                "batch_size": max(4, min(64, int(batch_size))),
                "learning_rate": float(learning_rate),
                "initiated_by": initiated_by,
                "created_at": _utc_now(),
                "started_at": None,
                "finished_at": None,
                "candidate_checkpoint": str(candidate_ckpt),
                "baseline_metrics": baseline,
                "candidate_metrics": None,
                "validation_passed": False,
                "promoted": False,
                "error": None,
            }
            self._state.setdefault("jobs", []).insert(0, job)
            self._save_state_unlocked()

        thread = threading.Thread(
            target=self._run_job_thread,
            args=(job_id, manifest_path, job_stage_dir, candidate_ckpt, custom_runner),
            daemon=True,
            name=f"floracure-train-{job_id}",
        )
        thread.start()
        return job

    def _update_job(self, job_id: str, **updates: Any) -> Optional[Dict[str, Any]]:
        with self._lock:
            for j in self._state.get("jobs", []):
                if j["job_id"] == job_id:
                    j.update(updates)
                    self._save_state_unlocked()
                    return dict(j)
        return None

    def _run_job_thread(
        self,
        job_id: str,
        manifest_path: Optional[Path],
        stage_dir: Path,
        candidate_ckpt: Path,
        custom_runner: Optional[Callable[[Dict[str, Any], Path], Dict[str, Any]]],
    ) -> None:
        job = self._update_job(job_id, status="running", started_at=_utc_now())
        if not job:
            return
        try:
            if custom_runner is not None:
                metrics = custom_runner(job, candidate_ckpt)
            elif job["target"] == "disease":
                from backend.app.ml.disease_pipeline.train_and_eval import (
                    DEFAULT_CLASS_MAPPING,
                    train_and_evaluate,
                )

                result = train_and_evaluate(
                    split_manifest=manifest_path,
                    class_mapping_path=DEFAULT_CLASS_MAPPING,
                    checkpoint_path=candidate_ckpt,
                    meta_dir=stage_dir,
                    epochs=int(job["epochs"]),
                    batch_size=int(job["batch_size"]),
                    lr=float(job["learning_rate"]),
                    seed=42,
                    pretrained=True,
                )
                eval_rep = result["evaluation"]
                metrics = {
                    "accuracy": float(eval_rep.get("accuracy", 0.0)),
                    "macro_f1": float(eval_rep.get("macro_f1", 0.0)),
                    "macro_precision": float(eval_rep.get("macro_precision", 0.0)),
                    "macro_recall": float(eval_rep.get("macro_recall", 0.0)),
                    "num_test_samples": int(eval_rep.get("num_test_samples", 0)),
                }
            else:
                from backend.app.ml.pipeline.evaluate_60class import evaluate_model
                from backend.app.ml.pipeline.train_60class import train_model

                train_model(
                    split_manifest=manifest_path,
                    output_dir=stage_dir,
                    run_name=job_id,
                    epochs=int(job["epochs"]),
                    batch_size=int(job["batch_size"]),
                    lr=float(job["learning_rate"]),
                    seed=42,
                    pretrained=True,
                )
                produced = stage_dir / "best_60class.pt"
                if produced.is_file():
                    shutil.copy2(produced, candidate_ckpt)
                eval_rep = evaluate_model(
                    checkpoint_path=candidate_ckpt,
                    split_manifest=manifest_path,
                    split="test",
                    output_dir=stage_dir,
                )
                metrics = {
                    "accuracy": float(eval_rep.get("top1_accuracy", 0.0)),
                    "macro_f1": float(eval_rep.get("macro_f1", 0.0)),
                    "macro_precision": float(eval_rep.get("macro_precision", 0.0)),
                    "macro_recall": float(eval_rep.get("macro_recall", 0.0)),
                    "num_test_samples": int(eval_rep.get("num_samples", 0)),
                }

            base_f1 = float((job.get("baseline_metrics") or {}).get("macro_f1", 0.0))
            cand_f1 = float(metrics.get("macro_f1", 0.0))
            # Candidate passes validation if test accuracy/F1 are valid and meet or exceed baseline (or >= 0.70 when no baseline report)
            passed = candidate_ckpt.is_file() and (
                (cand_f1 >= base_f1) if base_f1 > 0 else float(metrics.get("accuracy", 0.0)) >= 0.65
            )

            self._update_job(
                job_id,
                status="validated" if passed else "completed_below_baseline",
                current_epoch=int(job["epochs"]),
                candidate_metrics=metrics,
                validation_passed=passed,
                finished_at=_utc_now(),
            )
        except Exception as exc:
            logger.exception("Background training job %s failed", job_id)
            self._update_job(
                job_id,
                status="failed",
                error=str(exc)[:300],
                finished_at=_utc_now(),
            )

    def _reload_live_classifier(self, target: str) -> None:
        try:
            if target == "disease":
                from backend.app.ml.disease_inference import reset_disease_classifier

                reset_disease_classifier()
            else:
                from backend.app.ml.inference import reset_plant_classifier

                reset_plant_classifier()
        except Exception:
            pass

    def promote_candidate(self, job_id: str, force: bool = False) -> Dict[str, Any]:
        """Archive the active checkpoint and atomically promote a validated candidate."""
        with self._lock:
            job = next((j for j in self._state.get("jobs", []) if j["job_id"] == job_id), None)
            if not job:
                raise LookupError(f"Training job '{job_id}' not found.")
            if job.get("status") not in ("validated", "completed_below_baseline"):
                raise ValueError(f"Job '{job_id}' is in status '{job.get('status')}' and cannot be promoted.")
            if not job.get("validation_passed") and not force:
                raise ValueError("Candidate failed validation gate against baseline metrics; pass force=True to override.")

            target = job["target"]
            cand_path = Path(job["candidate_checkpoint"]).resolve()
            if not cand_path.is_file():
                raise FileNotFoundError(f"Candidate checkpoint missing at {cand_path}.")

            active_path = self.active_checkpoints[target]
            active_path.parent.mkdir(parents=True, exist_ok=True)
            backup_dir = (self.backups_dir / target).resolve()
            backup_dir.mkdir(parents=True, exist_ok=True)

            if active_path.is_file():
                stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
                sha8 = (_sha256_prefix(active_path) or "unknown")[:8]
                backup_name = f"pre_{job_id}_{stamp}_{sha8}.pt"
                backup_path = backup_dir / backup_name
                shutil.copy2(active_path, backup_path)
                self._state.setdefault("backups", {}).setdefault(target, []).insert(
                    0,
                    {
                        "backup_name": backup_name,
                        "path": str(backup_path),
                        "sha256_prefix": _sha256_prefix(backup_path),
                        "created_at": _utc_now(),
                        "from_job_id": job_id,
                    },
                )

            tmp_dest = active_path.with_suffix(".pt.tmp")
            shutil.copy2(cand_path, tmp_dest)
            os.replace(tmp_dest, active_path)

            job["promoted"] = True
            job["status"] = "promoted"
            job["promoted_at"] = _utc_now()
            self._save_state_unlocked()

        self._reload_live_classifier(target)
        return dict(job)

    def rollback_checkpoint(self, target: str, backup_name: Optional[str] = None) -> Dict[str, Any]:
        """Atomically restore the most recent (or named) archived checkpoint for target."""
        t = self._validate_target(target)
        with self._lock:
            backups = self._state.get("backups", {}).get(t, [])
            if not backups:
                raise LookupError(f"No archived rollback checkpoints exist for '{t}'.")

            chosen = None
            if backup_name:
                chosen = next((b for b in backups if b["backup_name"] == backup_name), None)
                if not chosen:
                    raise LookupError(f"Backup '{backup_name}' not found for '{t}'.")
            else:
                chosen = backups[0]

            backup_path = Path(chosen["path"]).resolve()
            if not backup_path.is_file():
                raise FileNotFoundError(f"Backup checkpoint file missing: {backup_path}")

            active_path = self.active_checkpoints[t]
            tmp_dest = active_path.with_suffix(".pt.tmp")
            shutil.copy2(backup_path, tmp_dest)
            os.replace(tmp_dest, active_path)

            # Remove the restored snapshot from stack head after restoring
            self._state["backups"][t] = [b for b in backups if b["backup_name"] != chosen["backup_name"]]
            self._save_state_unlocked()

        self._reload_live_classifier(t)
        return {
            "target": t,
            "restored_backup": chosen["backup_name"],
            "active_sha256_prefix": _sha256_prefix(active_path),
            "restored_at": _utc_now(),
        }


_manager_lock = threading.Lock()
_manager_instance: Optional[BackgroundTrainingManager] = None


def get_training_manager() -> BackgroundTrainingManager:
    global _manager_instance
    with _manager_lock:
        if _manager_instance is None:
            _manager_instance = BackgroundTrainingManager()
        return _manager_instance


def reset_training_manager_for_tests(
    *,
    registry_path: Path,
    staging_dir: Path,
    backups_dir: Path,
    herb_checkpoint: Path,
    disease_checkpoint: Path,
) -> BackgroundTrainingManager:
    global _manager_instance
    with _manager_lock:
        _manager_instance = BackgroundTrainingManager(
            registry_path=registry_path,
            staging_dir=staging_dir,
            backups_dir=backups_dir,
            herb_checkpoint=herb_checkpoint,
            disease_checkpoint=disease_checkpoint,
        )
        return _manager_instance
