"""Staged, guarded trainer for a future experimental 60-class run.

This is separate from ``train_60class.py`` so the Dec 17 baseline run remains
reproducible from its original code and its artifacts remain untouched. The
trainer reads train/validation only; test data is reserved for final evaluation.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.nn.modules.batchnorm import _BatchNorm
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.dataset_tools.batch_collector import classify_license
from backend.app.dataset_tools.quality.deduplication import compute_hashes, hamming_distance
from backend.app.ml.pipeline.metrics import compute_classification_metrics
from backend.app.ml.pipeline.train_60class import (
    DEFAULT_EXPERIMENTS_DIR,
    DEFAULT_SPLIT_MANIFEST,
    IMAGENET_MEAN,
    IMAGENET_STD,
    INPUT_SIZE,
    PADDING_RGB,
    build_mobilenetv3_60,
    choose_device,
)

NUM_CLASSES = 60
MAX_IMAGE_PIXELS = 40_000_000
COMMERCIAL_LICENSE_GROUPS = {"CC0", "CC-BY", "CC-BY-SA"}
FINE_TUNE_FEATURE_START = 10


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_class_mapping(split_manifest: Path) -> list[dict[str, Any]]:
    """Check the split mapping's order against the canonical 60 classes."""
    mapping_path = split_manifest.parent / "class_mapping.json"
    canonical_path = PROJECT_ROOT / "backend/app/data/canonical_herbs_data.json"
    if not mapping_path.is_file():
        raise FileNotFoundError(f"class_mapping.json missing alongside {split_manifest}")
    if not canonical_path.is_file():
        raise FileNotFoundError(f"Canonical class data missing: {canonical_path}")

    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
    if len(mapping) != NUM_CLASSES or len(canonical) != NUM_CLASSES:
        raise ValueError(f"Expected {NUM_CLASSES} classes in both mapping and canonical data")

    for index, (entry, expected) in enumerate(zip(mapping, canonical)):
        if entry.get("class_index") != index:
            raise ValueError(f"Class map index {entry.get('class_index')} appears at position {index}")
        for field in ("common_name", "scientific_name"):
            if entry.get(field) != expected.get(field):
                raise ValueError(
                    f"Class mapping mismatch at index {index}, field {field}: "
                    f"{entry.get(field)!r} != {expected.get(field)!r}"
                )
    return mapping


def _valid_commercial_license(row: dict[str, str]) -> tuple[bool, str]:
    group, reason = classify_license(row.get("exact_license", ""), row.get("source_dataset", ""))
    if group not in COMMERCIAL_LICENSE_GROUPS:
        return False, reason or f"license group {group!r} is not commercial-compatible"
    if row.get("license_category") != "open_commercial":
        return False, f"license_category is {row.get('license_category')!r}"
    if (row.get("commercial_use_allowed") or "").strip().lower() != "true":
        return False, "commercial_use_allowed is not True"
    return True, ""


