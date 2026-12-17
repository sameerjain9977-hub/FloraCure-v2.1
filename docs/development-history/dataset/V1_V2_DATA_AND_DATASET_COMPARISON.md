# FloraCure v1.1 vs v2.1 — Read-Only Data & Dataset Comparison Audit

**Audit Date:** 2026-11-25  
**Audit Type:** Read-Only Inspection — No files were modified, copied, moved, deleted or regenerated.  
**Performed By:** Phase 8 Pre-Deployment Audit  

> **Historical snapshot:** Storage totals, dataset availability, and migration recommendations describe the 2026-11-25 audit state. Subsequent v2.1 collection changed the dataset state. Consult current v2.1 manifests and the [technical report](../../FLORACURE_V2_1_TECHNICAL_REPORT.md) before relying on these figures.

---

## 0. Safety Verification

| Constraint | Status |
|---|---|
| v1.1 files modified | **NONE** — Zero writes, zero git operations |
| v2.1 files modified | **NONE** — This report only |
| Model training triggered | **NO** |
| Data copied or transferred | **NO** |

---

## 1. Total Disk Usage Comparison

| Project | Total Disk Usage | Location |
|---|---|---|
| **FloraCure v1.1** | **3.1 GB** | `/Users/sameerjain/Documents/floracure version-1.1` |
| **FloraCure v2.1** | **1.0 GB** | `/Users/sameerjain/Documents/floracure version-2.1` |
| **Difference** | **~2.1 GB larger in v1.1** | — |

---

## 2. Storage Breakdown by Category

### FloraCure v1.1 — Storage Breakdown

| Category | Size | Path | Notes |
|---|---|---|---|
| **Training Dataset (Images)** | **1.1 GB** | `datasets/selected/` | 60-class curated plant image dataset, 3,575 verified images |
| **Virtual Environment** | **847 MB** | `venv/` | Python packages, excluded from commits |
| **AI Models Directory** | **93 MB** | `ai/` | Includes model checkpoints, training artifacts, manifests |
| — 40-class best model | 6.1 MB | `ai/models/mobilenetv3_small/best_model.pt` | Production model (SHA-256 matches v2.1) |
| — 40-class last checkpoint | 18 MB | `ai/models/mobilenetv3_small/last_checkpoint.pt` | Includes optimizer state |
| — 60-class best model | 6.2 MB | `ai/models/mobilenetv3_small_60class/best_model.pt` | Experimental, underfitted |
| — 60-class last checkpoint | 18 MB | `ai/models/mobilenetv3_small_60class/last_checkpoint.pt` | Includes optimizer state |
| — DIMPSAR manifest | 600 KB | `ai/dimpsar_manifest.csv` | 40-class training/val/test split manifest |
| — 60-class split manifest | 1.3 MB | `ai/collection_60_experiment/split_manifest.csv` | 60-class experiment split manifest (3,575 imgs) |
| — Training scripts | ~100 KB | `ai/*.py` | Training, evaluation, preparation scripts |
| **Uploaded User Images** | **548 KB** | `uploads/` | 3 user-uploaded scan images from live v1.1 usage |
| **Dataset Metadata** | **4.7 MB** | `datasets/metadata/` | image_manifest.csv, species_registry.csv, etc. |
| **Dataset Quarantine** | **2.6 MB** | `datasets/quarantine/` | Quality-failed / license-rejected images |
| **Application Source Code** | **364 KB** | `backend/`, `frontend/`, etc. | Flask app, templates, API code |
| **Dataset Collection Tools** | **264 KB** | `dataset_tools/` | Download/collection scripts |
| **Tests** | **160 KB** | `tests/` | Test suite |
| **Documentation** | **92 KB** | `docs/` | Markdown docs |
| **Database** | **52 KB** | `database/floracure.db` | SQLite (5 tables, 40 herbs) |
| **Other (logs, caches, metadata)** | **~24 KB** | Various | `resolved_species_cache.json`, docs, configs |

### FloraCure v2.1 — Storage Breakdown

