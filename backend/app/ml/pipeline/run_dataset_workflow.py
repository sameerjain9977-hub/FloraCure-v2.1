"""Run the resumable commercial dataset collection and preparation workflow.

No collection starts until the operator types the explicit confirmation phrase.
Preparation reuses the existing license partitioner and split preparer.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
SPECIES_CACHE = PROJECT_ROOT / "datasets/metadata/resolved_species_cache.json"
COLLECTOR = PROJECT_ROOT / "backend/app/dataset_tools/batch_collector.py"
PARTITIONER = PROJECT_ROOT / "backend/app/ml/pipeline/license_partition.py"
SPLITTER = PROJECT_ROOT / "backend/app/ml/pipeline/prepare_splits.py"


def build_commands(python: str, target: int) -> list[list[str]]:
    return [
        [python, str(COLLECTOR), "--all", "--commercial-target", str(target)],
        [python, str(PARTITIONER)],
        [python, str(SPLITTER), "--license-tier", "commercial"],
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect and prepare commercial-compatible images for all 60 species."
    )
    parser.add_argument("--commercial-target", type=int, default=10)
    parser.add_argument(
        "--confirm-downloads", action="store_true",
        help="Permit external image downloads after typing the confirmation phrase.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Show steps; make no changes or network requests.")
    args = parser.parse_args()
    if args.commercial_target < 1:
        parser.error("--commercial-target must be positive")
    if not SPECIES_CACHE.is_file():
        parser.error(f"Species registry cache not found: {SPECIES_CACHE}")
    try:
        species = json.loads(SPECIES_CACHE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"Cannot read species registry cache: {exc}")
    if len(species) != 60:
        parser.error(f"Expected exactly 60 resolved species, found {len(species)}")

    commands = build_commands(sys.executable, args.commercial_target)
    for index, command in enumerate(commands, 1):
        print(f"[{index}/{len(commands)}] {' '.join(command)}", flush=True)
    if args.dry_run:
        print("Dry run complete; no collection, writes, or network access performed.")
        return 0
    if not args.confirm_downloads:
        parser.error("collection may access external services; rerun with --confirm-downloads")
    phrase = "DOWNLOAD AND PREPARE FLORACURE DATASET"
    print(f"Type exactly: {phrase}", flush=True)
    try:
        confirmation = input("> ").strip()
    except (EOFError, KeyboardInterrupt):
        print("Confirmation not received; stopped without starting collection.")
        return 2
    if confirmation != phrase:
        print("Confirmation did not match; stopped without starting collection.")
        return 2

    for command in commands:
        # Stop immediately on errors; completed collector records are resumable.
        result = subprocess.run(command, cwd=PROJECT_ROOT, check=False)
        if result.returncode:
            print(f"Step failed with exit status {result.returncode}; rerun to resume safely.", file=sys.stderr)
            return result.returncode
    print("Collection, license partitioning, and commercial split preparation completed.")
    print("Training was not started.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
