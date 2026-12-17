"""Evaluate an experimental 60-class MobileNetV3-Small checkpoint on test/val split."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

PROJECT_ROOT = Path(__file__).resolve().parents[4]
MAX_IMAGE_PIXELS = 40_000_000
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.ml.pipeline.metrics import compute_classification_metrics, write_metrics_artifacts
from backend.app.ml.pipeline.train_60class import build_mobilenetv3_60, choose_device, make_letterbox_transform
from backend.app.dataset_tools.batch_collector import classify_license
from backend.app.dataset_tools.quality.deduplication import compute_hashes

COMMERCIAL_LICENSE_GROUPS = {"CC0", "CC-BY", "CC-BY-SA"}


class EvalSplitDataset(Dataset):
    def __init__(
        self,
        manifest_path: Path,
        split: str,
        transform: Any,
        class_names: list[str],
        scientific_names: list[str],
        min_per_class: int = 1,
    ) -> None:
        if split not in {"val", "test"}:
            raise ValueError(f"Evaluation split must be 'val' or 'test', got {split!r}")
        self.samples: list[tuple[Path, int]] = []
        self.transform = transform
        keys_by_split: dict[str, dict[str, set[str]]] = {
            name: {"md5": set(), "path": set(), "group": set()}
            for name in ("train", "val", "test")
        }
        seen_unique_keys: dict[str, dict[str, str]] = {"md5": {}, "path": {}}
        class_counts = [0] * len(class_names)
        project_root = PROJECT_ROOT.resolve()
        with manifest_path.open("r", newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                row_split = row.get("split", "")
                if row_split not in keys_by_split:
                    raise ValueError(f"Unknown split name {row_split!r}")
                try:
                    class_index = int(row["class_index"])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"Invalid class_index for {row.get('image_path')}") from exc
                if not 0 <= class_index < len(class_names):
                    raise ValueError(f"class_index out of range for {row.get('image_path')}")
                if row.get("class_name") != class_names[class_index]:
                    raise ValueError(f"Class label/order mismatch for {row.get('image_path')}")
                if row.get("scientific_name") != scientific_names[class_index]:
                    raise ValueError(f"Scientific-name/order mismatch for {row.get('image_path')}")

                group, reason = classify_license(row.get("exact_license", ""), row.get("source_dataset", ""))
                if (
                    group not in COMMERCIAL_LICENSE_GROUPS
                    or row.get("license_category") != "open_commercial"
                    or (row.get("commercial_use_allowed") or "").strip().lower() != "true"
                ):
                    raise ValueError(
                        f"Unverified commercial license for {row.get('image_path')}: "
                        f"{reason or row.get('exact_license')}"
                    )

                expected_md5 = (row.get("md5") or "").strip().lower()
                image_rel_path = (row.get("image_path") or "").strip()
                source_group = (row.get("source_group_id") or "").strip()
                if not expected_md5 or not image_rel_path or not source_group:
                    raise ValueError(f"Missing md5, image_path, or source_group_id for manifest row {row}")
                keys_by_split[row_split]["md5"].add(expected_md5)
                keys_by_split[row_split]["path"].add(image_rel_path)
                keys_by_split[row_split]["group"].add(source_group)
                for key, value in (("md5", expected_md5), ("path", image_rel_path)):
                    previous_split = seen_unique_keys[key].get(value)
                    if previous_split is not None:
                        raise RuntimeError(
                            f"Repeated {key} in manifest ({previous_split} and {row_split}): {value}"
                        )
                    seen_unique_keys[key][value] = row_split
                if row_split != split:
                    continue

                rel = Path(image_rel_path)
                if rel.is_absolute() or ".." in rel.parts:
                    raise ValueError(f"Unsafe image path: {row['image_path']!r}")
                abs_path = (project_root / rel).resolve()
                try:
                    abs_path.relative_to(project_root)
                except ValueError as exc:
                    raise ValueError(f"Image path escapes project: {row['image_path']!r}") from exc
                if not abs_path.is_file():
                    raise FileNotFoundError(f"Missing eval image: {abs_path}")
                try:
                    with Image.open(abs_path) as image:
                        width, height = image.size
                        if width * height > MAX_IMAGE_PIXELS:
                            raise ValueError(
                                f"Image exceeds {MAX_IMAGE_PIXELS} pixel limit: {image_rel_path}"
                            )
                        image.load()
                    actual_md5, _sha256, _dhash = compute_hashes(abs_path)
                except Exception as exc:
                    raise ValueError(f"Invalid evaluation image {image_rel_path}: {exc}") from exc
                if actual_md5 != expected_md5:
                    raise ValueError(f"Image MD5 does not match manifest: {image_rel_path}")
                if row.get("width") and int(row["width"]) != width:
                    raise ValueError(f"Image width does not match manifest: {image_rel_path}")
                if row.get("height") and int(row["height"]) != height:
                    raise ValueError(f"Image height does not match manifest: {image_rel_path}")
                self.samples.append((abs_path, class_index))
                class_counts[class_index] += 1

        for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
            for key in ("md5", "path", "group"):
                overlap = keys_by_split[a][key] & keys_by_split[b][key]
                if overlap:
                    raise RuntimeError(f"Leakage detected between {a} and {b} on {key}: {len(overlap)} items")
        missing = [class_names[i] for i, count in enumerate(class_counts) if count < min_per_class]
        if missing:
            raise ValueError(
                f"{split} split lacks at least {min_per_class} sample(s) for classes: {', '.join(missing)}"
            )

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        path, label = self.samples[idx]
        with Image.open(path) as img:
            tensor = self.transform(img)
        return tensor, label


def evaluate_checkpoint(
    checkpoint_path: Path,
    split_manifest: Path,
    output_dir: Path,
    split: str = "test",
    batch_size: int = 16,
    max_batches: int | None = None,
) -> dict[str, Any]:
    if not checkpoint_path.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint_path}")

    ckpt = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if ckpt.get("num_classes") != 60:
        raise ValueError(f"Expected 60-class checkpoint, found num_classes={ckpt.get('num_classes')}")
    mapping_path = split_manifest.parent / "class_mapping.json"
    if not mapping_path.is_file():
        raise FileNotFoundError(f"class_mapping.json missing alongside {split_manifest}")
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    if len(mapping) != 60 or any(entry.get("class_index") != i for i, entry in enumerate(mapping)):
        raise ValueError("class_mapping.json must contain sequential class indices 0..59")
    class_names = [entry["common_name"] for entry in mapping]
    canonical_path = PROJECT_ROOT / "backend/app/data/canonical_herbs_data.json"
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
    if len(canonical) != 60 or any(
        mapping[i].get(field) != canonical[i].get(field)
        for i in range(60)
        for field in ("common_name", "scientific_name")
    ):
        raise ValueError("Split class mapping does not match canonical 60-class order")
    scientific_names = [entry["scientific_name"] for entry in mapping]
    checkpoint_names = ckpt.get("class_names")
    if len(class_names) != 60 or checkpoint_names != class_names:
        raise ValueError("Checkpoint class_names do not exactly match split class_mapping.json order")

    device = choose_device()
    model = build_mobilenetv3_60(pretrained=False, num_classes=60).to(device)
    model.load_state_dict(ckpt["model_state_dict"], strict=True)
    model.eval()

    if split == "test" and max_batches is not None:
        raise ValueError("Partial test evaluation is disabled; use the complete held-out test split")
    ds = EvalSplitDataset(
        split_manifest,
        split=split,
        transform=make_letterbox_transform(train=False),
        class_names=class_names,
        scientific_names=scientific_names,
    )
    if len(ds) == 0:
        raise ValueError(f"No samples found for split={split!r} in {split_manifest}")
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=0)

    logits_list: list[torch.Tensor] = []
    targets_list: list[torch.Tensor] = []
    with torch.no_grad():
        for b_idx, (images, targets) in enumerate(loader):
            images = images.to(device)
            logits_list.append(model(images).cpu())
            targets_list.append(targets)
            if max_batches is not None and (b_idx + 1) >= max_batches:
                break

    metrics = compute_classification_metrics(
        torch.cat(logits_list, dim=0),
        torch.cat(targets_list, dim=0),
        class_names,
    )
    metrics["split"] = split
    metrics["checkpoint_path"] = str(checkpoint_path)
    metrics["split_manifest"] = str(split_manifest)
    json_path, csv_path = write_metrics_artifacts(metrics, output_dir, prefix=f"eval_{split}")
    metrics["report_json"] = str(json_path)
    metrics["per_class_csv"] = str(csv_path)
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate experimental 60-class MobileNetV3-Small.")
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--split-manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--split", choices=["val", "test"], default="test")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-batches", type=int, default=None)
    args = parser.parse_args()
    if args.split == "test" and args.max_batches is not None:
        parser.error("--max-batches is only allowed for validation; never evaluate a partial test split")

    metrics = evaluate_checkpoint(
        checkpoint_path=args.checkpoint,
        split_manifest=args.split_manifest,
        output_dir=args.output_dir,
        split=args.split,
        batch_size=args.batch_size,
        max_batches=args.max_batches,
    )
    summary = {k: v for k, v in metrics.items() if k != "per_class"}
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