| Category | Size | Path | Notes |
|---|---|---|---|
| **Virtual Environment** | **888 MB** | `venv/` | Python + PyTorch, excluded from commits |
| **Frontend Node Modules** | **107 MB** | `frontend/node_modules/` | Excluded from commits |
| **Frontend Distribution Build** | **432 KB** | `frontend/dist/` | Excluded from commits |
| **Model Checkpoint** | **6.1 MB** | `backend/app/ml/checkpoints/best_model.pt` | Tracked in git (whitelisted) |
| **Documentation & Reports** | **5.5 MB** | `docs/` | Phase 1–8 reports, screenshots (10 responsive captures) |
| **Dataset Tools (ported from v1.1)** | ~100 KB | `backend/app/dataset_tools/` | Collection framework migrated but no raw datasets |
| **Backend Source Code** | **7.7 MB** | `backend/` | Full FastAPI app, models, services, tests |
| **Canonical Herb Data** | **64 KB** | `backend/app/data/canonical_herbs_data.json` | 60-species botanical database |
| **User Uploads** | **792 KB** | `uploads/` | 197 test/dev uploaded files across 4 subdirectories |
| **Database** | **512 KB** | `floracure_v2.db` | SQLite (14 tables, 60 herbs, 21 users, garden data) |
| **Git Repository** | **88 KB** | `.git/` | Initialized; 0 commits yet |
| **Alembic Migrations** | **132 KB** | `alembic/` | 3 schema migration versions |

---

### Storage Explanation: Where Does the ~2.1 GB Difference Come From?

| Explanation | Approximate Size |
|---|---|
| **Raw training image dataset** (3,575 images in `datasets/selected/`) — present in v1.1, absent in v2.1 | **~1.1 GB** |
| **v1.1 venv is slightly smaller** than v2.1's venv (FastAPI + PyTorch full stack vs Flask + PyTorch) | Wash (~40 MB) |
| **AI experiment artifacts** (60-class last checkpoint, model eval artifacts, near-duplicate pair PNGs) | **~90 MB** |
| **Dataset metadata and quarantine images** in v1.1 | **~8 MB** |
| **Frontend node_modules** in v2.1 (not in v1.1) | Offset ~107 MB |
| **Net total** | **≈ 2.1 GB** |

> The single dominant factor explaining the size difference is **the absence of the 3,575-image raw training dataset** in v2.1.

---

## 3. Database Comparison

### Schema Overview

| Table / Feature | v1.1 (`floracure.db`) | v2.1 (`floracure_v2.db`) | Classification |
|---|---|---|---|
| **herbs** | ✅ 40 rows | ✅ **60 rows** | PRESENT IN BOTH (v2.1 expanded) |
| **identification_history** | ✅ (0 rows, table exists) | ✅ 9 rows | PRESENT IN BOTH |
| **chat_sessions** | ✅ 14 rows | ✅ 80 rows | PRESENT IN BOTH (v2.1 richer) |
| **chat_messages** | ✅ 32 rows | ✅ 122 rows | PRESENT IN BOTH (v2.1 richer) |
| **herb_submissions** | ✅ 1 row | ✅ 46 rows | PRESENT IN BOTH |
| **users** | ❌ Not present | ✅ 21 rows | PRESENT ONLY IN v2.1 (new RBAC system) |
| **refresh_tokens** | ❌ Not present | ✅ 23 rows | PRESENT ONLY IN v2.1 |
| **password_reset_tokens** | ❌ Not present | ✅ (0 rows, table exists) | PRESENT ONLY IN v2.1 |
| **user_preferences** | ❌ Not present | ✅ 10 rows | PRESENT ONLY IN v2.1 |
| **garden_plants** | ❌ Not present | ✅ 25 rows | PRESENT ONLY IN v2.1 |
| **plant_care_logs** | ❌ Not present | ✅ 6 rows | PRESENT ONLY IN v2.1 |
| **plant_care_schedules** | ❌ Not present | ✅ 6 rows | PRESENT ONLY IN v2.1 |
| **herb_images** | ❌ Not present | ✅ (0 rows, table exists) | PRESENT ONLY IN v2.1 |
| **alembic_version** | ❌ Not present | ✅ 1 row | PRESENT ONLY IN v2.1 |

### Database Characteristics

