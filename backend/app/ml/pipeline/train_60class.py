"""Train an experimental 60-class MobileNetV3-Small model on prepared splits.

- Uses pretrained ``MobileNet_V3_Small_Weights.DEFAULT`` by default (or
  ``--no-pretrained`` for offline smoke tests).
- Never reads, modifies, or overwrites the 40-class production checkpoint at
  ``backend/app/ml/checkpoints/best_model.pt``.
- Never instantiates or reads the held-out ``test`` split during training.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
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

PRODUCTION_CHECKPOINT = (PROJECT_ROOT / "backend/app/ml/checkpoints/best_model.pt").resolve()
DEFAULT_SPLIT_MANIFEST = PROJECT_ROOT / "datasets/metadata/splits_commercial/split_manifest.csv"
DEFAULT_EXPERIMENTS_DIR = PROJECT_ROOT / "backend/app/ml/experiments"

INPUT_SIZE = 224
PADDING_RGB = (124, 116, 104)
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def seed_everything(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)


def choose_device() -> torch.device:
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def make_letterbox_transform(train: bool) -> transforms.Compose:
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
        ops.extend([
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomRotation(degrees=15),
            transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
        ])
    ops.extend([
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])
    return transforms.Compose(ops)


class SplitImageDataset(Dataset):
    """Dataset loader strictly restricted to ``train`` or ``val`` split."""

    def __init__(self, manifest_path: Path, split: str, transform: Any) -> None:
        if split not in {"train", "val"}:
            raise ValueError(f"Training dataset may only load 'train' or 'val', got {split!r}")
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
                    raise FileNotFoundError(f"Split image missing: {abs_path}")
                self.samples.append((abs_path, int(row["class_index"])))

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        path, label = self.samples[idx]
        with Image.open(path) as img:
            tensor = self.transform(img)
        return tensor, label


def build_mobilenetv3_60(pretrained: bool = True, num_classes: int = 60) -> nn.Module:
    weights = MobileNet_V3_Small_Weights.DEFAULT if pretrained else None
    model = mobilenet_v3_small(weights=weights)
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(in_features, num_classes)
    return model


def train_model(
    split_manifest: Path = DEFAULT_SPLIT_MANIFEST,
    output_dir: Path | None = None,
    run_name: str = "mobilenetv3_60class",
    epochs: int = 10,
    batch_size: int = 16,
    lr: float = 3e-4,
    seed: int = 42,
    pretrained: bool = True,
    max_batches: int | None = None,
) -> dict[str, Any]:
    if output_dir is None:
        output_dir = DEFAULT_EXPERIMENTS_DIR / run_name
    output_dir = output_dir.resolve()
    checkpoint_path = (output_dir / "best_60class.pt").resolve()
    if checkpoint_path == PRODUCTION_CHECKPOINT or PRODUCTION_CHECKPOINT.parent == output_dir:
        raise ValueError("Refusing to write into production 40-class checkpoint directory")

    class_map_path = split_manifest.parent / "class_mapping.json"
    if not class_map_path.is_file():
        raise FileNotFoundError(f"class_mapping.json missing alongside {split_manifest}")
    class_entries = json.loads(class_map_path.read_text(encoding="utf-8"))
    class_names = [entry["common_name"] for entry in class_entries]
    if len(class_names) != 60:
        raise ValueError(f"Expected 60 classes, found {len(class_names)}")

    seed_everything(seed)
    device = choose_device()

    train_ds = SplitImageDataset(split_manifest, "train", make_letterbox_transform(train=True))
    val_ds = SplitImageDataset(split_manifest, "val", make_letterbox_transform(train=False))
    if len(train_ds) == 0 or len(val_ds) == 0:
        raise ValueError(f"Empty train ({len(train_ds)}) or val ({len(val_ds)}) split")

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0)

    model = build_mobilenetv3_60(pretrained=pretrained, num_classes=60).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)

    output_dir.mkdir(parents=True, exist_ok=True)
    best_val_f1 = -1.0
    history: list[dict[str, Any]] = []

    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = 0.0
        train_batches = 0
        for batch_idx, (images, targets) in enumerate(train_loader):
            images, targets = images.to(device), targets.to(device)
            optimizer.zero_grad()
            logits = model(images)
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()
            train_batches += 1
            if max_batches is not None and train_batches >= max_batches:
                break

        model.eval()
        val_logits_list: list[torch.Tensor] = []
        val_targets_list: list[torch.Tensor] = []
        val_loss = 0.0
        val_batches = 0
        with torch.no_grad():
            for images, targets in val_loader:
                images, targets = images.to(device), targets.to(device)
                logits = model(images)
                val_loss += criterion(logits, targets).item()
                val_logits_list.append(logits.cpu())
                val_targets_list.append(targets.cpu())
                val_batches += 1
                if max_batches is not None and val_batches >= max_batches:
                    break

        val_metrics = compute_classification_metrics(
            torch.cat(val_logits_list, dim=0),
            torch.cat(val_targets_list, dim=0),
            class_names,
        )
        epoch_record = {
            "epoch": epoch,
            "train_loss": round(train_loss / max(1, train_batches), 6),
            "val_loss": round(val_loss / max(1, val_batches), 6),
            "val_top1_accuracy": val_metrics["top1_accuracy"],
            "val_macro_f1": val_metrics["macro_f1"],
        }
        history.append(epoch_record)

        if val_metrics["macro_f1"] >= best_val_f1:
            best_val_f1 = val_metrics["macro_f1"]
            torch.save(
                {
                    "model": "mobilenet_v3_small",
                    "num_classes": 60,
                    "pretrained": pretrained,
                    "epoch": epoch,
                    "val_macro_f1": best_val_f1,
                    "val_top1_accuracy": val_metrics["top1_accuracy"],
                    "class_names": class_names,
                    "model_state_dict": model.state_dict(),
                },
                checkpoint_path,
            )

    summary = {
        "run_name": run_name,
        "device": str(device),
        "pretrained": pretrained,
        "seed": seed,
        "epochs": epochs,
        "max_batches": max_batches,
        "train_samples": len(train_ds),
        "val_samples": len(val_ds),
        "split_manifest": str(split_manifest),
        "checkpoint_path": str(checkpoint_path),
        "best_val_macro_f1": best_val_f1,
        "history": history,
    }
    (output_dir / "training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Train experimental 60-class MobileNetV3-Small.")
    parser.add_argument("--split-manifest", type=Path, default=DEFAULT_SPLIT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--run-name", type=str, default="mobilenetv3_60class")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-pretrained", action="store_true")
    parser.add_argument("--max-batches", type=int, default=None)
    args = parser.parse_args()

    summary = train_model(
        split_manifest=args.split_manifest,
        output_dir=args.output_dir,
        run_name=args.run_name,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        seed=args.seed,
        pretrained=not args.no_pretrained,
        max_batches=args.max_batches,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
