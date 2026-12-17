"""Separate commercial-compatible and non-commercial botanical dataset assets.

Reads ``datasets/metadata/image_manifest.csv``, verifies files exist under
``datasets/selected/``, preserves all attribution, source IDs, and license
metadata, and writes isolated manifests plus zero-copy hardlinked directories
under ``datasets/licensed/commercial/`` and ``datasets/licensed/non_commercial/``.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.dataset_tools.batch_collector import classify_license

DEFAULT_MANIFEST = PROJECT_ROOT / "datasets/metadata/image_manifest.csv"
DEFAULT_METADATA_DIR = PROJECT_ROOT / "datasets/metadata"
DEFAULT_LICENSED_DIR = PROJECT_ROOT / "datasets/licensed"


def _is_commercial_compatible(row: dict[str, str]) -> tuple[bool, str]:
    """Return (is_commercial, normalized_group) without mixing permissions."""
    exact_license = (row.get("exact_license") or "").strip()
    source_dataset = (row.get("source_dataset") or "").strip()
    group, reason = classify_license(exact_license, source_dataset)
    if group is None:
        return False, f"quarantine:{reason}"

    if group in {"CC0", "CC-BY", "CC-BY-SA"}:
        # Respect explicit manifest flag if marked False
        if (row.get("commercial_use_allowed") or "").strip().lower() == "false":
            return False, "CC-BY-NC"
        return True, group

    return False, group


def _link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def partition_by_license(
    manifest_path: Path = DEFAULT_MANIFEST,
    metadata_dir: Path = DEFAULT_METADATA_DIR,
    licensed_dir: Path = DEFAULT_LICENSED_DIR,
    materialize_links: bool = True,
) -> dict[str, Any]:
    """Partition manifest rows into strictly separated commercial and non-commercial sets."""
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    with manifest_path.open("r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    commercial_rows: list[dict[str, str]] = []
    non_commercial_rows: list[dict[str, str]] = []
    quarantined_rows: list[dict[str, str]] = []
    skipped_rows: list[dict[str, str]] = []

    commercial_licenses: Counter[str] = Counter()
    non_commercial_licenses: Counter[str] = Counter()
    commercial_sources: Counter[str] = Counter()
    non_commercial_sources: Counter[str] = Counter()

    for row in rows:
        rel_path = Path((row.get("local_path") or "").strip())
        # Strictly keep only assets residing in datasets/selected/
        if rel_path.is_absolute() or ".." in rel_path.parts or rel_path.parts[:2] != ("datasets", "selected"):
            quarantined_rows.append({**row, "license_category": "quarantine", "commercial_use_allowed": "Unknown", "quarantine_reason": "unsafe/non-selected path"})
            continue

        abs_src = (PROJECT_ROOT / rel_path).resolve()
        if not abs_src.is_file():
            quarantined_rows.append({**row, "license_category": "quarantine", "commercial_use_allowed": "Unknown", "quarantine_reason": "manifest image file missing"})
            continue

        norm_rel = rel_path.as_posix()
        is_commercial, norm_group = _is_commercial_compatible(row)
        if norm_group.startswith("quarantine:"):
            updated = dict(row)
            updated["license_category"] = "quarantine"
            updated["commercial_use_allowed"] = "Unknown"
            updated["quarantine_reason"] = norm_group.partition(":")[2]
            quarantined_rows.append(updated)
            continue
        if norm_group == "CC-BY-NC":
            updated = dict(row)
            updated["license_category"] = "non_commercial"
            updated["commercial_use_allowed"] = "False"
            non_commercial_rows.append(updated)
            non_commercial_licenses[row.get("exact_license", "")] += 1
            non_commercial_sources[row.get("source_dataset", "")] += 1
            species_rel = Path(*rel_path.parts[2:])
            if materialize_links:
                _link_or_copy(abs_src, licensed_dir / "non_commercial" / species_rel)
            continue
        if norm_group.startswith("excluded:"):
            skipped_rows.append({"local_path": norm_rel, "reason": norm_group})
            continue

        species_rel = Path(*rel_path.parts[2:])
        if is_commercial:
            updated = dict(row)
            updated["license_category"] = "open_commercial"
            updated["commercial_use_allowed"] = "True"
            commercial_rows.append(updated)
            commercial_licenses[row.get("exact_license", "")] += 1
            commercial_sources[row.get("source_dataset", "")] += 1
            if materialize_links:
                _link_or_copy(abs_src, licensed_dir / "commercial" / species_rel)
        else:
            updated = dict(row)
            updated["license_category"] = "non_commercial"
            updated["commercial_use_allowed"] = "False"
            non_commercial_rows.append(updated)
            non_commercial_licenses[row.get("exact_license", "")] += 1
            non_commercial_sources[row.get("source_dataset", "")] += 1
            if materialize_links:
                _link_or_copy(abs_src, licensed_dir / "non_commercial" / species_rel)

    metadata_dir.mkdir(parents=True, exist_ok=True)
    for out_name, subset in [
        ("manifest_commercial.csv", commercial_rows),
        ("manifest_non_commercial.csv", non_commercial_rows),
        ("manifest_license_quarantine.csv", quarantined_rows),
    ]:
        out_path = metadata_dir / out_name
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            out_fields = list(fieldnames)
            for extra in ("license_category", "commercial_use_allowed", "quarantine_reason"):
                if any(extra in row for row in subset) and extra not in out_fields:
                    out_fields.append(extra)
            writer = csv.DictWriter(fh, fieldnames=out_fields)
            writer.writeheader()
            writer.writerows(subset)

    report = {
        "source_manifest": str(manifest_path.relative_to(PROJECT_ROOT)),
        "total_manifest_rows": len(rows),
        "unique_selected_images": len(commercial_rows) + len(non_commercial_rows),
        "commercial_compatible": {
            "count": len(commercial_rows),
            "manifest": str((metadata_dir / "manifest_commercial.csv").relative_to(PROJECT_ROOT)),
            "directory": str((licensed_dir / "commercial").relative_to(PROJECT_ROOT)),
            "licenses": dict(commercial_licenses),
            "sources": dict(commercial_sources),
        },
        "non_commercial": {
            "count": len(non_commercial_rows),
            "manifest": str((metadata_dir / "manifest_non_commercial.csv").relative_to(PROJECT_ROOT)),
            "directory": str((licensed_dir / "non_commercial").relative_to(PROJECT_ROOT)),
            "licenses": dict(non_commercial_licenses),
            "sources": dict(non_commercial_sources),
        },
        "quarantined": {"count": len(quarantined_rows),
                        "manifest": str((metadata_dir / "manifest_license_quarantine.csv").relative_to(PROJECT_ROOT))},
        "accounted_manifest_rows": len(commercial_rows) + len(non_commercial_rows) + len(quarantined_rows) + len(skipped_rows),
        "skipped_count": len(skipped_rows),
        "skipped_reasons": dict(Counter(item["reason"] for item in skipped_rows)),
    }

    report_path = metadata_dir / "license_partition_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Separate commercial and non-commercial dataset assets.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--metadata-dir", type=Path, default=DEFAULT_METADATA_DIR)
    parser.add_argument("--licensed-dir", type=Path, default=DEFAULT_LICENSED_DIR)
    parser.add_argument("--no-links", action="store_true", help="Write CSV manifests only without hardlinking files.")
    args = parser.parse_args()

    report = partition_by_license(
        manifest_path=args.manifest,
        metadata_dir=args.metadata_dir,
        licensed_dir=args.licensed_dir,
        materialize_links=not args.no_links,
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