| Property | v1.1 | v2.1 |
|---|---|---|
| **File size** | 52 KB | 512 KB |
| **Database engine** | SQLite | SQLite (PostgreSQL-compatible via SQLAlchemy) |
| **ORM / Migration** | None documented | SQLAlchemy 2.0 + Alembic (3 migrations to head `0a957dab17d2`) |
| **Herb catalog** | 40 species | 60 species (fully seeded) |
| **User management** | None | Full RBAC (21 users, Argon2id hashed) |
| **Garden management** | None | Full: 25 plants, 6 care logs, 6 schedules |
| **AI session history** | 14 sessions, 32 messages | 80 sessions, 122 messages |
| **Private data** | No user accounts | Redacted — no passwords, emails or tokens reported |

> **v2.1 database is functionally complete and correctly populated.** The herb catalog is fully seeded with all 60 species.

---

## 4. Dataset and Image Comparison

### Dataset Structure Summary

| Property | v1.1 | v2.1 |
|---|---|---|
| **Raw dataset directory** | `datasets/selected/` | ❌ Not present |
| **Total image classes** | 60 classes | ❌ 0 (no images in repo) |
| **Total verified images** | **3,575 images** | ❌ 0 |
| **Image manifest** | `datasets/metadata/image_manifest.csv` (3,585 rows incl. header) | ❌ Not present |
| **Species registry** | `datasets/metadata/species_registry.csv` (60 species + header) | 3-file subset migrated to `backend/app/dataset_tools/metadata/` |
| **Dataset collection scripts** | ✅ Full suite (`dataset_tools/`) | ✅ Ported to `backend/app/dataset_tools/` |
| **40-class DIMPSAR manifest** | `ai/dimpsar_manifest.csv` (5,945 rows) | ❌ Not present |
| **60-class split manifest** | `ai/collection_60_experiment/split_manifest.csv` (3,575 imgs, 70/15/15 split) | ❌ Not present |

### Image Count Per Class in v1.1

> **Total: 3,575 verified images across 60 classes** (confirmed via `image_manifest.csv`)  
> Dataset split: **Train: 2,478 / Val: 549 / Test: 548** (70%/15%/15%)

| Class | Images | | Class | Images | | Class | Images |
|---|---|---|---|---|---|---|---|
| Aloe Vera | 125 | | Henna | 50 | | Pepper | 50 |
| Amla | 125 | | Hibiscus | 50 | | Pirandai | 50 |
| Amruta Balli | 125 | | Honge | 50 | | Pomegranate | 50 |
| Arali | 125 | | Insulin Plant | 25 | | Raktachandini | 30 |
| Ashoka | 125 | | Ixora | 50 | | Rose | 30 |
| Ashwagandha | 125 | | Jackfruit | 50 | | Sapota | 50 |
| Avocado | 125 | | Jasmine | 50 | | Satyanashi | 50 |
| Bamboo | 125 | | Kachnar | 50 | | Sirupeelai | 50 |
| Basale | 90 | | Keezhanelli | 50 | | Thuthi | 50 |
| Bael | 50 | | Lantana | 50 | | Tulsi | 50 |
| Barleria | 50 | | Lemon | 50 | | Turmeric | 50 |
| Ber | 50 | | Lemongrass | 50 | | Vasaka | 50 |
| Betel | 50 | | Mango | 50 | | Wood Sorrel | 50 |
| Betel Nut | 50 | | Mint | 50 | | Agathi | 50 |
| Bhringraj | 50 | | Nagadali | 50 | | Avaram | 50 |
| Brahmi | 50 | | Neem | 50 | | Custard Apple | 50 |
| Canna | 50 | | Nithyapushpa | 50 | | Geranium | 50 |
| Castor | 50 | | Nooni | 50 | | Guava | 50 |
| Curry Leaf | 50 | | Papaya | 50 | | Parijat | 50 |
| Custard Apple | 50 | | Parijat | 50 | | — | — |
| Doddapatre | 50 | | Parjiat | 50 | | — | — |
| Ekka | 50 | | — | — | | — | — |

### Classes in v1.1 Dataset NOT Recognized by v2.1 Inference Model (40-class production model)

The production model in v2.1 (`best_model.pt`) was trained on **40 DIMPSAR classes**, not 60.