def audit_training_split(
    split_manifest: Path,
    min_train_per_class: int = 20,
    min_val_per_class: int = 3,
    verify_images: bool = True,
) -> dict[str, Any]:
    """Preflight only train/val rows; never opens or scores test images."""
    split_manifest = split_manifest.resolve()
    if not split_manifest.is_file():
        raise FileNotFoundError(f"Split manifest not found: {split_manifest}")
    class_mapping = load_class_mapping(split_manifest)
    class_names = [row["common_name"] for row in class_mapping]
    project_root = PROJECT_ROOT.resolve()
    errors: list[str] = []
    samples: dict[str, list[dict[str, Any]]] = {"train": [], "val": []}
    class_counts: dict[str, Counter[int]] = {"train": Counter(), "val": Counter()}
    seen_path: dict[str, str] = {}
    seen_md5: dict[str, str] = {}
    dhashes: list[tuple[str, str, str]] = []
    groups_by_split: dict[str, dict[str, set[str]]] = {
        split: defaultdict(set) for split in ("train", "val", "test")
    }

    with split_manifest.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {
            "split", "class_index", "class_name", "scientific_name", "image_path",
            "md5", "source_group_id", "exact_license", "license_category",
            "commercial_use_allowed", "source_dataset",
        }
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Split manifest missing required columns: {sorted(missing)}")

        for line_number, row in enumerate(reader, start=2):
            split = row.get("split", "")
            if split not in groups_by_split:
                errors.append(f"line {line_number}: unknown split {split!r}")
                continue
            try:
                class_index = int(row["class_index"])
            except (TypeError, ValueError):
                errors.append(f"line {line_number}: invalid class_index")
                continue
            if not 0 <= class_index < NUM_CLASSES:
                errors.append(f"line {line_number}: class_index {class_index} outside 0..59")
                continue
            mapping_entry = class_mapping[class_index]
            if row.get("class_name") != mapping_entry["common_name"]:
                errors.append(f"line {line_number}: class_name disagrees with class_index {class_index}")
            if row.get("scientific_name") != mapping_entry["scientific_name"]:
                errors.append(f"line {line_number}: scientific_name disagrees with class_index {class_index}")

            license_ok, license_reason = _valid_commercial_license(row)
            if not license_ok:
                errors.append(f"line {line_number}: unverified commercial license: {license_reason}")

            image_path_text = (row.get("image_path") or "").strip()
            rel_path = Path(image_path_text)
            if rel_path.is_absolute() or ".." in rel_path.parts:
                errors.append(f"line {line_number}: unsafe image path {image_path_text!r}")
                continue
            image_path = (project_root / rel_path).resolve()
            try:
                image_path.relative_to(project_root)
            except ValueError:
                errors.append(f"line {line_number}: resolved image path escapes project")
                continue
            if not image_path_text:
                errors.append(f"line {line_number}: missing image_path")
                continue

            expected_md5 = (row.get("md5") or "").strip().lower()
            if not expected_md5:
                errors.append(f"line {line_number}: missing manifest MD5")
            elif expected_md5 in seen_md5:
                errors.append(f"line {line_number}: exact duplicate image also on {seen_md5[expected_md5]}")
            else:
                seen_md5[expected_md5] = split
            if image_path_text in seen_path:
                errors.append(f"line {line_number}: duplicate path also on {seen_path[image_path_text]}")
            else:
                seen_path[image_path_text] = split
            group = (row.get("source_group_id") or "").strip()
            if not group:
                errors.append(f"line {line_number}: missing source_group_id")
            else:
                groups_by_split[split][group].add(split)

            expected_folder = mapping_entry["common_name"].replace(" ", "_")
            if len(rel_path.parts) < 3 or rel_path.parts[2] != expected_folder:
                errors.append(f"line {line_number}: image folder disagrees with class {mapping_entry['common_name']}")

            if split == "test":
                # Check test metadata for license/mapping/leakage only. Never open its images here.
                continue
            if not image_path.is_file():
                errors.append(f"line {line_number}: image missing: {image_path_text}")
                continue

            try:
                with Image.open(image_path) as image:
                    width, height = image.size
                    if width * height > MAX_IMAGE_PIXELS:
                        errors.append(
                            f"line {line_number}: image exceeds {MAX_IMAGE_PIXELS} pixel limit"
                        )
                        continue
                    if verify_images:
                        image.load()
                if verify_images and row.get("width") and int(row["width"]) != width:
                    errors.append(f"line {line_number}: manifest width mismatch")
                if verify_images and row.get("height") and int(row["height"]) != height:
                    errors.append(f"line {line_number}: manifest height mismatch")
            except Exception as exc:
                errors.append(f"line {line_number}: invalid image: {type(exc).__name__}: {exc}")
                continue

            actual_md5, _sha256, actual_dhash = compute_hashes(image_path)
            if expected_md5 and actual_md5 != expected_md5:
                errors.append(f"line {line_number}: MD5 does not match split manifest")
            expected_dhash = (row.get("dhash") or "").strip().lower()
            if not actual_dhash:
                errors.append(f"line {line_number}: perceptual dHash could not be computed")
            if expected_dhash and actual_dhash != expected_dhash:
                errors.append(f"line {line_number}: dHash does not match split manifest")
            if actual_dhash:
                dhashes.append((split, actual_dhash, image_path_text))

            sample = {"path": image_path, "class_index": class_index}
            samples[split].append(sample)
            class_counts[split][class_index] += 1

    for index, name in enumerate(class_names):
        train_count = class_counts["train"][index]
        val_count = class_counts["val"][index]
        if train_count < min_train_per_class:
            errors.append(f"class {name}: train count {train_count} < required {min_train_per_class}")
        if val_count < min_val_per_class:
            errors.append(f"class {name}: validation count {val_count} < required {min_val_per_class}")

    split_names = ("train", "val", "test")
    for index, split_a in enumerate(split_names):
        for split_b in split_names[index + 1:]:
            group_leak = set(groups_by_split[split_a]) & set(groups_by_split[split_b])
            if group_leak:
                errors.append(f"{split_a}/{split_b} source-group leakage: {len(group_leak)} groups")
    near_duplicates = []
    for index, (split_a, hash_a, path_a) in enumerate(dhashes):
        for split_b, hash_b, path_b in dhashes[index + 1:]:
            if hamming_distance(hash_a, hash_b) <= 4:
                near_duplicates.append((split_a, path_a, split_b, path_b))
    if near_duplicates:
        errors.append(f"dHash near-duplicate pairs (distance <= 4): {len(near_duplicates)}")

    return {
        "ok": not errors,
        "class_names": class_names,
        "class_mapping": class_mapping,
        "samples": samples,
        "class_counts": {
            split: {class_names[i]: class_counts[split][i] for i in range(NUM_CLASSES)}
            for split in ("train", "val")
        },
        "errors": errors,
        "train_samples": len(samples["train"]),
        "val_samples": len(samples["val"]),
    }


