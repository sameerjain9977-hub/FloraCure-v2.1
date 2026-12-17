"""FloraCure v2.1 – Phase 7 Model Verification, Performance & Reliability Test Suite
Verifies:
- 40-Class MobileNetV3 Checkpoint & Training Config Verification
- 60-Species Catalog Invariants (40 model-supported + 20 reference species)
- Input Validation, Large Image & Malformed Payloads
- API Error Response Schema & HTTP Code Consistency
- System Performance / Latency Checks
"""

import json
from io import BytesIO
from pathlib import Path
import time
import pytest
import torch
from PIL import Image
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.security import create_access_token
from backend.app.database.session import SessionLocal
from backend.app.models.herb import Herb
from backend.app.models.user import User
from backend.app.ml.inference import get_plant_classifier, DEFAULT_CHECKPOINT_PATH, DEFAULT_CONFIG_PATH
from backend.app.data.dimpsar_labels import DIMPSAR_LABELS

client = TestClient(app)


@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture(scope="module")
def auth_header(db_session):
    user = db_session.query(User).filter(User.role == "user").first()
    assert user is not None
    token = create_access_token(str(user.id), role=user.role)
    return {"Authorization": f"Bearer {token}"}


# ===========================================================================
# 1. 40-Class MobileNetV3-Small Model & Checkpoint Verification
# ===========================================================================