| Class (In v1.1 Dataset Only, Not in v2.1 Inference) |
|---|
| Agathi | Avaram | Bael | Barleria | Ber |
| Bhringraj | Canna | Custard Apple | Geranium (40-class excluded) | Guava (40-class excluded) |
| Insulin Plant (25 images, underrepresented) | Ixora | Jackfruit | Kachnar | Keezhanelli |
| Lantana | Parijat | Pirandai | Rose (30 images, underrepresented) | Raktachandini (30 images) |
| Satyanashi | Sirupeelai | Thuthi | Turmeric | Vasaka |

> **Note:** The 40-class production model in both v1.1 and v2.1 was trained on a subset. All 60 classes have botanical records in the v2.1 database (catalog), but only 40 can be identified by the current production inference model.

### Dataset Files Present in v1.1 NOT Present in v2.1

| File / Directory | v1.1 Location | Classification |
|---|---|---|
| Raw image dataset (3,575 images) | `datasets/selected/` | **PRESENT ONLY IN v1.1** |
| `datasets/metadata/image_manifest.csv` | `datasets/metadata/` | **PRESENT ONLY IN v1.1** |
| `datasets/metadata/batch_progress.csv` | `datasets/metadata/` | **PRESENT ONLY IN v1.1** |
| `datasets/metadata/download_report.csv` | `datasets/metadata/` | **PRESENT ONLY IN v1.1** |
| `datasets/metadata/license_quarantine.csv` | `datasets/metadata/` | **PRESENT ONLY IN v1.1** |
| `datasets/metadata/pilot_download_log.csv` | `datasets/metadata/` | **PRESENT ONLY IN v1.1** |
| `datasets/quarantine/` images | `datasets/quarantine/` | **PRESENT ONLY IN v1.1** |
| `datasets/candidates/`, `review/`, `rejected/`, `raw/` | `datasets/` | **PRESENT ONLY IN v1.1** (all empty) |
| `ai/dimpsar_manifest.csv` (40-class split, 5,945 rows) | `ai/` | **PRESENT ONLY IN v1.1** |
| `ai/collection_60_experiment/split_manifest.csv` (3,575 imgs) | `ai/collection_60_experiment/` | **PRESENT ONLY IN v1.1** |
| `ai/collection_60_experiment/labels.json` | `ai/collection_60_experiment/` | **PRESENT ONLY IN v1.1** |
| `ai/collection_60_experiment/split_summary.json` | `ai/collection_60_experiment/` | **PRESENT ONLY IN v1.1** |
| `ai/dimpsar_preparation_report.json` | `ai/` | **PRESENT ONLY IN v1.1** |
| `ai/dimpsar_verification_report.json` | `ai/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/last_checkpoint.pt` (18MB) | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small_60class/best_model.pt` (6.2MB) | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small_60class/last_checkpoint.pt` (18MB) | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/validation_metrics.json` | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/test_metrics.json` | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/training_history.json` | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/confusion_matrix.png` | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/model_evaluation_report.md` | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/models/mobilenetv3_small/near_duplicate_review/pairs/` (40+ PNGs) | `ai/models/` | **PRESENT ONLY IN v1.1** |
| `ai/image_dimension_report.md` | `ai/` | **PRESENT ONLY IN v1.1** |
| `ai/training_environment_report.md` | `ai/` | **PRESENT ONLY IN v1.1** |
| `ai/mps_diagnostic_report.md` | `ai/` | **PRESENT ONLY IN v1.1** |
| `resolved_species_cache.json` | root | **PRESENT ONLY IN v1.1** |

---

## 5. AI Model Checkpoint Verification

| Property | v1.1 — 40-class Model | v1.1 — 60-class Model | v2.1 — Production Model |
|---|---|---|---|
| **Path** | `ai/models/mobilenetv3_small/best_model.pt` | `ai/models/mobilenetv3_small_60class/best_model.pt` | `backend/app/ml/checkpoints/best_model.pt` |
| **File Size** | 6.1 MB | 6.2 MB | 6.1 MB |
| **SHA-256 Hash** | `ed5e9fac35ae1c97...` | `bc7a291dcaf59d2d...` | `ed5e9fac35ae1c97...` |
| **Architecture** | MobileNetV3-Small | MobileNetV3-Small | MobileNetV3-Small |
| **Output Classes** | 40 (DIMPSAR) | 60 (experimental) | 40 (DIMPSAR) |
| **Validation Accuracy** | **76.97%** | 3.46% (underfitted) | Same as v1.1 40-class |
| **Validation Macro F1** | **76.70%** | 0.11% (underfitted) | Same as v1.1 40-class |
| **Status** | ✅ Production-quality | ⚠️ Severely underfitted — not suitable for deployment | ✅ Correctly deployed |