def make_staged_transform(train: bool) -> transforms.Compose:
    def fit(image: Image.Image) -> Image.Image:
        from PIL import ImageOps
        if image.mode != "RGB":
            image = image.convert("RGB")
        return ImageOps.pad(
            image,
            (INPUT_SIZE, INPUT_SIZE),
            method=Image.Resampling.BILINEAR,
            color=PADDING_RGB,
            centering=(0.5, 0.5),
        )

    ops: list[Any] = [fit]
    if train:
        ops.extend([
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomAffine(
                degrees=12,
                translate=(0.04, 0.04),
                scale=(0.92, 1.08),
                interpolation=transforms.InterpolationMode.BILINEAR,
                fill=PADDING_RGB,
            ),
            transforms.ColorJitter(brightness=0.10, contrast=0.10, saturation=0.10),
        ])
    ops.extend([
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])
    return transforms.Compose(ops)


class ValidatedSplitDataset(Dataset):
    def __init__(self, samples: list[dict[str, Any]], transform: Any) -> None:
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[torch.Tensor, int]:
        path, label = self.samples[index]["path"], self.samples[index]["class_index"]
        with Image.open(path) as image:
            tensor = self.transform(image.copy())
        return tensor, label


def freeze_batch_norm_stats(model: nn.Module) -> None:
    """Keep small training batches from corrupting pretrained BN running stats."""
    for module in model.modules():
        if isinstance(module, _BatchNorm):
            module.eval()


def configure_trainable_stage(model: nn.Module, stage: str) -> None:
    for parameter in model.features.parameters():
        parameter.requires_grad = False
    for parameter in model.classifier.parameters():
        parameter.requires_grad = True
    if stage == "finetune":
        if len(model.features) <= FINE_TUNE_FEATURE_START:
            raise ValueError("Unexpected MobileNetV3-Small feature layout")
        for block in model.features[FINE_TUNE_FEATURE_START:]:
            for parameter in block.parameters():
                parameter.requires_grad = True
    elif stage != "head":
        raise ValueError(f"Unknown training stage {stage!r}")


def capped_inverse_sqrt_weights(class_counts: dict[str, int], cap: float = 4.0) -> torch.Tensor:
    counts = [int(class_counts[name]) for name in class_counts]
    if not counts or min(counts) <= 0:
        raise ValueError("Class weights require a positive training sample count for every class")
    max_count = max(counts)
    weights = torch.tensor([min((max_count / n) ** 0.5, cap) for n in counts], dtype=torch.float32)
    return weights / weights.mean()


def _train_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    max_batches: int | None = None,
) -> float:
    model.train()
    freeze_batch_norm_stats(model)
    losses: list[float] = []
    for batch_index, (images, targets) in enumerate(loader):
        images, targets = images.to(device), targets.to(device)
        optimizer.zero_grad(set_to_none=True)
        logits = model(images)
        loss = criterion(logits, targets)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.item()))
        if max_batches is not None and batch_index + 1 >= max_batches:
            break
    return sum(losses) / max(1, len(losses))


def _validate(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    class_names: list[str],
    max_batches: int | None = None,
) -> tuple[float, dict[str, Any]]:
    model.eval()
    logits_all: list[torch.Tensor] = []
    targets_all: list[torch.Tensor] = []
    losses: list[float] = []
    with torch.inference_mode():
        for batch_index, (images, targets) in enumerate(loader):
            logits = model(images.to(device))
            losses.append(float(criterion(logits, targets.to(device)).item()))
            logits_all.append(logits.cpu())
            targets_all.append(targets.cpu())
            if max_batches is not None and batch_index + 1 >= max_batches:
                break
    metrics = compute_classification_metrics(torch.cat(logits_all), torch.cat(targets_all), class_names)
    return sum(losses) / max(1, len(losses)), metrics


