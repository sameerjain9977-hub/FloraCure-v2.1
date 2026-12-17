# FloraCure v2.1 — Dataset, Checkpoints & Botanical Provenance Audit Report

**Date:** 2026-11-24  
**Project:** FloraCure v2.1 — AI-Powered Medicinal Plant Platform  
**Audit Scope:** FloraCure v1.1 Investigation (Strict Read-Only Mode) & v2.1 Architectural Integration  

> **Historical snapshot:** This audit preserves checkpoint and provenance findings from 2026-11-24. Later v2.1 dataset collection changed the available records and counts; use the current manifests and [v2.1 technical report](../../FLORACURE_V2_1_TECHNICAL_REPORT.md) for current dataset status.

---

## 1. Executive Summary

In accordance with strict project guidelines, the pre-existing FloraCure v1.1 repository was thoroughly audited in **STRICT READ-ONLY mode** to investigate dataset history, model checkpoints, external botanical sources, and class mappings.

### Key Audit Findings:
1. **60-Class Dataset vs. Checkpoint**: An experimental 60-class dataset (`ai/collection_60_experiment/`) exists in v1.1 history, combining 40 DIMPSAR classes with 20 additional Indian medicinal plant species. However, the corresponding 60-class model checkpoint (`mobilenetv3_small_60class/best_model.pt`) was an early proof-of-concept trained for only **1 epoch on CPU** (yielding **3.46% accuracy**). It was **never approved or ready for production inference**.
2. **Production Checkpoint**: The authentic production model checkpoint is `mobilenetv3_small/best_model.pt` (SHA-256: `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4`). It was trained for **20 epochs on Apple Silicon GPU (MPS)**, achieves **76.98% validation accuracy** (76.70% macro-F1), and has an output layer of **strictly 40 classes** (`classifier.3.weight` shape: `[40, 1024]`).
3. **Preservation of All 60 Species**: The additional 20 species from SIMPD and CIMPD have **not been discarded**. All 60 species are preserved in the FloraCure v2.1 database, complete with accepted scientific names, botanical families, descriptions, traditional uses, safety precautions, contraindications, GBIF taxon keys, iNaturalist taxon IDs, and source citations.
4. **Clean Architectural Separation**:
   - Classes `0..39` are marked `is_model_supported = True` and bound to `dimpsar_class_id = 0..39` for neural network inference.
   - Classes `40..59` are marked `is_model_supported = False` (`dimpsar_class_id = None`), serving as verified botanical reference records.
   - This ensures the MobileNetV3-Small vision classifier never suffers from out-of-bounds indexing or hallucinations, while the botanical catalog provides rich educational coverage.

---

## 2. Comparative Matrix: 40-Class Production vs. 60-Class Experiment

| Attribute | 40-Class Production Model (`mobilenetv3_small`) | 60-Class Experimental Run (`mobilenetv3_small_60class`) |
| :--- | :--- | :--- |
| **Checkpoint Path** | `backend/app/ml/checkpoints/best_model.pt` | *(Archived experimental in v1)* |
| **SHA-256 Hash** | `ed5e9fac35ae1c974ab5a00e5852f161afe4f29126f93ec333b5ba819df351c4` | `da51e222956cfb9ec9c0e0b3be373b9e4a3bc6c3b6bbbfdff90e59ee20fe7f20` |
| **Classifier Layout** | `Linear(in_features=1024, out_features=40)` | `Linear(in_features=1024, out_features=60)` |
| **Training Duration** | 20 Epochs | 1 Epoch |
| **Hardware** | Apple Silicon MPS | CPU |
| **Validation Accuracy** | **76.98%** (0.7698) | **3.46%** (0.0346) |
| **Validation Macro-F1** | **76.70%** (0.7670) | **0.11%** (0.0011) |
| **Status in v2.1** | **ACTIVE PRODUCTION INFERENCE ENGINE** | **DOCUMENTED & ARCHIVED** |

---

## 3. External Botanical Sources & Attributions

External botanical datasets and taxonomies collected in v1 have been cataloged and integrated into FloraCure v2.1 under `backend/app/dataset_tools/`:

### 1. DIMPSAR (Whole Plant Dataset)
- **Coverage:** 40 Canonical classes (indices 0..39)
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Source:** Mendeley Data (DOI: 10.17632/dcyvdpm3vd.1)
- **Attribution:** "DIMPSAR Whole Plant Dataset (Mendeley Data / CC BY 4.0) & GBIF/iNaturalist taxonomic records."