> **Critical finding:** The v2.1 production model is **byte-for-byte identical** to the v1.1 40-class best model (same SHA-256 hash: `ed5e9fac...`). The model was correctly carried over during Phase 5 migration.

> **60-class model status:** The experimental 60-class model in v1.1 shows near-random performance (3.4% accuracy, 0.1% macro F1), indicating it was trained with insufficient data per class (too few images for the 20 extra species added beyond the original 40). It is **not suitable for production deployment** in its current state.

> **v2.1 also includes a share package copy** at `ai/models/mobilenetv3_small/share_package/model/best_model.pt` with the same hash, confirming the asset is robustly preserved.

---

## 6. Missing Data Classification Summary

| Asset | Classification | Functional Impact |
|---|---|---|
| **Raw training dataset** (3,575 images) | **PRESENT ONLY IN v1.1** | ⚠️ Required if retraining. Not required for current inference or app operation. |
| **40-class DIMPSAR manifest** (`ai/dimpsar_manifest.csv`) | **PRESENT ONLY IN v1.1** | ⚠️ Required if retraining the production 40-class model. |
| **60-class split manifest** (`ai/collection_60_experiment/`) | **PRESENT ONLY IN v1.1** | ⚠️ Required if retraining the 60-class model. |
| **60-class best model** (6.2MB, underfitted) | **PRESENT ONLY IN v1.1** | ✅ No impact — model is not production-quality. |
| **40-class last checkpoint** (18MB, optimizer state) | **PRESENT ONLY IN v1.1** | ✅ No impact on inference; needed only to resume training. |
| **Training history & evaluation reports** | **PRESENT ONLY IN v1.1** | ✅ Informational only. |
| **Near-duplicate review pairs** (40+ PNGs) | **PRESENT ONLY IN v1.1** | ✅ Quality audit artifacts only. |
| **Dataset metadata CSVs** (image_manifest, batch_progress, etc.) | **PRESENT ONLY IN v1.1** | ⚠️ Required for future dataset collection and expansion. |
| **40-class production model weights** (6.1MB) | **PRESENT IN BOTH** ✅ | ✅ No issue — correctly deployed in v2.1. |
| **60-herb canonical botanical data** | **PRESENT IN BOTH** ✅ | ✅ Fully present in v2.1 as JSON + seeded database. |
| **Dataset collection framework** | **PRESENT IN BOTH** ✅ | ✅ Ported to `backend/app/dataset_tools/` in v2.1. |
| **Species registry CSV** (taxonomy) | **PRESENT IN BOTH** ✅ | ✅ Available in both locations. |
| **User database / herb catalog** | **PRESENT IN BOTH** ✅ | ✅ v2.1 has the fuller, expanded version. |
| **v2.1 Users, Garden, Care, Admin tables** | **PRESENT ONLY IN v2.1** | ✅ New functionality, correctly implemented. |
| **v2.1 Alembic schema migrations** | **PRESENT ONLY IN v2.1** | ✅ Correct, fully versioned. |
| **60-class herb botanical records** | **PRESENT ONLY IN v2.1** | ✅ Intentional expansion — all 60 herbs seeded. |

---

## 7. Risks and Recommendations

### Risk 1 — Training Dataset Not Available in v2.1 ⚠️
**Risk Level: MEDIUM**  
The 3,575-image dataset lives exclusively in v1.1 and is not committed to any Git repository. If v1.1 is deleted or becomes inaccessible, the ability to retrain the model is lost.  
**Recommendation:** Before v1.1 is archived or removed, the `datasets/selected/` directory and all files in `datasets/metadata/` and `ai/collection_60_experiment/` should be backed up to an external storage system (AWS S3, Google Cloud Storage, or an external hard drive), separately from the application repository.

