# FloraCure v2.0 — Asset Migration Report

## Executive Summary
This report documents the asset audit performed during Phase 0 on the existing **FloraCure v1.1** project (`/Users/sameerjain/Documents/floracure version-1.1`). In accordance with non-negotiable rules, all inspections were executed in **read-only mode**. The original v1 repository has not been modified, overwritten, or altered in any manner.

---

## 1. Machine Learning Model Checkpoint Audit

### 1.1 Primary Checkpoint (`best_model.pt`)
- **Source Location in v1:**
  - `ai/models/mobilenetv3_small/best_model.pt`
  - `ai/models/mobilenetv3_small/share_package/model/best_model.pt`
- **File Size:** `6,379,191 bytes` (~6.08 MB)
- **SHA-256 Checksum:** `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`
- **Model Architecture:** `torchvision.models.mobilenet_v3_small(weights=None)`
- **Classifier Topology:**
  - `classifier[0]`: `Linear(in_features=576, out_features=1024, bias=True)`
  - `classifier[1]`: `Hardswish()`
  - `classifier[2]`: `Dropout(p=0.2, inplace=True)`
  - `classifier[3]`: `Linear(in_features=1024, out_features=40, bias=True)`
- **Class Output Dimension:** Exactly 40 classes.
- **Verification Result:** The checkpoint loads cleanly in PyTorch without errors (`weights_only=True` compatible). Layer weights match expected tensor shapes.
- **Migration Plan for v2:** Copy `best_model.pt` into `backend/app/ml/checkpoints/mobilenetv3_small_best.pt` with runtime SHA-256 validation on service startup.

### 1.2 Training & Evaluation Checkpoint (`last_checkpoint.pt`)
- **Source Location in v1:** `ai/models/mobilenetv3_small/last_checkpoint.pt`
- **File Size:** `18,988,784 bytes` (~18.11 MB)
- **SHA-256 Checksum:** `39e5dd357c898fd47cda13bd5f25283cf8bdadd0f1aee207646c01f5399aa577`
- **Notes:** Contains full optimizer states and epoch checkpoints from epoch 20 training. Preserved in v1; not required for runtime deployment in v2, but documented for reproducibility.

---

## 2. 40-Class Dataset Label Mapping & Taxonomy

### 2.1 Canonical Class Mapping
Extracted from checkpoint metadata and `ai/models/mobilenetv3_small/share_package/labels/dimpsar_labels.py`:

| Index | Canonical Common Name | Original Dataset Label | Taxon Verification Status |
|:-----:|:---------------------|:-----------------------|:--------------------------|
| 0 | Aloe Vera | Aloevera | Verified (DIMPSAR) |
| 1 | Amla | Amla | Verified (DIMPSAR) |
| 2 | Amruta Balli | Amruta_Balli | Verified (DIMPSAR) |
| 3 | Arali | Arali | Verified (DIMPSAR) |
| 4 | Ashoka | Ashoka | Verified (DIMPSAR) |
| 5 | Ashwagandha | Ashwagandha | Verified (DIMPSAR) |
| 6 | Avocado | Avacado | Verified (DIMPSAR) |
| 7 | Bamboo | Bamboo | Verified (DIMPSAR) |
| 8 | Basale | Basale | Verified (DIMPSAR) |
| 9 | Betel | Betel | Verified (DIMPSAR) |
| 10 | Betel Nut | Betel_Nut | Verified (DIMPSAR) |
| 11 | Brahmi | Brahmi | Verified (DIMPSAR) |
| 12 | Castor | Castor | Verified (DIMPSAR) |
| 13 | Curry Leaf | Curry_Leaf | Verified (DIMPSAR) |
| 14 | Doddapatre | Doddapatre | Verified (DIMPSAR) |
| 15 | Ekka | Ekka | Verified (DIMPSAR) |
| 16 | Ganike | Ganike | Verified (DIMPSAR) |
| 17 | Guava | Gauva | Verified (DIMPSAR) |
| 18 | Geranium | Geranium | Verified (DIMPSAR) |
| 19 | Henna | Henna | Verified (DIMPSAR) |
| 20 | Hibiscus | Hibiscus | Verified (DIMPSAR) |
| 21 | Honge | Honge | Verified (DIMPSAR) |
| 22 | Insulin Plant | Insulin | Verified (DIMPSAR) |
| 23 | Jasmine | Jasmine | Verified (DIMPSAR) |
| 24 | Lemon | Lemon | Verified (DIMPSAR) |
| 25 | Lemongrass | Lemon_grass | Verified (DIMPSAR) |
| 26 | Mango | Mango | Verified (DIMPSAR) |
| 27 | Mint | Mint | Verified (DIMPSAR) |
| 28 | Nagadali | Nagadali | Verified (DIMPSAR) |
| 29 | Neem | Neem | Verified (DIMPSAR) |
| 30 | Nithyapushpa | Nithyapushpa | Verified (DIMPSAR) |
| 31 | Nooni | Nooni | Verified (DIMPSAR) |
| 32 | Papaya | Pappaya | Verified (DIMPSAR) |
| 33 | Pepper | Pepper | Verified (DIMPSAR) |
| 34 | Pomegranate | Pomegranate | Verified (DIMPSAR) |
| 35 | Raktachandini | Raktachandini | Verified (DIMPSAR) |
| 36 | Rose | Rose | Verified (DIMPSAR) |
| 37 | Sapota | Sapota | Verified (DIMPSAR) |
| 38 | Tulsi | Tulasi | Verified (DIMPSAR) |
| 39 | Wood Sorrel | Wood_sorel | Verified (DIMPSAR) |

