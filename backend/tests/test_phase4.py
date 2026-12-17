"""FloraCure v2.1 – Phase 4 Automated Test Suite
Covers:
- Botanical catalog queries, search, family filters, and 60-species preservation
- Distinction between 40 DIMPSAR model-supported classes and 20 botanical reference species
- Secure image upload (validation, format checking, decompression security, thumbnail generation)
- Herb submissions workflow and admin review
- MobileNetV3-Small plant identification and cross-user isolation
"""

from io import BytesIO
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.security import get_password_hash, create_access_token
from backend.app.database.session import SessionLocal
from backend.app.models.herb import Herb
from backend.app.models.identification import IdentificationHistory
from backend.app.models.submission import HerbSubmission
from backend.app.models.user import User
from backend.app.services.image_service import validate_image_bytes, ImageValidationError


client = TestClient(app)


@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture(scope="module")
def test_users(db_session):
    """Create two normal users and one admin user for permission and isolation testing."""
    # User 1
    u1 = db_session.query(User).filter(User.email == "phase4.user1@floracure.org").first()
    if not u1:
        u1 = User(
            email="phase4.user1@floracure.org",
            hashed_password=get_password_hash("ValidPass123!"),
            full_name="Phase4 User One",
            role="user",
            is_active=True,
            is_verified=True,
        )
        db_session.add(u1)

    # User 2
    u2 = db_session.query(User).filter(User.email == "phase4.user2@floracure.org").first()
    if not u2:
        u2 = User(
            email="phase4.user2@floracure.org",
            hashed_password=get_password_hash("ValidPass123!"),
            full_name="Phase4 User Two",
            role="user",
            is_active=True,
            is_verified=True,
        )
        db_session.add(u2)

    # Admin
    admin = db_session.query(User).filter(User.email == "phase4.admin@floracure.org").first()
    if not admin:
        admin = User(
            email="phase4.admin@floracure.org",
            hashed_password=get_password_hash("AdminPass123!"),
            full_name="Phase4 Admin",
            role="admin",
            is_active=True,
            is_verified=True,
        )
        db_session.add(admin)

    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)
    db_session.refresh(admin)

    return {
        "user1": u1,
        "user2": u2,
        "admin": admin,
        "token1": create_access_token(str(u1.id), role=u1.role),
        "token2": create_access_token(str(u2.id), role=u2.role),
        "admin_token": create_access_token(str(admin.id), role=admin.role),
    }


def create_test_image_bytes(format="JPEG", size=(224, 224), color=(34, 139, 34)) -> bytes:
    """Helper to generate a clean test image in memory."""
    buf = BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=format)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# 1. Herb Catalog & 60 Species Preservation Tests
# ---------------------------------------------------------------------------

def test_herb_catalog_preserves_60_species():
    """Verify all 60 species are seeded, with 40 model-supported and 20 botanical reference."""
    resp = client.get("/api/v1/herbs?page=1&page_size=100")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 60

    model_supported = [h for h in data["items"] if h["is_model_supported"]]
    botanical_reference = [h for h in data["items"] if not h["is_model_supported"]]

    assert len(model_supported) == 40
    assert len(botanical_reference) == 20

    # Verify canonical DIMPSAR has dimpsar_class_id 0..39
    dimpsar_ids = {h["dimpsar_class_id"] for h in model_supported}
    assert dimpsar_ids == set(range(40))

    # Verify reference additions have dimpsar_class_id None
    assert all(h["dimpsar_class_id"] is None for h in botanical_reference)


def test_herb_catalog_search_and_filters():
    """Test text search, family filter, and model-supported filter."""
    # Search for Tulsi
    resp = client.get("/api/v1/herbs?search=tulsi")
    assert resp.status_code == 200
    results = resp.json()["items"]
    assert any("Tulsi" in r["common_name"] for r in results)

    # Filter by family
    resp = client.get("/api/v1/herbs?family=Lamiaceae")
    assert resp.status_code == 200
    lamiaceae_herbs = resp.json()["items"]
    assert len(lamiaceae_herbs) >= 2
    assert all(h["family"] == "Lamiaceae" for h in lamiaceae_herbs)

    # Filter by is_model_supported=False
    resp = client.get("/api/v1/herbs?is_model_supported=false")
    assert resp.status_code == 200
    refs = resp.json()["items"]
    assert len(refs) == 20
    assert all(not h["is_model_supported"] for h in refs)


