"""Human-in-the-loop verification and review pipeline module.

Enforces botanical verification standards: never automatically declare a
photograph botanically correct based only on visual AI predictions.
"""

from pathlib import Path
import shutil
import csv
from typing import Dict, List, Any


REVIEW_STATUSES = {"unreviewed", "approved", "rejected", "flagged_botanist"}


class DatasetReviewManager:
    """Manages moving images between review stages and updating metadata."""

    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir)
        self.candidates_dir = self.base_dir / "candidates"
        self.review_dir = self.base_dir / "review"
        self.selected_dir = self.base_dir / "selected"
        self.rejected_dir = self.base_dir / "rejected"
        self.metadata_dir = self.base_dir / "metadata"

        for d in [self.candidates_dir, self.review_dir, self.selected_dir, self.rejected_dir, self.metadata_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def queue_for_review(self, source_path: Path, species_common: str, meta: Dict[str, Any]) -> Path:
        """Stage an image into datasets/review/<species_common>/ for human inspection."""
        target_dir = self.review_dir / species_common.replace(" ", "_")
        target_dir.mkdir(parents=True, exist_ok=True)
        dest_path = target_dir / source_path.name
        shutil.copy2(source_path, dest_path)
        return dest_path

    def approve_image(self, review_path: Path, species_common: str, reviewer: str, notes: str = "") -> Path:
        """Move human-verified image to datasets/selected/<species_common>/."""
        target_dir = self.selected_dir / species_common.replace(" ", "_")
        target_dir.mkdir(parents=True, exist_ok=True)
        dest_path = target_dir / review_path.name
        shutil.move(str(review_path), str(dest_path))
        self._log_decision(review_path.name, species_common, "approved", reviewer, notes)
        return dest_path

    def reject_image(self, review_path: Path, species_common: str, reviewer: str, reason: str) -> Path:
        """Move rejected image to datasets/rejected/<species_common>/ with logged reason."""
        target_dir = self.rejected_dir / species_common.replace(" ", "_")
        target_dir.mkdir(parents=True, exist_ok=True)
        dest_path = target_dir / review_path.name
        shutil.move(str(review_path), str(dest_path))
        self._log_decision(review_path.name, species_common, "rejected", reviewer, reason)
        return dest_path

    def _log_decision(self, filename: str, species: str, status: str, reviewer: str, notes: str):
        log_file = self.metadata_dir / "review_decisions.csv"
        file_exists = log_file.exists()
        with open(log_file, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["filename", "species", "decision", "reviewer", "notes"])
            writer.writerow([filename, species, status, reviewer, notes])
