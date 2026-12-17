"""FloraCure v2.1 – Idempotent Herb Database Seed Script
Populates the `herbs` table with verified botanical records:
- 40 canonical DIMPSAR medicinal plant species (classes 0..39, model-supported)
- 20 verified regional Indian medicinal reference species (classes 40..59, from SIMPD, CIMPD, GBIF, iNaturalist)

Safe to run multiple times (idempotent):
Checks by `common_name`. If a record already exists, updates attributes if needed without duplicating.
"""

import sys
from pathlib import Path

# Add project root to path
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.app.database.session import SessionLocal
from backend.app.models.herb import Herb
from backend.app.data.canonical_herbs_data import CANONICAL_HERBS_CATALOG


def seed_herbs() -> None:
    db = SessionLocal()
    inserted = 0
    updated = 0
    skipped = 0

    try:
        print(f"🌿 Seeding FloraCure Herb Database ({len(CANONICAL_HERBS_CATALOG)} species)...")
        for item in CANONICAL_HERBS_CATALOG:
            common_name = item["common_name"]
            existing = db.query(Herb).filter(Herb.common_name == common_name).first()

            if existing is None:
                herb = Herb(
                    common_name=common_name,
                    scientific_name=item.get("scientific_name"),
                    family=item.get("family"),
                    description=item.get("description"),
                    traditional_uses=item.get("traditional_uses"),
                    preparation_methods=item.get("preparation_methods"),
                    safety_precautions=item.get("safety_precautions"),
                    contraindications=item.get("contraindications"),
                    gbif_taxon_key=item.get("gbif_taxon_key"),
                    inaturalist_taxon_id=item.get("inaturalist_taxon_id"),
                    dimpsar_class_id=item.get("dimpsar_class_id"),
                    dataset_label=item.get("dataset_label"),
                    synonyms=item.get("synonyms"),
                    verification_status=item.get("verification_status", "canonical_dimpsar"),
                    dataset_sources=item.get("dataset_sources"),
                    attribution=item.get("attribution"),
                    is_model_supported=item.get("is_model_supported", False),
                )
                db.add(herb)
                inserted += 1
            else:
                # Update attributes in place if missing
                changed = False
                for field in [
                    "scientific_name", "family", "description", "traditional_uses",
                    "preparation_methods", "safety_precautions", "contraindications",
                    "gbif_taxon_key", "inaturalist_taxon_id", "dimpsar_class_id",
                    "dataset_label", "synonyms", "verification_status", "dataset_sources",
                    "attribution", "is_model_supported"
                ]:
                    new_val = item.get(field)
                    curr_val = getattr(existing, field, None)
                    if curr_val != new_val:
                        setattr(existing, field, new_val)
                        changed = True
                if changed:
                    updated += 1
                else:
                    skipped += 1

        db.commit()
        print(f"✅ Seeding Complete: {inserted} inserted, {updated} updated, {skipped} unchanged.")
        total_in_db = db.query(Herb).count()
        dimpsar_count = db.query(Herb).filter(Herb.is_model_supported.is_(True)).count()
        reference_count = db.query(Herb).filter(Herb.is_model_supported.is_(False)).count()
        print(f"📊 Total Herbs in Database: {total_in_db} (Model-Supported: {dimpsar_count}, Botanical Reference: {reference_count})")
    except Exception as exc:
        db.rollback()
        print(f"❌ Error during herb seeding: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_herbs()