---

## 3. Image Preprocessing Pipeline Verification

To ensure identical predictions to the trained model, the v2 inference service must replicate the exact preprocessing specifications:

1. **Format Validation:** Allowed image formats: `JPEG`, `PNG`, `WEBP`. Maximum file size: `5 MB`.
2. **Color Mode:** Convert image to `RGB` (discard alpha channels or palette indices).
3. **Letterbox Resize (`LetterboxResize`):**
   - Target Dimension: `224 x 224` pixels.
   - Interpolation: `PIL.Image.Resampling.BILINEAR`.
   - Centering: `(0.5, 0.5)`.
   - Padding Color: RGB `(124, 116, 104)` (neutral gray-brown border color used in training).
4. **Tensor Normalization:**
   - ImageNet Mean: `[0.485, 0.456, 0.406]`
   - ImageNet Standard Deviation: `[0.229, 0.224, 0.225]`
5. **Inference Execution:**
   - Single-image batch shape: `[1, 3, 224, 224]`
   - Softmax normalization applied over output logits.
   - Return top-k predictions with confidence scores $\in [0.0, 1.0]$.

---

## 4. Historical Evaluation Metrics

Preserved directly from the v1 training metadata (`validation_metrics.json` and `best_model.pt` metadata):
- **Best Validation Epoch:** Epoch 20
- **Validation Sample Count:** 886 images
- **Macro F1 Score:** `0.7670` (76.70%)
- **Validation Accuracy:** `0.7698` (76.98%)
- **Macro Precision:** `0.7939` (79.39%)
- **Macro Recall:** `0.7696` (76.96%)
- **Training Loss:** `0.8255`
- **Training Device:** Apple Silicon MPS (`torch.device("mps")`)

---

## 5. Botanical Data & Knowledge Base Assets

### 5.1 Species Taxonomy (`resolved_species_cache.json`)
- **Source:** `/Users/sameerjain/Documents/floracure version-1.1/resolved_species_cache.json`
- **Content:** 60 species cross-referenced against Global Biodiversity Information Facility (GBIF) and iNaturalist.
- **Usage in v2:** Populates `herbs` table with verified binomial scientific names, botanical families, GBIF taxon keys, and known synonyms.

### 5.2 Cultivation & Care Guidelines
- **Source:** `backend/app/services/agent_service.py` (`CARE_GUIDELINES`)
- **Content:** Detailed horticultural requirements (sunlight, soil pH, watering cycle, climate tolerance, sustainable harvesting techniques) for key medicinal plants.
- **Usage in v2:** Integrated into the authenticated AI Botanical Agent tool registry (`get_cultivation_guide`).

---

## 6. Migration Plan & Safety Safeguards
1. **Zero-Alteration Policy:** All v1 directories remain read-only.
2. **Selective Extraction:** Only verified code logic (preprocessing, label dictionary, model weights, botanical facts) is migrated into new v2 modules.
3. **Integrity Verification:** The v2 backend startup procedure will compute the SHA-256 hash of `mobilenetv3_small_best.pt` and compare it against `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`. If a mismatch occurs, the service will refuse to run inference.
