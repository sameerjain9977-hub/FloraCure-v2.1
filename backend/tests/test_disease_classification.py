"""FloraCure v2.1 — Independent Plant Disease Classification & Unified Dual-Model Tests."""

from __future__ import annotations

import csv
import json
from io import BytesIO
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.core.security import create_access_token, get_password_hash
from backend.app.database.session import SessionLocal
from backend.app.main import app
from backend.app.ml.disease_inference import (
    DiseaseInferenceError,
    get_disease_classifier,
)
from backend.app.ml.disease_pipeline.train_and_eval import (
    _compute_confusion_matrix,
    build_disease_mobilenetv3,
)
from backend.app.ml.inference import PlantInferenceError
from backend.app.models.identification import IdentificationHistory
from backend.app.models.user import User

PROJECT_ROOT = Path(__file__).resolve().parents[2]
HERB_CHECKPOINT = PROJECT_ROOT / "backend/app/ml/checkpoints/best_model.pt"
DISEASE_CHECKPOINT = PROJECT_ROOT / "backend/app/ml/checkpoints/disease_best_model.pt"
DISEASE_MANIFEST = PROJECT_ROOT / "datasets/disease/metadata/disease_split_manifest.csv"
DISEASE_EVAL_REPORT = PROJECT_ROOT / "datasets/disease/metadata/disease_evaluation_report.json"

client = TestClient(app)


def _make_test_image_bytes(color=(38, 128, 62), size=(240, 240)) -> bytes:
    img = Image.new("RGB", size, color=color)
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture(scope="module")
def auth_headers():
    db = SessionLocal()
    try:
        email = "disease.test.user@floracure.org"
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                hashed_password=get_password_hash("DiseasePass123!"),
                full_name="Disease Test User",
                role="user",
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        token = create_access_token(subject=user.id)
        return {"Authorization": f"Bearer {token}"}, user.id
    finally:
        db.close()


def _cleanup_scan(scan_id: str | None) -> None:
    if not scan_id:
        return
    db = SessionLocal()
    try:
        rec = db.query(IdentificationHistory).filter(IdentificationHistory.id == scan_id).first()
        if rec:
            for rel in (rec.image_path, rec.thumbnail_path):
                if rel:
                    p = (PROJECT_ROOT / rel.lstrip("/")).resolve()
                    if p.is_file():
                        p.unlink()
            db.delete(rec)
            db.commit()
    finally:
        db.close()


@pytest.mark.skipif(not DISEASE_MANIFEST.is_file(), reason="Prepared disease dataset manifest not present")
def test_disease_dataset_splits_and_leakage_free():
    rows = list(csv.DictReader(DISEASE_MANIFEST.open("r", encoding="utf-8")))
    assert len(rows) > 0

    by_split = {"train": [], "val": [], "test": []}
    for r in rows:
        assert r["license"] == "CC0 1.0"
        by_split[r["split"]].append(r)

    assert len(by_split["train"]) > 0
    assert len(by_split["val"]) > 0
    assert len(by_split["test"]) > 0

    # All 8 disease classes must be present in each split
    for split_name, split_rows in by_split.items():
        classes_in_split = {int(r["class_id"]) for r in split_rows}
        assert classes_in_split == set(range(8)), f"Missing classes in {split_name}: {classes_in_split}"

    # Zero MD5 or image_path leakage across splits
    for a, b in (("train", "val"), ("train", "test"), ("val", "test")):
        md5_a = {r["md5"] for r in by_split[a]}
        md5_b = {r["md5"] for r in by_split[b]}
        path_a = {r["image_path"] for r in by_split[a]}
        path_b = {r["image_path"] for r in by_split[b]}
        assert not (md5_a & md5_b), f"MD5 leakage between {a} and {b}"
        assert not (path_a & path_b), f"Path leakage between {a} and {b}"


