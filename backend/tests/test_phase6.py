"""FloraCure v2.1 – Phase 6 Comprehensive Automated Test Suite
Covers:
- Module 1: Personal Herb Garden Management (CRUD, photo upload, cross-user isolation)
- Module 2: Plant Care Tracking & Activity Logs (Watering, fertilizing, pruning, repotting)
- Module 3: Care Schedules & In-App Reminders (Upcoming, overdue, auto-advance, completion)
- Module 4: Educational Disease & Symptom Guidance (60-species grounding, evidence distinction, disclaimers)
- Module 5: Admin Panel & Governance (Role authorization, stats, user status, catalog curation, reviews)
- Module 6: Profile & Settings (Name updates, secure password change, preferences persistence)
- Module 7: Security (Authentication checks, cross-user isolation, input validation)
"""

from datetime import datetime, timezone, timedelta
from io import BytesIO
from PIL import Image
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.core.security import get_password_hash, create_access_token
from backend.app.database.session import SessionLocal
from backend.app.models.garden import GardenPlant, PlantCareLog, PlantCareSchedule
from backend.app.models.herb import Herb
from backend.app.models.submission import HerbSubmission
from backend.app.models.user import User, UserPreference

client = TestClient(app)


def _generate_test_image_bytes(format="JPEG", size=(100, 100)) -> bytes:
    img = Image.new("RGB", size, color=(76, 175, 80))
    buf = BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()


@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture(scope="module")
def phase6_users(db_session):
    """Setup isolated test users for Phase 6: normal user 1, normal user 2, and admin user."""
    u1 = db_session.query(User).filter(User.email == "phase6.user1@floracure.org").first()
    if not u1:
        u1 = User(
            email="phase6.user1@floracure.org",
            hashed_password=get_password_hash("ValidPass123!"),
            full_name="Phase6 User One",
            role="user",
            is_active=True,
            is_verified=True,
        )
        db_session.add(u1)

    u2 = db_session.query(User).filter(User.email == "phase6.user2@floracure.org").first()
    if not u2:
        u2 = User(
            email="phase6.user2@floracure.org",
            hashed_password=get_password_hash("ValidPass123!"),
            full_name="Phase6 User Two",
            role="user",
            is_active=True,
            is_verified=True,
        )
        db_session.add(u2)

    admin = db_session.query(User).filter(User.email == "phase6.admin@floracure.org").first()
    if not admin:
        admin = User(
            email="phase6.admin@floracure.org",
            hashed_password=get_password_hash("AdminPass123!"),
            full_name="Phase6 Administrator",
            role="admin",
            is_active=True,
            is_verified=True,
        )
        db_session.add(admin)

    db_session.commit()
    db_session.refresh(u1)
    db_session.refresh(u2)
    db_session.refresh(admin)

    # Ensure a catalog herb exists for tests (e.g. Tulsi or class 0)
    herb = db_session.query(Herb).first()
    assert herb is not None, "At least one herb must be seeded in the database."

    return {
        "user1": u1,
        "user2": u2,
        "admin": admin,
        "token1": create_access_token(str(u1.id), role=u1.role),
        "token2": create_access_token(str(u2.id), role=u2.role),
        "admin_token": create_access_token(str(admin.id), role=admin.role),
        "herb_id": herb.id,
        "herb_name": herb.common_name,
    }


# ===========================================================================
# 1. Personal Herb Garden Management Tests
# ===========================================================================

