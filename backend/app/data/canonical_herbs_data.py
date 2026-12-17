"""
FloraCure – Canonical Herb Catalog Data (60 Verified Species)
Preserves 40 canonical DIMPSAR model-supported classes (0..39)
and 20 verified regional Indian medicinal botanical reference species.
"""

import json
from pathlib import Path

DATA_JSON_PATH = Path(__file__).parent / "canonical_herbs_data.json"

with open(DATA_JSON_PATH, "r", encoding="utf-8") as _f:
    CANONICAL_HERBS_CATALOG = json.load(_f)