@pytest.mark.skipif(
    not (DISEASE_CHECKPOINT.is_file() and DISEASE_EVAL_REPORT.is_file()),
    reason="Trained disease checkpoint or evaluation report not present",
)
def test_disease_checkpoint_integrity_and_evaluation_metrics():
    assert HERB_CHECKPOINT.is_file(), "Herb checkpoint must remain preserved alongside disease checkpoint"

    report = json.loads(DISEASE_EVAL_REPORT.read_text(encoding="utf-8"))
    assert report["evaluation_split"] == "test"
    assert report["num_test_samples"] > 0
    assert 0.0 <= report["accuracy"] <= 1.0
    assert 0.0 <= report["macro_precision"] <= 1.0
    assert 0.0 <= report["macro_recall"] <= 1.0
    assert 0.0 <= report["macro_f1"] <= 1.0
    assert len(report["confusion_matrix"]) == 8
    assert all(len(row) == 8 for row in report["confusion_matrix"])

    classifier = get_disease_classifier()
    img = Image.new("RGB", (256, 256), color=(65, 130, 50))
    preds = classifier.predict_image(img, top_k=3)
    assert len(preds) == 3
    assert preds[0]["confidence"] >= preds[1]["confidence"] >= preds[2]["confidence"]
    assert 0.0 <= sum(p["confidence"] for p in preds) <= 1.0005
    assert preds[0]["disease_key"] in classifier.class_names


@pytest.mark.skipif(
    not (HERB_CHECKPOINT.is_file() and DISEASE_CHECKPOINT.is_file()),
    reason="Both trained .pt checkpoints required for full unified inference test",
)
def test_unified_identification_returns_both_models(auth_headers):
    headers, _ = auth_headers
    img_bytes = _make_test_image_bytes()
    resp = client.post(
        "/api/v1/identification",
        headers=headers,
        files={"image": ("leaf_test.jpg", img_bytes, "image/jpeg")},
    )
    assert resp.status_code == 201
    data = resp.json()
    try:
        assert "scan_id" in data
        assert "predicted_label" in data
        assert len(data["top_predictions"]) == 3
        assert data["herb_prediction"]["available"] is True
        assert data["herb_prediction"]["status"] in {"confident", "uncertain"}
        assert data["disease_prediction"]["available"] is True
        assert data["disease_prediction"]["status"] in {"confident", "uncertain"}
        assert len(data["disease_prediction"]["top_predictions"]) == 3
    finally:
        _cleanup_scan(data.get("scan_id"))


class _DummyHerbClassifier:
    def __init__(self, confidence: float = 0.88):
        self.confidence = confidence

    def predict_image(self, image, top_k: int = 3):
        return [
            {"class_id": 0, "herb_name": "Tulsi", "confidence": self.confidence},
            {"class_id": 1, "herb_name": "Neem", "confidence": round(max(0.0, 1.0 - self.confidence) / 2, 4)},
            {"class_id": 2, "herb_name": "Mint", "confidence": 0.02},
        ][:top_k]


class _DummyDiseaseClassifier:
    def __init__(self, confidence: float = 0.84):
        self.confidence = confidence

    def predict_image(self, image, top_k: int = 3):
        return [
            {
                "class_id": 4,
                "disease_key": "Powdery_Mildew",
                "display_name": "Powdery Mildew",
                "confidence": self.confidence,
                "is_healthy": False,
                "severity_level": "moderate",
                "guidance_topic_id": "powdery-mildew",
                "summary": "White surface fungal mycelium patches.",
            },
            {
                "class_id": 0,
                "disease_key": "Healthy_Leaf",
                "display_name": "Healthy Foliage",
                "confidence": 0.08,
                "is_healthy": True,
                "severity_level": "none",
                "guidance_topic_id": None,
                "summary": "Healthy leaf.",
            },
        ][:top_k]