### 2. SIMPD (South Indian Medicinal Plants Dataset)
- **Coverage:** 20 South Indian medicinal plant species (18 overlapping target taxa)
- **Taxa Added to v2.1 Catalog:** Turmeric, Bhringraj, Vasaka, Pirandai, Keezhanelli, Avaram, Thuthi, Sirupeelai, Agathi, Ber, Canna, Ixora
- **License:** Creative Commons Attribution-NonCommercial 3.0 (CC BY-NC 3.0)
- **Citation:** Arunachalam et al., *Data in Brief* 2025 (Mendeley Data DOI: 10.17632/9d89vjcghv.2)
- **Attribution:** "SIMPD dataset & GBIF/iNaturalist taxonomic records under CC BY-NC 3.0."

### 3. CIMPD (Central India Medicinal Plants Dataset)
- **Coverage:** 23 species (excised leaves captured on uniform white background under laboratory lighting)
- **Taxa Added to v2.1 Catalog:** Bael, Parijat, Custard Apple, Jackfruit, Kachnar, Satyanashi, Barleria, Lantana
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Citation:** Singh, Tomar, Tiwari et al., *Data in Brief* 2025 (DOI: 10.1016/j.dib.2025.112154)
- **Attribution:** "CIMPD dataset & GBIF/iNaturalist taxonomic records under CC BY 4.0."

### 4. Global Biodiversity Information Facility (GBIF)
- **Role:** Primary taxonomic backbone and taxon key authority
- **License:** CC0, CC-BY, CC-BY-NC
- **Integration:** All 60 herb records store valid `gbif_taxon_key` values linking directly to `https://www.gbif.org/species/{key}`.

### 5. iNaturalist API
- **Role:** Research-grade field observation metadata and community photographic media
- **Integration:** All 60 herb records store `inaturalist_taxon_id` values linking to `https://www.inaturalist.org/taxa/{id}`.

### 6. Pl@ntNet-300K, PlantVillage & PlantDoc
- **Pl@ntNet-300K (Zenodo):** Selective benchmark under CC BY-SA 4.0.
- **PlantVillage:** Evaluated and audited; contains agricultural crops (apple scab, tomato blight, corn rust) with **0 / 60 overlap** with FloraCure's medicinal plants list.
- **PlantDoc:** Scraped from third-party image searches with high legal/copyright risk; properly rejected in v1 dataset tools and excluded from v2.1.

---

## 4. Reused Dataset Tools & Collection Pipeline in v2.1

To preserve collection workflows without touching v1, the following modules have been replicated into `backend/app/dataset_tools/`:
- `sources/`: `gbif.py`, `inaturalist.py`, `cimpd.py`, `simpd.py`, `plantnet.py`, `plantvillage.py`, `plantdoc.py`
- `quality/`: `deduplication.py`, `resolution_filter.py`, `corrupt_check.py`, `blur_exposure.py`
- `verification/`: `attribution.py`, `review_helper.py`
- `metadata/`: `species_registry.csv`, `source_licences.csv`, `source_comparison.csv`
- `orchestrator.py`, `batch_collector.py`, `pilot_collector.py`

---

## 5. Summary of 60 Canonical Herb Entries in Database

```
Class IDs 0–39  (Model Supported = True, DIMPSAR):
  0: Aloe Vera, 1: Amla, 2: Amruta Balli, 3: Arali, 4: Ashoka, 5: Ashwagandha,
  6: Avocado, 7: Bamboo, 8: Basale, 9: Betel, 10: Betel Nut, 11: Brahmi,
  12: Castor, 13: Curry Leaf, 14: Doddapatre, 15: Ekka, 16: Ganike, 17: Guava,
  18: Geranium, 19: Henna, 20: Hibiscus, 21: Honge, 22: Insulin Plant, 23: Jasmine,
  24: Lemon, 25: Lemongrass, 26: Mango, 27: Mint, 28: Nagadali, 29: Neem,
  30: Nithyapushpa, 31: Nooni, 32: Papaya, 33: Pepper, 34: Pomegranate,
  35: Raktachandini, 36: Rose, 37: Sapota, 38: Tulsi, 39: Wood Sorrel.

Class IDs 40–59 (Model Supported = False, Botanical Reference):
  40: Turmeric (SIMPD), 41: Bhringraj (SIMPD), 42: Vasaka (SIMPD),
  43: Bael (CIMPD), 44: Parijat (CIMPD), 45: Pirandai (SIMPD),
  46: Keezhanelli (SIMPD), 47: Avaram (SIMPD), 48: Thuthi (SIMPD),
  49: Sirupeelai (SIMPD), 50: Agathi (SIMPD), 51: Ber (SIMPD),
  52: Custard Apple (CIMPD), 53: Jackfruit (CIMPD), 54: Kachnar (CIMPD),
  55: Satyanashi (CIMPD), 56: Barleria (CIMPD), 57: Canna (SIMPD),
  58: Ixora (SIMPD), 59: Lantana (CIMPD).
```
