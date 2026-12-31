"""Train and evaluate an independent MobileNetV3-Small plant disease classifier.

- Strictly trains on ``train`` and tunes/selects best checkpoint on ``val`` only.
- Evaluates strictly once on the held-out ``test`` split using the saved best checkpoint.
- Uses Apple Silicon MPS when available, CUDA if available, otherwise CPU.
- Never reads, modifies, or overwrites ``backend/app/ml/checkpoints/best_model.pt``.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from pathlib import Path
from typing import Any

import torch
from PIL import Image, ImageOps
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.ml.pipeline.metrics import compute_classification_metrics

HERB_PRODUCTION_CHECKPOINT = (PROJECT_ROOT / "backend/app/ml/checkpoints/best_model.pt").resolve()
DEFAULT_DISEASE_CHECKPOINT = (PROJECT_ROOT / "backend/app/ml/checkpoints/disease_best_model.pt").resolve()
DEFAULT_SPLIT_MANIFEST = PROJECT_ROOT / "datasets/disease/metadata/disease_split_manifest.csv"
DEFAULT_CLASS_MAPPING = PROJECT_ROOT / "datasets/disease/metadata/disease_class_mapping.json"
DEFAULT_META_DIR = PROJECT_ROOT / "datasets/disease/metadata"

INPUT_SIZE = 224
PADDING_RGB = (124, 116, 104)
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def seed_everything(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)


def choose_device(requested: str = "auto") -> torch.device:
    req = requested.strip().lower()
    if req == "mps":
        if not torch.backends.mps.is_available():
            raise RuntimeError("MPS device requested, but torch.backends.mps.is_available() is False")
        return torch.device("mps")
    if req == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA device requested, but torch.cuda.is_available() is False")
        return torch.device("cuda")
    if req == "cpu":
        return torch.device("cpu")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def make_disease_transform(train: bool) -> transforms.Compose:
    def letterbox(img: Image.Image) -> Image.Image:
        if img.mode != "RGB":
            img = img.convert("RGB")
        return ImageOps.pad(
            img,
            (INPUT_SIZE, INPUT_SIZE),
            method=Image.Resampling.BILINEAR,
            color=PADDING_RGB,
            centering=(0.5, 0.5),
        )

    ops: list[Any] = [letterbox]
    if train:
        ops.extend(
            [
                transforms.RandomHorizontalFlip(p=0.5),
                transforms.RandomVerticalFlip(p=0.25),
                transforms.RandomRotation(degrees=20),
                transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
            ]
        )
    ops.extend(
        [
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )
    return transforms.Compose(ops)


class DiseaseSplitDataset(Dataset):
    """Dataset loader constrained to a single verified split ('train', 'val', or 'test')."""

    def __init__(self, manifest_path: Path, split: str, transform: Any) -> None:
        if split not in {"train", "val", "test"}:
            raise ValueError(f"Unsupported split {split!r}")
        self.split = split
        self.transform = transform
        self.samples: list[tuple[Path, int]] = []

        with manifest_path.open("r", newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row["split"] != split:
                    continue
                rel = Path(row["image_path"])
                if rel.is_absolute() or ".." in rel.parts:
                    raise ValueError(f"Unsafe relative image_path: {row['image_path']!r}")
                abs_path = (PROJECT_ROOT / rel).resolve()
                if not abs_path.is_file():
                    raise FileNotFoundError(f"Disease split image missing: {abs_path}")
                self.samples.append((abs_path, int(row["class_id"])))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        path, label = self.samples[idx]
        with Image.open(path) as img:
            tensor = self.transform(img)
        return tensor, label


def build_disease_mobilenetv3(num_classes: int, pretrained: bool = True) -> nn.Module:
    weights = MobileNet_V3_Small_Weights.DEFAULT if pretrained else None
    model = mobilenet_v3_small(weights=weights)
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(in_features, num_classes)
    return model


def _compute_confusion_matrix(targets: torch.Tensor, preds: torch.Tensor, num_classes: int) -> list[list[int]]:
    matrix = [[0] * num_classes for _ in range(num_classes)]
    for t_val, p_val in zip(targets.tolist(), preds.tolist()):
        matrix[int(t_val)][int(p_val)] += 1
    return matrix


def evaluate_checkpoint_on_test(
    checkpoint_path: Path,
    split_manifest: Path = DEFAULT_SPLIT_MANIFEST,
    meta_dir: Path = DEFAULT_META_DIR,
    batch_size: int = 32,
    device_name: str = "auto",
) -> dict[str, Any]:
    """Load saved best checkpoint and evaluate strictly on the held-out 'test' split."""
    device = choose_device(device_name)
    ckpt = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    class_names: list[str] = ckpt["class_names"]
    num_classes = len(class_names)

    model = build_disease_mobilenetv3(num_classes=num_classes, pretrained=False)
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device)
    model.eval()

    test_ds = DiseaseSplitDataset(split_manifest, "test", make_disease_transform(train=False))
    if len(test_ds) == 0:
        raise ValueError("Held-out test split is empty")
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    logits_list: list[torch.Tensor] = []
    targets_list: list[torch.Tensor] = []
    with torch.no_grad():
        for images, targets in test_loader:
            logits = model(images.to(device))
            logits_list.append(logits.cpu())
            targets_list.append(targets.cpu())

    all_logits = torch.cat(logits_list, dim=0)
    all_targets = torch.cat(targets_list, dim=0)
    metrics = compute_classification_metrics(all_logits, all_targets, class_names)
    preds = all_logits.argmax(dim=1)
    cm = _compute_confusion_matrix(all_targets, preds, num_classes)

    report = {
        "evaluation_split": "test",
        "checkpoint_path": str(checkpoint_path.relative_to(PROJECT_ROOT))
        if checkpoint_path.is_relative_to(PROJECT_ROOT)
        else str(checkpoint_path),
        "device": str(device),
        "num_test_samples": metrics["num_samples"],
        "class_names": class_names,
        "accuracy": metrics["top1_accuracy"],
        "top3_accuracy": metrics["top3_accuracy"],
        "macro_precision": metrics["macro_precision"],
        "macro_recall": metrics["macro_recall"],
        "macro_f1": metrics["macro_f1"],
        "weighted_f1": metrics["weighted_f1"],
        "per_class": metrics["per_class"],
        "top_confusions": metrics["top_confusions"],
        "confusion_matrix": cm,
    }

    meta_dir.mkdir(parents=True, exist_ok=True)
    eval_json = meta_dir / "disease_evaluation_report.json"
    eval_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    cm_csv = meta_dir / "disease_confusion_matrix.csv"
    with cm_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["true\\pred", *class_names])
        for row_label, row_vals in zip(class_names, cm):
            writer.writerow([row_label, *row_vals])

    return report


def train_and_evaluate(
    split_manifest: Path = DEFAULT_SPLIT_MANIFEST,
    class_mapping_path: Path = DEFAULT_CLASS_MAPPING,
    checkpoint_path: Path = DEFAULT_DISEASE_CHECKPOINT,
    meta_dir: Path = DEFAULT_META_DIR,
    epochs: int = 12,
    batch_size: int = 32,
    lr: float = 4e-4,
    seed: int = 42,
    pretrained: bool = True,
    device_name: str = "auto",
) -> dict[str, Any]:
    checkpoint_path = checkpoint_path.resolve()
    if checkpoint_path == HERB_PRODUCTION_CHECKPOINT:
        raise ValueError("Refusing to overwrite the herb identification checkpoint best_model.pt")

    if not split_manifest.is_file():
        raise FileNotFoundError(f"Disease split manifest not found: {split_manifest}")
    if not class_mapping_path.is_file():
        raise FileNotFoundError(f"Disease class mapping not found: {class_mapping_path}")

    class_entries: list[dict[str, Any]] = json.loads(class_mapping_path.read_text(encoding="utf-8"))
    class_entries.sort(key=lambda c: int(c["class_id"]))
    class_names = [entry["key"] for entry in class_entries]
    num_classes = len(class_names)

    seed_everything(seed)
    device = choose_device(device_name)

    train_ds = DiseaseSplitDataset(split_manifest, "train", make_disease_transform(train=True))
    val_ds = DiseaseSplitDataset(split_manifest, "val", make_disease_transform(train=False))
    if len(train_ds) == 0 or len(val_ds) == 0:
        raise ValueError(f"Empty train ({len(train_ds)}) or val ({len(val_ds)}) split")

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    model = build_disease_mobilenetv3(num_classes=num_classes, pretrained=pretrained).to(device)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, epochs))

    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)

    best_val_f1 = -1.0
    best_epoch = 0
    history: list[dict[str, Any]] = []
    start_time = time.perf_counter()

    print(
        f"Training MobileNetV3-Small Disease Classifier | device={device} | "
        f"classes={num_classes} | train={len(train_ds)} | val={len(val_ds)} | epochs={epochs}",
        flush=True,
    )

    for epoch in range(1, epochs + 1):
        model.train()
        train_loss_sum = 0.0
        train_batches = 0
        for images, targets in train_loader:
            images, targets = images.to(device), targets.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()
            train_loss_sum += loss.item()
            train_batches += 1
        scheduler.step()

        model.eval()
        val_loss_sum = 0.0
        val_batches = 0
        val_logits: list[torch.Tensor] = []
        val_targets: list[torch.Tensor] = []
        with torch.no_grad():
            for images, targets in val_loader:
                images, targets = images.to(device), targets.to(device)
                logits = model(images)
                val_loss_sum += criterion(logits, targets).item()
                val_logits.append(logits.cpu())
                val_targets.append(targets.cpu())
                val_batches += 1

        val_metrics = compute_classification_metrics(
            torch.cat(val_logits, dim=0),
            torch.cat(val_targets, dim=0),
            class_names,
        )
        avg_train_loss = train_loss_sum / max(1, train_batches)
        avg_val_loss = val_loss_sum / max(1, val_batches)

        row = {
            "epoch": epoch,
            "train_loss": round(avg_train_loss, 4),
            "val_loss": round(avg_val_loss, 4),
            "val_accuracy": val_metrics["top1_accuracy"],
            "val_macro_f1": val_metrics["macro_f1"],
        }
        history.append(row)
        print(
            f"  Epoch {epoch:02d}/{epochs:02d} | train_loss={row['train_loss']:.4f} | "
            f"val_loss={row['val_loss']:.4f} | val_acc={row['val_accuracy']:.4f} | "
            f"val_f1={row['val_macro_f1']:.4f}",
            flush=True,
        )

        if val_metrics["macro_f1"] > best_val_f1:
            best_val_f1 = float(val_metrics["macro_f1"])
            best_epoch = epoch
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "model_name": "mobilenet_v3_small",
                    "num_classes": num_classes,
                    "class_names": class_names,
                    "class_metadata": class_entries,
                    "input_size": INPUT_SIZE,
                    "padding_rgb": PADDING_RGB,
                    "best_epoch": best_epoch,
                    "best_val_macro_f1": best_val_f1,
                    "seed": seed,
                },
                checkpoint_path,
            )

    duration_sec = round(time.perf_counter() - start_time, 2)
    history_payload = {
        "model_name": "mobilenet_v3_small",
        "device": str(device),
        "pretrained": pretrained,
        "epochs": epochs,
        "batch_size": batch_size,
        "learning_rate": lr,
        "seed": seed,
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "best_epoch": best_epoch,
        "best_val_macro_f1": best_val_f1,
        "duration_seconds": duration_sec,
        "history": history,
    }
    (meta_dir / "disease_training_history.json").write_text(
        json.dumps(history_payload, indent=2) + "\n", encoding="utf-8"
    )

    test_report = evaluate_checkpoint_on_test(
        checkpoint_path=checkpoint_path,
        split_manifest=split_manifest,
        meta_dir=meta_dir,
        batch_size=batch_size,
        device_name=str(device),
    )
    return {
        "training": history_payload,
        "evaluation": test_report,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Train and evaluate MobileNetV3-Small plant disease classifier.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_SPLIT_MANIFEST)
    parser.add_argument("--class-mapping", type=Path, default=DEFAULT_CLASS_MAPPING)
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_DISEASE_CHECKPOINT)
    parser.add_argument("--meta-dir", type=Path, default=DEFAULT_META_DIR)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=4e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", type=str, default="auto", choices=["auto", "mps", "cuda", "cpu"])
    parser.add_argument("--no-pretrained", action="store_true")
    args = parser.parse_args()

    result = train_and_evaluate(
        split_manifest=args.manifest,
        class_mapping_path=args.class_mapping,
        checkpoint_path=args.checkpoint,
        meta_dir=args.meta_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        seed=args.seed,
        pretrained=not args.no_pretrained,
        device_name=args.device,
    )
    print(json.dumps(result["evaluation"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