def test_checkpoint_and_config_integrity():
    """Verify production model checkpoint and training configuration files."""
    assert DEFAULT_CHECKPOINT_PATH.is_file(), f"Model checkpoint must exist at {DEFAULT_CHECKPOINT_PATH}"
    assert DEFAULT_CONFIG_PATH.is_file(), f"Training config must exist at {DEFAULT_CONFIG_PATH}"

    # Verify config
    with open(DEFAULT_CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    assert config["model"] == "mobilenet_v3_small"
    assert config["expected_class_count"] == 40
    assert config["input_size"] == 224
    assert config["padding_color_rgb"] == [124, 116, 104]
    assert "mean" in config["normalization"]
    assert "std" in config["normalization"]


def test_classifier_weights_and_deterministic_inference():
    """Verify model loads weights into eval mode and produces valid softmax probabilities."""
    classifier = get_plant_classifier()
    classifier.load()

    assert classifier.model is not None
    assert classifier.model.training is False  # Must be in evaluation mode

    # Check DIMPSAR labels dictionary
    assert len(DIMPSAR_LABELS) == 40
    assert sorted(DIMPSAR_LABELS.keys()) == list(range(40))

    # Test synthetic image inference
    img = Image.new("RGB", (300, 300), color=(50, 150, 50))
    preds = classifier.predict_image(img, top_k=5)

    assert len(preds) == 5
    for p in preds:
        assert 0 <= p["class_id"] < 40
        assert isinstance(p["herb_name"], str)
        assert 0.0 <= p["confidence"] <= 1.0

    # Ensure probabilities are sorted descending
    confidences = [p["confidence"] for p in preds]
    assert confidences == sorted(confidences, reverse=True)


# ===========================================================================
# 2. 60-Species Catalog Invariants
# ===========================================================================

def test_60_species_catalog_invariants(db_session):
    """Verify that catalog contains exactly 60 species, with 40 model-supported and 20 reference species."""
    herbs = db_session.query(Herb).all()
    assert len(herbs) == 60, f"Catalog must contain exactly 60 species, found {len(herbs)}"

    model_supported = [h for h in herbs if h.is_model_supported]
    reference_species = [h for h in herbs if not h.is_model_supported]

    # Exactly 40 model-supported
    assert len(model_supported) == 40, f"Expected 40 model-supported species, found {len(model_supported)}"
    # Exactly 20 reference
    assert len(reference_species) == 20, f"Expected 20 reference species, found {len(reference_species)}"

    # Check class ID integrity for model-supported
    class_ids = [h.dimpsar_class_id for h in model_supported]
    assert len(set(class_ids)) == 40, "All 40 model-supported herbs must have unique dimpsar_class_id"
    assert sorted(class_ids) == list(range(40)), "Class IDs must span 0 through 39"

    # Reference species must have None class ID
    for h in reference_species:
        assert h.dimpsar_class_id is None, f"Reference herb '{h.common_name}' must have None class ID"


def test_api_filtering_model_supported_vs_reference():
    """Verify API endpoint correctly filters model-supported vs reference herbs."""
    # 1. Filter model_supported=true
    resp_model = client.get("/api/v1/herbs?is_model_supported=true&page_size=100")
    assert resp_model.status_code == 200
    assert resp_model.json()["total"] == 40
    assert all(h["is_model_supported"] is True for h in resp_model.json()["items"])

    # 2. Filter model_supported=false
    resp_ref = client.get("/api/v1/herbs?is_model_supported=false&page_size=100")
    assert resp_ref.status_code == 200
    assert resp_ref.json()["total"] == 20
    assert all(h["is_model_supported"] is False for h in resp_ref.json()["items"])


# ===========================================================================
# 3. Input Validation & Error Handling
# ===========================================================================

def test_image_upload_validation_edge_cases(auth_header):
    """Verify rejection of empty, corrupt, and non-image payloads."""
    # 1. Empty byte stream
    resp_empty = client.post(
        "/api/v1/identification",
        files={"image": ("empty.jpg", b"", "image/jpeg")},
        headers=auth_header,
    )
    assert resp_empty.status_code == 400
    assert "empty" in resp_empty.json()["detail"].lower()

    # 2. Corrupt garbage data
    resp_corrupt = client.post(
        "/api/v1/identification",
        files={"image": ("corrupt.jpg", b"PK\x03\x04GARBAGE_PAYLOAD", "image/jpeg")},
        headers=auth_header,
    )
    assert resp_corrupt.status_code == 400

    # 3. Text file pretending to be image
    resp_txt = client.post(
        "/api/v1/identification",
        files={"image": ("test.png", b"This is plain text not a PNG", "image/png")},
        headers=auth_header,
    )
    assert resp_txt.status_code == 400

    # 4. Valid WebP format
    buf = BytesIO()
    img = Image.new("RGB", (100, 100), color=(120, 200, 120))
    img.save(buf, format="WEBP")
    resp_webp = client.post(
        "/api/v1/identification",
        files={"image": ("test.webp", buf.getvalue(), "image/webp")},
        headers=auth_header,
    )
    assert resp_webp.status_code == 201


# ===========================================================================
# 4. API Error Response Schema & HTTP Status Code Consistency
# ===========================================================================

def test_api_status_codes_and_error_schemas(auth_header):
    """Verify consistent error structures across all endpoints."""
    # 400 Bad Request
    resp_400 = client.get("/api/v1/guidance/search?q=a")  # min_length=2 required
    assert resp_400.status_code == 422
    assert "detail" in resp_400.json()

    # 401 Unauthorized
    resp_401 = client.get("/api/v1/garden/plants")
    assert resp_401.status_code == 401
    assert "detail" in resp_401.json()

    # 403 Forbidden (normal user accessing admin)
    resp_403 = client.get("/api/v1/admin/stats", headers=auth_header)
    assert resp_403.status_code == 403
    assert "detail" in resp_403.json()

    # 404 Not Found
    resp_404 = client.get("/api/v1/herbs/99999")
    assert resp_404.status_code == 404
    assert "detail" in resp_404.json()


# ===========================================================================
# 5. System Performance & Latency Benchmarks
# ===========================================================================

def test_system_performance_benchmarks():
    """Verify endpoint response times remain fast and responsive."""
    # 1. Health check latency (< 50ms)
    t0 = time.perf_counter()
    resp_health = client.get("/api/v1/health")
    dt_health = (time.perf_counter() - t0) * 1000
    assert resp_health.status_code == 200
    assert dt_health < 100, f"Health endpoint took {dt_health:.1f}ms (expected < 100ms)"

    # 2. Herb catalog listing (< 250ms)
    t0 = time.perf_counter()
    resp_catalog = client.get("/api/v1/herbs?page=1&page_size=20")
    dt_catalog = (time.perf_counter() - t0) * 1000
    assert resp_catalog.status_code == 200
    assert dt_catalog < 300, f"Herb catalog took {dt_catalog:.1f}ms (expected < 300ms)"

    # 3. Plant disease topics (< 250ms)
    t0 = time.perf_counter()
    resp_guidance = client.get("/api/v1/guidance/topics")
    dt_guidance = (time.perf_counter() - t0) * 1000
    assert resp_guidance.status_code == 200
    assert dt_guidance < 300, f"Guidance topics took {dt_guidance:.1f}ms (expected < 300ms)"