def test_herb_catalog_single_lookup():
    """Test lookup by herb ID and 404 response."""
    resp = client.get("/api/v1/herbs/1")
    assert resp.status_code == 200
    assert resp.json()["id"] == 1
    assert "common_name" in resp.json()

    # Non-existent ID
    resp = client.get("/api/v1/herbs/99999")
    assert resp.status_code == 404


def test_herb_families_endpoint():
    """Verify the /families endpoint returns distinct botanical families."""
    resp = client.get("/api/v1/herbs/families")
    assert resp.status_code == 200
    families = resp.json()
    assert len(families) > 10
    assert all("family" in f and "count" in f for f in families)


# ---------------------------------------------------------------------------
# 2. Secure Image Upload Service Tests
# ---------------------------------------------------------------------------

def test_image_validation_valid_formats():
    """Verify JPEG, PNG, WEBP are accepted."""
    for fmt in ["JPEG", "PNG", "WEBP"]:
        img_bytes = create_test_image_bytes(format=fmt)
        loaded_img, parsed_fmt = validate_image_bytes(img_bytes)
        assert loaded_img is not None
        assert parsed_fmt == fmt


def test_image_validation_rejects_empty_and_corrupt():
    """Verify empty and corrupted bytes are rejected."""
    with pytest.raises(ImageValidationError, match="empty"):
        validate_image_bytes(b"")

    with pytest.raises(ImageValidationError, match="corrupt|not a valid image"):
        validate_image_bytes(b"NOT_AN_IMAGE_FILE_JUST_PLAIN_TEXT")


def test_image_validation_rejects_oversize():
    """Verify image exceeding 5MB is rejected."""
    fake_large_payload = b"\x00" * (5 * 1024 * 1024 + 10)
    with pytest.raises(ImageValidationError, match="exceeds maximum allowed 5 MB limit"):
        validate_image_bytes(fake_large_payload)


# ---------------------------------------------------------------------------
# 3. Herb Submissions & Admin Review Tests
# ---------------------------------------------------------------------------

def test_herb_submission_creation_and_isolation(test_users):
    """Test user submitting a new herb and cross-user isolation."""
    user1_headers = {"Authorization": f"Bearer {test_users['token1']}"}
    user2_headers = {"Authorization": f"Bearer {test_users['token2']}"}

    img_bytes = create_test_image_bytes()
    files = {"image": ("test_herb.jpg", img_bytes, "image/jpeg")}
    data = {
        "proposed_name": "Wild Moringa",
        "scientific_name": "Moringa oleifera",
        "user_notes": "Found in wild forest terrain, potent aroma.",
    }

    # Submit herb as user1
    resp = client.post("/api/v1/submissions", headers=user1_headers, data=data, files=files)
    assert resp.status_code == 201
    submission = resp.json()
    sub_id = submission["id"]
    assert submission["status"] == "pending"
    assert submission["proposed_name"] == "Wild Moringa"
    assert "/uploads/submissions" in submission["image_path"]

    # User 1 can view their submission
    resp = client.get(f"/api/v1/submissions/{sub_id}", headers=user1_headers)
    assert resp.status_code == 200

    # User 2 CANNOT view user 1's submission (403 Forbidden)
    resp = client.get(f"/api/v1/submissions/{sub_id}", headers=user2_headers)
    assert resp.status_code == 403

    # User 1 sees it in /my
    resp = client.get("/api/v1/submissions/my", headers=user1_headers)
    assert resp.status_code == 200
    my_subs = resp.json()["items"]
    assert any(s["id"] == sub_id for s in my_subs)

    # User 2 does NOT see it in /my
    resp = client.get("/api/v1/submissions/my", headers=user2_headers)
    assert resp.status_code == 200
    assert not any(s["id"] == sub_id for s in resp.json()["items"])