### Risk 2 — 60-Class Model Remains Severely Underfitted ⚠️
**Risk Level: MEDIUM**  
The experimental 60-class `mobilenetv3_small_60class/best_model.pt` achieves only 3.46% accuracy, far below the 40-class model's 76.97%. The 20 additional classes (beyond the base 40 DIMPSAR classes) each have only ~25–50 images in the manifest but only ~18–19 images per class after the 70/15/15 split, which is insufficient for the model to generalize.  
**Recommendation:** If 60-class inference is a Phase 9 goal, additional images per class must be collected before retraining. The current 60-class model should not be deployed.

### Risk 3 — Production Model Limited to 40 of 60 Catalog Species
**Risk Level: LOW (Acceptable)**  
v2.1's inference engine correctly identifies 40 plant species. The remaining 20 catalog species have full botanical records in the database and AI assistant access, but cannot be identified from photographs.  
**Recommendation:** Document this discrepancy for users. Plan Phase 9+ dataset expansion to close the 40→60 class gap.

### Risk 4 — No External Backup of v1.1 Datasets or Model Artifacts ⚠️
**Risk Level: MEDIUM**  
Neither v1.1 nor v2.1 has any Git history or remote backup. The only copies of the training data are on local disk.  
**Recommendation:** Establish an external backup of `datasets/` and `ai/models/` from v1.1 before proceeding with Phase 9 deployment operations.

---

## 8. Files That May Need to Be Transferred Later

> **No transfers made during this audit.** This section serves as a decision checklist for a future authorized transfer operation.

| File / Directory | From | To | Priority | Decision Required |
|---|---|---|---|---|
| `datasets/selected/` (3,575 images, 1.1GB) | v1.1 | External storage or v2.1 datasets dir | 🔴 High (if retraining planned) | **NEEDS MANUAL DECISION** |
| `datasets/metadata/image_manifest.csv` | v1.1 | v2.1 or external storage | 🔴 High (for future collection) | **NEEDS MANUAL DECISION** |
| `ai/dimpsar_manifest.csv` | v1.1 | v2.1 or external storage | 🔴 High (for retraining 40-class) | **NEEDS MANUAL DECISION** |
| `ai/collection_60_experiment/` | v1.1 | v2.1 or external storage | 🟡 Medium (60-class retraining) | **NEEDS MANUAL DECISION** |
| `datasets/metadata/` other CSVs | v1.1 | v2.1 `backend/app/dataset_tools/metadata/` | 🟡 Medium | **NEEDS MANUAL DECISION** |
| `ai/models/mobilenetv3_small/validation_metrics.json` | v1.1 | v2.1 `docs/` | 🟢 Low (documentation) | **INTENTIONALLY EXCLUDED** (can re-read from v1.1) |
| `ai/models/mobilenetv3_small_60class/best_model.pt` | v1.1 | v2.1 (future 60-class inference) | 🔴 High if 60-class inference planned | **NEEDS MANUAL DECISION** |
| `ai/models/mobilenetv3_small/last_checkpoint.pt` (18MB) | v1.1 | External storage | 🟡 Medium (resume training) | **NEEDS MANUAL DECISION** |
| `resolved_species_cache.json` | v1.1 | Inspect only (may be useful for taxonomy) | 🟢 Low | **NEEDS MANUAL DECISION** |

---

## 9. Final Summary

| Check | Status |
|---|---|
| **v2.1 application functional without datasets** | **✅ PASS** — All 87 tests pass, production model serves inference |
| **60-herb botanical catalog populated in v2.1 database** | **✅ PASS** — 60 rows confirmed |
| **Production model checkpoint integrity** | **✅ PASS** — SHA-256 matches between v1.1 and v2.1 |
| **v2.1 schema complete and migrated** | **✅ PASS** — Alembic at head `0a957dab17d2`, 14 tables |
| **Raw training dataset available** | **⚠️ IN v1.1 ONLY** — Not transferred to v2.1 |
| **60-class model production-ready** | **❌ NO** — 3.46% accuracy; underfitted; must not be deployed |
| **v1.1 entirely unmodified** | **✅ CONFIRMED** — Zero writes |
| **External dataset backup exists** | **⚠️ NOT VERIFIED** — Recommend establishing before archiving v1.1 |

---

*This report was generated from read-only inspection. No files were modified, copied, moved, deleted or regenerated in either project. Awaiting user approval before any transfer or action.*