def train_staged(
    split_manifest: Path = DEFAULT_SPLIT_MANIFEST,
    output_dir: Path | None = None,
    run_name: str = "mobilenetv3_60class_staged",
    head_epochs: int = 5,
    finetune_epochs: int = 25,
    batch_size: int = 16,
    lr_head: float = 1e-3,
    lr_backbone: float = 1e-5,
    weight_decay: float = 1e-3,
    min_train_per_class: int = 20,
    min_val_per_class: int = 3,
    early_stopping_patience: int = 6,
    seed: int = 42,
    pretrained: bool = True,
    max_batches: int | None = None,
) -> dict[str, Any]:
    if head_epochs < 1 or finetune_epochs < 1 or batch_size < 2:
        raise ValueError("head/fine-tune epochs must be positive and batch_size must be at least 2")
    if output_dir is None:
        output_dir = DEFAULT_EXPERIMENTS_DIR / run_name
    output_dir = output_dir.resolve()
    experiments_root = DEFAULT_EXPERIMENTS_DIR.resolve()
    try:
        output_dir.relative_to(experiments_root)
    except ValueError as exc:
        raise ValueError(f"Experimental output must stay under {experiments_root}") from exc
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Refusing to overwrite existing experiment output: {output_dir}")

    audit = audit_training_split(
        split_manifest=split_manifest,
        min_train_per_class=min_train_per_class,
        min_val_per_class=min_val_per_class,
    )
    if not audit["ok"]:
        details = "\n".join(f"- {message}" for message in audit["errors"])
        raise ValueError(f"Training preflight failed; no training started:\n{details}")

    seed_everything(seed)
    class_names = audit["class_names"]
    train_ds = ValidatedSplitDataset(audit["samples"]["train"], make_staged_transform(train=True))
    val_ds = ValidatedSplitDataset(audit["samples"]["val"], make_staged_transform(train=False))
    generator = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0, generator=generator)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    device = choose_device()
    model = build_mobilenetv3_60(pretrained=pretrained, num_classes=NUM_CLASSES).to(device)
    weights = capped_inverse_sqrt_weights(audit["class_counts"]["train"]).to(device)
    criterion = nn.CrossEntropyLoss(weight=weights)

    split_manifest = split_manifest.resolve()
    class_mapping_path = split_manifest.parent / "class_mapping.json"
    run_config = {
        "run_name": run_name,
        "model": "mobilenet_v3_small",
        "num_classes": NUM_CLASSES,
        "device": str(device),
        "pretrained": pretrained,
        "seed": seed,
        "head_epochs": head_epochs,
        "finetune_epochs_max": finetune_epochs,
        "batch_size": batch_size,
        "max_batches": max_batches,
        "lr_head": lr_head,
        "lr_backbone": lr_backbone,
        "weight_decay": weight_decay,
        "min_train_per_class": min_train_per_class,
        "min_val_per_class": min_val_per_class,
        "early_stopping_patience": early_stopping_patience,
        "selection_metric": "validation_macro_f1",
        "class_weighting": "capped_inverse_sqrt",
        "augmentation": "horizontal_flip; affine(12deg, 4pct translate, 0.92-1.08 scale, padding-color fill); mild color jitter",
        "batch_norm_running_stats": "frozen",
        "split_manifest": str(split_manifest),
        "split_sha256": file_sha256(split_manifest),
        "class_mapping": str(class_mapping_path),
        "class_mapping_sha256": file_sha256(class_mapping_path),
        "train_samples": audit["train_samples"],
        "val_samples": audit["val_samples"],
        "class_counts": audit["class_counts"],
        "class_names": class_names,
        "class_weights": {
            name: round(float(weight), 8)
            for name, weight in zip(class_names, weights.detach().cpu().tolist())
        },
    }

    history: list[dict[str, Any]] = []
    best_val_f1 = -1.0
    best_epoch: int | None = None
    best_val_accuracy = 0.0
    stale_finetune_epochs = 0
    checkpoint_path = output_dir / "best_60class_staged.pt"
    output_dir.mkdir(parents=True, exist_ok=True)

    def run_stage(stage: str, epochs: int) -> bool:
        nonlocal best_val_f1, best_epoch, best_val_accuracy, stale_finetune_epochs
        configure_trainable_stage(model, stage)
        if stage == "head":
            groups = [{"params": model.classifier.parameters(), "lr": lr_head}]
            scheduler_min_lr: float | list[float] = max(lr_head * 0.01, 1e-7)
        else:
            backbone_params = [p for p in model.features.parameters() if p.requires_grad]
            groups = [
                {"params": backbone_params, "lr": lr_backbone},
                {"params": model.classifier.parameters(), "lr": lr_head / 10.0},
            ]
            scheduler_min_lr = [max(lr_backbone * 0.01, 1e-7), max(lr_head / 100.0, 1e-7)]
        optimizer = torch.optim.AdamW(groups, weight_decay=weight_decay)
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode="max", factor=0.5, patience=2, min_lr=scheduler_min_lr
        )

        for epoch_in_stage in range(1, epochs + 1):
            train_loss = _train_epoch(model, train_loader, criterion, optimizer, device, max_batches)
            val_loss, val_metrics = _validate(model, val_loader, criterion, device, class_names, max_batches)
            val_f1 = float(val_metrics["macro_f1"])
            scheduler.step(val_f1)
            global_epoch = len(history) + 1
            record = {
                "epoch": global_epoch,
                "stage": stage,
                "epoch_in_stage": epoch_in_stage,
                "train_loss": round(train_loss, 6),
                "val_loss": round(val_loss, 6),
                "val_top1_accuracy": val_metrics["top1_accuracy"],
                "val_macro_f1": val_f1,
                "val_num_classes_with_support": val_metrics["num_classes_with_support"],
                "learning_rates": [group["lr"] for group in optimizer.param_groups],
            }
            history.append(record)
            improved = val_f1 > best_val_f1
            meaningful_improvement = val_f1 > best_val_f1 + 0.002
            if improved:
                best_val_f1 = val_f1
                best_epoch = global_epoch
                best_val_accuracy = float(val_metrics["top1_accuracy"])
                torch.save(
                    {
                        "model": "mobilenet_v3_small",
                        "num_classes": NUM_CLASSES,
                        "pretrained": pretrained,
                        "epoch": global_epoch,
                        "stage": stage,
                        "val_macro_f1": best_val_f1,
                        "val_top1_accuracy": best_val_accuracy,
                        "class_names": class_names,
                        "split_sha256": run_config["split_sha256"],
                        "run_config": run_config,
                        "model_state_dict": model.state_dict(),
                    },
                    checkpoint_path,
                )

            if stage == "finetune":
                if meaningful_improvement:
                    stale_finetune_epochs = 0
                else:
                    stale_finetune_epochs += 1
                if stale_finetune_epochs >= early_stopping_patience:
                    return False
        return True

    run_stage("head", head_epochs)
    run_stage("finetune", finetune_epochs)

    summary = {
        **run_config,
        "best_epoch": best_epoch,
        "best_val_macro_f1": best_val_f1,
        "val_top1_accuracy_at_best_f1": best_val_accuracy,
        "best_val_accuracy_any_epoch": max((r["val_top1_accuracy"] for r in history), default=0.0),
        "epochs_run": len(history),
        "history": history,
        "checkpoint_path": str(checkpoint_path),
    }
    (output_dir / "training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight or train a staged experimental 60-class model.")
    parser.add_argument("--split-manifest", type=Path, default=DEFAULT_SPLIT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--run-name", type=str, default="mobilenetv3_60class_staged")
    parser.add_argument("--head-epochs", type=int, default=5)
    parser.add_argument("--finetune-epochs", type=int, default=25)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr-head", type=float, default=1e-3)
    parser.add_argument("--lr-backbone", type=float, default=1e-5)
    parser.add_argument("--weight-decay", type=float, default=1e-3)
    parser.add_argument("--min-train-per-class", type=int, default=20)
    parser.add_argument("--min-val-per-class", type=int, default=3)
    parser.add_argument("--patience", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-pretrained", action="store_true")
    parser.add_argument("--max-batches", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--validate-only", action="store_true", help="Audit train/val inputs without constructing a model")
    args = parser.parse_args()

    if args.validate_only:
        report = audit_training_split(
            args.split_manifest,
            min_train_per_class=args.min_train_per_class,
            min_val_per_class=args.min_val_per_class,
        )
        print(json.dumps({k: v for k, v in report.items() if k not in {"samples", "class_mapping"}}, indent=2))
        return 0 if report["ok"] else 2

    summary = train_staged(
        split_manifest=args.split_manifest,
        output_dir=args.output_dir,
        run_name=args.run_name,
        head_epochs=args.head_epochs,
        finetune_epochs=args.finetune_epochs,
        batch_size=args.batch_size,
        lr_head=args.lr_head,
        lr_backbone=args.lr_backbone,
        weight_decay=args.weight_decay,
        min_train_per_class=args.min_train_per_class,
        min_val_per_class=args.min_val_per_class,
        early_stopping_patience=args.patience,
        seed=args.seed,
        pretrained=not args.no_pretrained,
        max_batches=args.max_batches,
    )
    print(json.dumps({k: v for k, v in summary.items() if k not in {"history", "class_names"}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