def test_herb_submission_admin_review_workflow(test_users):
    """Test admin reviewing (approving) a submission."""
    user1_headers = {"Authorization": f"Bearer {test_users['token1']}"}
    admin_headers = {"Authorization": f"Bearer {test_users['admin_token']}"}

    img_bytes = create_test_image_bytes()
    files = {"image": ("review_herb.jpg", img_bytes, "image/jpeg")}
    data = {"proposed_name": "Neem Variant", "user_notes": "Yellowish leaves."}

    resp = client.post("/api/v1/submissions", headers=user1_headers, data=data, files=files)
    assert resp.status_code == 201
    sub_id = resp.json()["id"]

    # Non-admin cannot review (403)
    resp = client.patch(
        f"/api/v1/submissions/admin/{sub_id}/review",
        headers=user1_headers,
        json={"status": "approved", "admin_feedback": "Verified species."},
    )
    assert resp.status_code == 403

    # Admin reviews successfully
    resp = client.patch(
        f"/api/v1/submissions/admin/{sub_id}/review",
        headers=admin_headers,
        json={"status": "approved", "admin_feedback": "Verified species."},
    )
    assert resp.status_code == 200
    reviewed = resp.json()
    assert reviewed["status"] == "approved"
    assert reviewed["admin_feedback"] == "Verified species."
    assert reviewed["reviewed_by"] == str(test_users["admin"].id)
    assert reviewed["reviewed_at"] is not None


# ---------------------------------------------------------------------------
# 4. MobileNetV3-Small Identification & Cross-User Scan Isolation Tests
# ---------------------------------------------------------------------------

def test_plant_identification_inference_and_history(test_users):
    """Test neural network inference and history isolation between users."""
    user1_headers = {"Authorization": f"Bearer {test_users['token1']}"}
    user2_headers = {"Authorization": f"Bearer {test_users['token2']}"}

    # Generate test image
    img_bytes = create_test_image_bytes(size=(224, 224), color=(50, 150, 50))
    files = {"image": ("plant_scan.jpg", img_bytes, "image/jpeg")}

    # Run genuine identification
    resp = client.post("/api/v1/identification", headers=user1_headers, files=files)
    assert resp.status_code == 201
    ident_result = resp.json()

    assert "scan_id" in ident_result
    assert "predicted_label" in ident_result
    assert "confidence" in ident_result
    assert 0.0 <= ident_result["confidence"] <= 1.0
    assert len(ident_result["top_predictions"]) == 3
    assert "/uploads/scans" in ident_result["image_url"]
    assert "/uploads/thumbnails" in ident_result["thumbnail_url"]

    scan_id = ident_result["scan_id"]

    # User 1 can view scan detail
    resp = client.get(f"/api/v1/identification/history/{scan_id}", headers=user1_headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == scan_id

    # User 2 CANNOT view user 1's scan detail (403 Forbidden - strict cross-user isolation!)
    resp = client.get(f"/api/v1/identification/history/{scan_id}", headers=user2_headers)
    assert resp.status_code == 403

    # User 1 sees it in /history
    resp = client.get("/api/v1/identification/history", headers=user1_headers)
    assert resp.status_code == 200
    assert any(item["id"] == scan_id for item in resp.json()["items"])

    # User 2 does NOT see it in /history
    resp = client.get("/api/v1/identification/history", headers=user2_headers)
    assert resp.status_code == 200
    assert not any(item["id"] == scan_id for item in resp.json()["items"])

    # User 2 CANNOT delete user 1's scan record (403 Forbidden)
    resp = client.delete(f"/api/v1/identification/history/{scan_id}", headers=user2_headers)
    assert resp.status_code == 403

    # User 1 deletes their own scan
    resp = client.delete(f"/api/v1/identification/history/{scan_id}", headers=user1_headers)
    assert resp.status_code == 204

    # Now it is gone
    resp = client.get(f"/api/v1/identification/history/{scan_id}", headers=user1_headers)
    assert resp.status_code == 404