def test_independent_disease_failure_still_returns_herb_prediction(auth_headers, monkeypatch):
    import backend.app.api.v1.endpoints.identification as id_ep

    monkeypatch.setattr(id_ep, "get_plant_classifier", lambda: _DummyHerbClassifier(confidence=0.91))

    def _fail_disease():
        raise DiseaseInferenceError("Disease model intentionally unavailable")

    monkeypatch.setattr(id_ep, "get_disease_classifier", _fail_disease)

    headers, _ = auth_headers
    resp = client.post(
        "/api/v1/identification",
        headers=headers,
        files={"image": ("herb_only.jpg", _make_test_image_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 201
    data = resp.json()
    try:
        assert data["herb_prediction"]["available"] is True
        assert data["herb_prediction"]["status"] == "confident"
        assert data["herb_prediction"]["predicted_label"] == "Tulsi"
        assert data["disease_prediction"]["available"] is False
        assert data["disease_prediction"]["status"] == "unavailable"
        assert "intentionally unavailable" in data["disease_prediction"]["message"]
    finally:
        _cleanup_scan(data.get("scan_id"))


def test_independent_herb_failure_still_returns_disease_prediction(auth_headers, monkeypatch):
    import backend.app.api.v1.endpoints.identification as id_ep

    def _fail_herb():
        raise PlantInferenceError("Herb model intentionally unavailable")

    monkeypatch.setattr(id_ep, "get_plant_classifier", _fail_herb)
    monkeypatch.setattr(id_ep, "get_disease_classifier", lambda: _DummyDiseaseClassifier(confidence=0.87))

    headers, _ = auth_headers
    resp = client.post(
        "/api/v1/identification",
        headers=headers,
        files={"image": ("disease_only.jpg", _make_test_image_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 201
    data = resp.json()
    try:
        assert data["herb_prediction"]["available"] is False
        assert data["herb_prediction"]["status"] == "unavailable"
        assert data["predicted_label"] == "Unavailable"
        assert data["disease_prediction"]["available"] is True
        assert data["disease_prediction"]["status"] == "confident"
        assert data["disease_prediction"]["disease_key"] == "Powdery_Mildew"
    finally:
        _cleanup_scan(data.get("scan_id"))


def test_both_models_failing_returns_503(auth_headers, monkeypatch):
    import backend.app.api.v1.endpoints.identification as id_ep

    monkeypatch.setattr(
        id_ep,
        "get_plant_classifier",
        lambda: (_ for _ in ()).throw(PlantInferenceError("Herb model down")),
    )
    monkeypatch.setattr(
        id_ep,
        "get_disease_classifier",
        lambda: (_ for _ in ()).throw(DiseaseInferenceError("Disease model down")),
    )

    headers, _ = auth_headers
    resp = client.post(
        "/api/v1/identification",
        headers=headers,
        files={"image": ("both_fail.jpg", _make_test_image_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 503
    assert "Both AI models failed" in resp.json()["detail"]


def test_confidence_threshold_uncertain_states(auth_headers, monkeypatch):
    import backend.app.api.v1.endpoints.identification as id_ep

    monkeypatch.setattr(id_ep, "get_plant_classifier", lambda: _DummyHerbClassifier(confidence=0.32))
    monkeypatch.setattr(id_ep, "get_disease_classifier", lambda: _DummyDiseaseClassifier(confidence=0.41))

    headers, _ = auth_headers
    resp = client.post(
        "/api/v1/identification",
        headers=headers,
        files={"image": ("uncertain.jpg", _make_test_image_bytes(), "image/jpeg")},
    )
    assert resp.status_code == 201
    data = resp.json()
    try:
        assert data["herb_prediction"]["status"] == "uncertain"
        assert "threshold" in data["herb_prediction"]["message"].lower()
        assert data["disease_prediction"]["status"] == "uncertain"
        assert "threshold" in data["disease_prediction"]["message"].lower()
    finally:
        _cleanup_scan(data.get("scan_id"))


def test_disease_architecture_and_confusion_matrix_helper():
    model = build_disease_mobilenetv3(num_classes=8, pretrained=False)
    x = torch.randn(2, 3, 224, 224)
    out = model(x)
    assert out.shape == (2, 8)

    cm = _compute_confusion_matrix(
        targets=torch.tensor([0, 1, 1, 2]),
        preds=torch.tensor([0, 1, 0, 2]),
        num_classes=3,
    )
    assert cm == [
        [1, 0, 0],
        [1, 1, 0],
        [0, 0, 1],
    ]