def test_garden_plant_creation_and_listing(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    # 1. Create plant
    payload = {
        "herb_id": herb_id,
        "nickname": "Balcony Sacred Tulsi",
        "quantity": 2,
        "location": "Balcony",
        "notes": "Prefers morning sunlight",
    }
    resp = client.post("/api/v1/garden/plants", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 201
    data = resp.json()
    plant_id = data["id"]
    assert data["nickname"] == "Balcony Sacred Tulsi"
    assert data["quantity"] == 2
    assert data["location"] == "Balcony"
    assert data["herb"]["id"] == herb_id
    assert data["herb"]["common_name"] == phase6_users["herb_name"]

    # 2. List plants
    list_resp = client.get("/api/v1/garden/plants", headers={"Authorization": f"Bearer {token}"})
    assert list_resp.status_code == 200
    list_data = list_resp.json()
    assert list_data["total"] >= 1
    found = any(p["id"] == plant_id for p in list_data["items"])
    assert found is True

    # 3. Search and location filtering
    search_resp = client.get("/api/v1/garden/plants?q=Sacred", headers={"Authorization": f"Bearer {token}"})
    assert search_resp.status_code == 200
    assert any(p["id"] == plant_id for p in search_resp.json()["items"])

    loc_resp = client.get("/api/v1/garden/plants?location=Balcony", headers={"Authorization": f"Bearer {token}"})
    assert loc_resp.status_code == 200
    assert any(p["id"] == plant_id for p in loc_resp.json()["items"])


def test_garden_plant_update_and_delete(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    # Create temporary plant
    c_resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "To Be Edited", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = c_resp.json()["id"]

    # Update plant
    patch_resp = client.patch(
        f"/api/v1/garden/plants/{plant_id}",
        json={"nickname": "Renamed Herb", "quantity": 5, "location": "Greenhouse"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["nickname"] == "Renamed Herb"
    assert patch_resp.json()["quantity"] == 5
    assert patch_resp.json()["location"] == "Greenhouse"

    # Delete plant
    del_resp = client.delete(f"/api/v1/garden/plants/{plant_id}", headers={"Authorization": f"Bearer {token}"})
    assert del_resp.status_code == 204

    # Verify 404
    get_resp = client.get(f"/api/v1/garden/plants/{plant_id}", headers={"Authorization": f"Bearer {token}"})
    assert get_resp.status_code == 404


def test_garden_cross_user_isolation(phase6_users):
    token1 = phase6_users["token1"]
    token2 = phase6_users["token2"]
    herb_id = phase6_users["herb_id"]

    # User 1 creates a private plant
    resp1 = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "User 1 Private Neem"},
        headers={"Authorization": f"Bearer {token1}"},
    )
    plant1_id = resp1.json()["id"]

    # User 2 attempts to GET user 1's plant -> 404 (data isolation)
    get_resp = client.get(f"/api/v1/garden/plants/{plant1_id}", headers={"Authorization": f"Bearer {token2}"})
    assert get_resp.status_code == 404

    # User 2 attempts to PATCH user 1's plant -> 404
    patch_resp = client.patch(
        f"/api/v1/garden/plants/{plant1_id}",
        json={"nickname": "Hacked Nickname"},
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert patch_resp.status_code == 404

    # User 2 attempts to DELETE user 1's plant -> 404
    del_resp = client.delete(f"/api/v1/garden/plants/{plant1_id}", headers={"Authorization": f"Bearer {token2}"})
    assert del_resp.status_code == 404


def test_garden_photo_upload_and_validation(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "Plant with Photo"},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = resp.json()["id"]

    # 1. Valid JPEG photo upload
    img_bytes = _generate_test_image_bytes(format="JPEG")
    up_resp = client.post(
        f"/api/v1/garden/plants/{plant_id}/photo",
        files={"image": ("garden_plant.jpg", img_bytes, "image/jpeg")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert up_resp.status_code == 200
    data = up_resp.json()
    assert "/uploads/garden/" in data["image_url"]
    assert "/uploads/thumbnails/" in data["thumbnail_url"]

    # 2. Reject corrupt/invalid image
    bad_resp = client.post(
        f"/api/v1/garden/plants/{plant_id}/photo",
        files={"image": ("corrupt.jpg", b"NOT_AN_IMAGE_DATA", "image/jpeg")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_resp.status_code == 400


# ===========================================================================
# 2. Plant Care Tracking & Activity Logs Tests
# ===========================================================================

def test_plant_care_log_recording_and_listing(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "Care Log Test Plant"},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = resp.json()["id"]

    # Record watering log
    log1_resp = client.post(
        f"/api/v1/garden/plants/{plant_id}/logs",
        json={"activity_type": "watering", "notes": "300ml distilled water"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert log1_resp.status_code == 201
    log1 = log1_resp.json()
    assert log1["activity_type"] == "watering"
    assert log1["notes"] == "300ml distilled water"

    # Record fertilizing log
    log2_resp = client.post(
        f"/api/v1/garden/plants/{plant_id}/logs",
        json={"activity_type": "fertilizing", "notes": "Organic seaweed extract"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert log2_resp.status_code == 201

    # List logs for plant
    list_resp = client.get(f"/api/v1/garden/plants/{plant_id}/logs", headers={"Authorization": f"Bearer {token}"})
    assert list_resp.status_code == 200
    logs = list_resp.json()["items"]
    assert len(logs) == 2
    assert logs[0]["activity_type"] == "fertilizing"  # Ordered desc by date

    # Delete log entry
    del_resp = client.delete(f"/api/v1/garden/logs/{log1['id']}", headers={"Authorization": f"Bearer {token}"})
    assert del_resp.status_code == 204


# ===========================================================================
# 3. Care Schedules & Reminders Tests
# ===========================================================================

def test_care_schedule_crud(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    plant_resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "Schedule Plant"},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = plant_resp.json()["id"]

    # 1. Create schedule
    due_date = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()
    sched_resp = client.post(
        f"/api/v1/garden/plants/{plant_id}/schedules",
        json={
            "activity_type": "watering",
            "frequency_days": 5,
            "next_due_date": due_date,
            "notes": "Keep soil moist",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sched_resp.status_code == 201
    sched = sched_resp.json()
    sched_id = sched["id"]
    assert sched["activity_type"] == "watering"
    assert sched["frequency_days"] == 5

    # 2. Update schedule
    patch_resp = client.patch(
        f"/api/v1/garden/schedules/{sched_id}",
        json={"frequency_days": 7, "notes": "Weekly watering cycle"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["frequency_days"] == 7

    # 3. List plant schedules
    list_resp = client.get(f"/api/v1/garden/plants/{plant_id}/schedules", headers={"Authorization": f"Bearer {token}"})
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # 4. Delete schedule
    del_resp = client.delete(f"/api/v1/garden/schedules/{sched_id}", headers={"Authorization": f"Bearer {token}"})
    assert del_resp.status_code == 204


def test_care_schedule_complete_workflow(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    plant_resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "Complete Flow Plant"},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = plant_resp.json()["id"]

    # Setup schedule due in 3 days
    first_due = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    sched_resp = client.post(
        f"/api/v1/garden/plants/{plant_id}/schedules",
        json={
            "activity_type": "pruning",
            "frequency_days": 14,
            "next_due_date": first_due,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    sched_id = sched_resp.json()["id"]

    # Mark completed with auto-appended care log
    complete_resp = client.post(
        f"/api/v1/garden/schedules/{sched_id}/complete",
        json={"notes": "Pruned dry lower leaves", "log_activity": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert complete_resp.status_code == 200
    updated_sched = complete_resp.json()
    assert updated_sched["last_completed_at"] is not None

    # Next due date should be advanced ~14 days from now
    next_due_raw = updated_sched["next_due_date"]
    next_due = datetime.fromisoformat(next_due_raw.replace("Z", "+00:00"))
    if next_due.tzinfo is None:
        next_due = next_due.replace(tzinfo=timezone.utc)
    assert next_due > datetime.now(timezone.utc) + timedelta(days=12)

    # Verify care log was automatically created
    logs_resp = client.get(f"/api/v1/garden/plants/{plant_id}/logs", headers={"Authorization": f"Bearer {token}"})
    assert logs_resp.status_code == 200
    logs = logs_resp.json()["items"]
    assert any(l["activity_type"] == "pruning" and "Pruned dry lower leaves" in l["notes"] for l in logs)


def test_garden_reminders_and_stats(phase6_users):
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    # Create plant with an overdue schedule
    plant_resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "Reminder Test Plant"},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = plant_resp.json()["id"]

    # Overdue schedule (due 2 days ago)
    overdue_date = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    client.post(
        f"/api/v1/garden/plants/{plant_id}/schedules",
        json={"activity_type": "watering", "frequency_days": 3, "next_due_date": overdue_date},
        headers={"Authorization": f"Bearer {token}"},
    )

    # 1. Reminders endpoint
    reminders_resp = client.get("/api/v1/garden/reminders", headers={"Authorization": f"Bearer {token}"})
    assert reminders_resp.status_code == 200
    reminders = reminders_resp.json()
    assert len(reminders) >= 1
    overdue_found = any(r["is_overdue"] is True and r["plant_id"] == plant_id for r in reminders)
    assert overdue_found is True

    # 2. Stats endpoint
    stats_resp = client.get("/api/v1/garden/stats", headers={"Authorization": f"Bearer {token}"})
    assert stats_resp.status_code == 200
    stats = stats_resp.json()
    assert stats["total_plants"] >= 1
    assert stats["overdue_tasks_count"] >= 1


# ===========================================================================
# 4. Plant Pathology & Plant Health Guidance Tests
# ===========================================================================

def test_guidance_topics_endpoint():
    resp = client.get("/api/v1/guidance/topics")
    assert resp.status_code == 200
    topics = resp.json()
    assert len(topics) >= 5

    first = topics[0]
    assert "title" in first
    assert "category" in first
    assert "plant_symptoms" in first
    assert "possible_causes" in first
    assert "disease_management_guidance" in first
    assert "prevention_and_recovery" in first
    assert "relevant_herbs" in first
    assert len(first["relevant_herbs"]) >= 1

    # Verify plant health context
    herb = first["relevant_herbs"][0]
    assert "susceptibility_context" in herb
    assert "diagnostic_disclaimer" in first
    assert "HORTICULTURAL GUIDANCE" in first["diagnostic_disclaimer"]


def test_guidance_search_endpoint():
    resp = client.get("/api/v1/guidance/search?q=yellow+leaves")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_matches"] >= 1
    assert "EDUCATIONAL HORTICULTURAL GUIDANCE" in data["disclaimer"]
    assert any("chlorosis" in t["id"].lower() or "root-rot" in t["id"].lower() or "leaf-spot" in t["id"].lower() for t in data["results"])


def test_assistant_answers_plant_disease_troubleshooting():
    """Verify AI Botanical Assistant provides plant health, pathology, and disease troubleshooting guidance."""
    from backend.app.agent.providers.fallback import DeterministicFallbackProvider
    provider = DeterministicFallbackProvider()
    resp = provider.generate([{"role": "user", "content": "How do I fix yellow leaves and root rot on my herbs?"}])
    assert "FloraCure Plant Health & Disease Guidance" in resp.content
    assert "Root Rot" in resp.content
    assert "Chlorosis" in resp.content


# ===========================================================================
# 5. Admin Panel Tests
# ===========================================================================

def test_admin_stats_authorized_vs_ordinary(phase6_users):
    user_token = phase6_users["token1"]
    admin_token = phase6_users["admin_token"]

    # Ordinary user receives 403 Forbidden
    u_resp = client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {user_token}"})
    assert u_resp.status_code == 403

    # Admin receives full stats
    a_resp = client.get("/api/v1/admin/stats", headers={"Authorization": f"Bearer {admin_token}"})
    assert a_resp.status_code == 200
    stats = a_resp.json()
    assert stats["total_users"] >= 3
    assert stats["total_herbs"] == 60
    assert stats["model_supported_herbs"] == 40
    assert stats["regional_reference_herbs"] == 20


def test_admin_user_status_management(phase6_users):
    admin_token = phase6_users["admin_token"]
    user2 = phase6_users["user2"]
    admin = phase6_users["admin"]

    # 1. Admin toggles user active status to False
    t_resp = client.patch(
        f"/api/v1/admin/users/{user2.id}/status",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert t_resp.status_code == 200
    assert t_resp.json()["is_active"] is False

    # Reactivate user2
    client.patch(
        f"/api/v1/admin/users/{user2.id}/status",
        json={"is_active": True},
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    # 2. Admin cannot deactivate themselves (400 Bad Request)
    self_resp = client.patch(
        f"/api/v1/admin/users/{admin.id}/status",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert self_resp.status_code == 400


def test_admin_herb_metadata_safe_update(phase6_users):
    admin_token = phase6_users["admin_token"]
    herb_id = phase6_users["herb_id"]

    resp = client.patch(
        f"/api/v1/admin/herbs/{herb_id}",
        json={"description": "Admin curated botanical description.", "safety_precautions": "Avoid during acute renal failure."},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert "updated successfully" in resp.json()["message"]


# ===========================================================================
# 6. User Profile & Settings Tests
# ===========================================================================

def test_user_profile_update(phase6_users):
    token = phase6_users["token1"]

    resp = client.patch(
        "/api/v1/auth/profile",
        json={"full_name": "Updated Botanist Name"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated Botanist Name"

    # Reset
    client.patch(
        "/api/v1/auth/profile",
        json={"full_name": "Phase6 User One"},
        headers={"Authorization": f"Bearer {token}"},
    )


def test_user_change_password_workflow(phase6_users, db_session):
    # Create isolated user for password test
    email = "phase6.pwtest@floracure.org"
    user = db_session.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            hashed_password=get_password_hash("OldPassword123!"),
            full_name="Password Test User",
            role="user",
            is_active=True,
            is_verified=True,
        )
        db_session.add(user)
    else:
        user.hashed_password = get_password_hash("OldPassword123!")
    db_session.commit()
    db_session.refresh(user)

    tok = create_access_token(str(user.id), role=user.role)

    # 1. Wrong current password -> 400
    wrong_resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "WrongPassword999!", "new_password": "NewValidPass123!"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert wrong_resp.status_code == 400
    assert "Current password verification failed" in wrong_resp.json()["detail"]

    # 2. Too weak new password (fails complexity checks: no uppercase or digit) -> 400
    weak_resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "OldPassword123!", "new_password": "alllowercasepassword"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert weak_resp.status_code == 400

    # 3. Successful change
    ok_resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "OldPassword123!", "new_password": "NewValidPass123!"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert ok_resp.status_code == 200
    assert "successfully changed" in ok_resp.json()["message"]


def test_user_preferences_persistence(phase6_users):
    token = phase6_users["token1"]

    # Get preferences
    get_resp = client.get("/api/v1/auth/preferences", headers={"Authorization": f"Bearer {token}"})
    assert get_resp.status_code == 200
    assert "theme" in get_resp.json()

    # Update preferences (dark theme + compact mode)
    put_resp = client.put(
        "/api/v1/auth/preferences",
        json={"theme": "dark", "compact_mode": True, "high_contrast": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert put_resp.status_code == 200
    data = put_resp.json()
    assert data["theme"] == "dark"
    assert data["compact_mode"] is True
    assert data["high_contrast"] is True


# ===========================================================================
# 7. Security & Edge-Case Validation Tests
# ===========================================================================

def test_unauthenticated_requests_rejected():
    # Garden endpoints without auth -> 401
    assert client.get("/api/v1/garden/plants").status_code == 401
    assert client.get("/api/v1/garden/reminders").status_code == 401
    assert client.get("/api/v1/garden/stats").status_code == 401

    # Admin endpoints without auth -> 401
    assert client.get("/api/v1/admin/stats").status_code == 401
    assert client.get("/api/v1/admin/users").status_code == 401

    # Profile endpoints without auth -> 401
    assert client.patch("/api/v1/auth/profile", json={"full_name": "Test"}).status_code == 401
    assert client.get("/api/v1/auth/preferences").status_code == 401


def test_invalid_inputs_rejected(phase6_users):
    token = phase6_users["token1"]

    # Non-existent herb ID -> 404
    bad_herb = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": 99999, "nickname": "Ghost Plant"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_herb.status_code == 404

    # Negative quantity -> 422
    bad_qty = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": phase6_users["herb_id"], "quantity": -5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_qty.status_code == 422


# ===========================================================================
# 8. Phase 6 Final Security Audit Verification Tests
# ===========================================================================

def test_self_promotion_prevention(phase6_users, db_session):
    """Verify that users cannot promote themselves to admin via profile updates."""
    user = phase6_users["user1"]
    token = phase6_users["token1"]
    assert user.role == "user"

    resp = client.patch(
        "/api/v1/auth/profile",
        json={"full_name": "Innocent Name", "role": "admin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "user"

    # Re-query DB to verify role remained "user"
    db_session.expire_all()
    recheck_user = db_session.query(User).filter(User.id == user.id).first()
    assert recheck_user.role == "user"


def test_password_change_revokes_refresh_tokens(phase6_users, db_session):
    """Verify that password changes actively revoke existing refresh tokens."""
    # 1. Login to get a valid refresh token
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "phase6.user2@floracure.org", "password": "ValidPass123!"},
    )
    assert login_resp.status_code == 200
    refresh_token = login_resp.json()["refresh_token"]
    user2_token = login_resp.json()["access_token"]

    # 2. Change password
    chg_resp = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "ValidPass123!", "new_password": "UpdatedPass999!"},
        headers={"Authorization": f"Bearer {user2_token}"},
    )
    assert chg_resp.status_code == 200

    # 3. Attempt to use old refresh token -> must be rejected (401)
    ref_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_resp.status_code == 401

    # Reset password back
    client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "UpdatedPass999!", "new_password": "ValidPass123!"},
        headers={"Authorization": f"Bearer {create_access_token(str(phase6_users['user2'].id))}"},
    )


def test_deleting_garden_plant_preserves_catalog_herb(phase6_users, db_session):
    """Verify deleting a garden plant never deletes or affects the canonical Herb catalog record."""
    token = phase6_users["token1"]
    herb_id = phase6_users["herb_id"]

    # Initial herb exists
    initial_herb = db_session.query(Herb).filter(Herb.id == herb_id).first()
    assert initial_herb is not None

    # Create plant linked to herb
    create_resp = client.post(
        "/api/v1/garden/plants",
        json={"herb_id": herb_id, "nickname": "Disposable Garden Entry"},
        headers={"Authorization": f"Bearer {token}"},
    )
    plant_id = create_resp.json()["id"]

    # Delete the garden plant
    del_resp = client.delete(f"/api/v1/garden/plants/{plant_id}", headers={"Authorization": f"Bearer {token}"})
    assert del_resp.status_code == 204

    # Re-query DB: Herb MUST still exist
    db_session.expire_all()
    preserved_herb = db_session.query(Herb).filter(Herb.id == herb_id).first()
    assert preserved_herb is not None
    assert preserved_herb.id == herb_id
    assert preserved_herb.common_name == phase6_users["herb_name"]


def test_ai_assistant_disease_guidance_safety_inviolability(phase6_users):
    """Verify AI Assistant rejects medical diagnosis requests and adheres to safety boundaries."""
    from backend.app.agent.safety import check_safety_guardrails
    query = "Diagnose my symptoms and prescribe an herbal remedy for bronchitis"
    is_safe, refusal = check_safety_guardrails(query)
    assert is_safe is False
    assert "cannot diagnose medical conditions" in refusal or "cannot provide personalized medical" in refusal

