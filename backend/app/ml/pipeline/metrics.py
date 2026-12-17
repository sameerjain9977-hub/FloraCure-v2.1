"""Per-class and aggregate classification metrics for FloraCure 60-class models."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import torch


def compute_classification_metrics(
    logits: torch.Tensor,
    targets: torch.Tensor,
    class_names: list[str],
) -> dict[str, Any]:
    """Compute top-1/top-3/top-5 accuracy, macro/weighted F1, and per-class stats."""
    if logits.ndim != 2:
        raise ValueError(f"Expected 2D logits tensor, got shape {tuple(logits.shape)}")
    num_samples, num_classes = logits.shape
    if num_classes != len(class_names):
        raise ValueError(f"Logits classes ({num_classes}) != len(class_names) ({len(class_names)})")
    if num_samples == 0:
        raise ValueError("Cannot compute metrics on 0 samples")

    preds = logits.argmax(dim=1)
    top1 = (preds == targets).float().mean().item()

    k3 = min(3, num_classes)
    k5 = min(5, num_classes)
    top3 = logits.topk(k3, dim=1).indices.eq(targets.unsqueeze(1)).any(dim=1).float().mean().item()
    top5 = logits.topk(k5, dim=1).indices.eq(targets.unsqueeze(1)).any(dim=1).float().mean().item()

    per_class: list[dict[str, Any]] = []
    f1s: list[float] = []
    precisions: list[float] = []
    recalls: list[float] = []
    supports: list[int] = []

    for idx, name in enumerate(class_names):
        tp = int(((preds == idx) & (targets == idx)).sum().item())
        fp = int(((preds == idx) & (targets != idx)).sum().item())
        fn = int(((preds != idx) & (targets == idx)).sum().item())
        support = tp + fn

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / support if support > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

        per_class.append(
            {
                "class_index": idx,
                "class_name": name,
                "support": support,
                "tp": tp,
                "fp": fp,
                "fn": fn,
                "precision": round(precision, 6),
                "recall": round(recall, 6),
                "f1": round(f1, 6),
            }
        )
        if support > 0:
            f1s.append(f1)
            precisions.append(precision)
            recalls.append(recall)
            supports.append(support)

    total_support = sum(supports) or 1
    macro_f1 = sum(f1s) / len(f1s) if f1s else 0.0
    macro_precision = sum(precisions) / len(precisions) if precisions else 0.0
    macro_recall = sum(recalls) / len(recalls) if recalls else 0.0
    weighted_f1 = sum(f * s for f, s in zip(f1s, supports)) / total_support if f1s else 0.0

    # Top confusion pairs (off-diagonal)
    confusions: dict[tuple[int, int], int] = {}
    for t_val, p_val in zip(targets.tolist(), preds.tolist()):
        if t_val != p_val:
            pair = (t_val, p_val)
            confusions[pair] = confusions.get(pair, 0) + 1
    top_confusions = [
        {
            "true_class": class_names[t_idx],
            "predicted_class": class_names[p_idx],
            "count": cnt,
        }
        for (t_idx, p_idx), cnt in sorted(confusions.items(), key=lambda x: -x[1])[:20]
    ]

    return {
        "num_samples": num_samples,
        "num_classes_with_support": len(supports),
        "top1_accuracy": round(top1, 6),
        "top3_accuracy": round(top3, 6),
        "top5_accuracy": round(top5, 6),
        "macro_precision": round(macro_precision, 6),
        "macro_recall": round(macro_recall, 6),
        "macro_f1": round(macro_f1, 6),
        "weighted_f1": round(weighted_f1, 6),
        "top_confusions": top_confusions,
        "per_class": per_class,
    }


def write_metrics_artifacts(metrics: dict[str, Any], output_dir: Path, prefix: str = "evaluation") -> tuple[Path, Path]:
    """Write evaluation JSON report and per-class CSV metrics table."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f"{prefix}_report.json"
    csv_path = output_dir / f"{prefix}_per_class_metrics.csv"

    json_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    fieldnames = ["class_index", "class_name", "support", "tp", "fp", "fn", "precision", "recall", "f1"]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(metrics["per_class"])

    return json_path, csv_path
