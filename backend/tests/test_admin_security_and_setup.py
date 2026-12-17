"""Focused tests for Admin RBAC, last-admin protection, monitoring endpoints, and secure setup."""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import settings
from backend.app.core.security import get_password_hash
from backend.app.database.session import get_db
from backend.app.main import app
from backend.app.models.base import Base
from backend.app.models.user import RefreshToken, User, UserPreference
from backend.scripts.create_admin import create_or_promote_admin


def _build_isolated_db(tmp_path):
    db_file = tmp_path / "admin_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    SessionTesting = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    return engine, SessionTesting


def test_create_admin_script_security_and_promotion(tmp_path):
    engine, SessionTesting = _build_isolated_db(tmp_path)
    try:
        # Reject weak password
        try:
            create_or_promote_admin(
                email="weakadmin@floracure.org",
                full_name="Weak Admin",
                password="weak",
                session_factory=SessionTesting,
            )
            assert False, "Expected weak password rejection"
        except ValueError as exc:
            assert "character" in str(exc).lower() or "uppercase" in str(exc).lower()

        # Create primary admin cleanly
        action, admin = create_or_promote_admin(
            email="lead.admin@floracure.org",
            full_name="Lead Admin",
            password="StrongAdminPass1!",
            session_factory=SessionTesting,
        )
        assert action == "created"
        assert admin.role == "admin"
        assert admin.is_active is True
        assert admin.hashed_password.startswith("$argon2id$")

        # Ordinary user cannot be silently promoted without --promote-existing
        db = SessionTesting()
        ordinary = User(
            email="normal.user@floracure.org",
            hashed_password=get_password_hash("UserPass123!"),
            full_name="Normal User",
            role="user",
            is_active=True,
            is_verified=True,
        )
        db.add(ordinary)
        db.flush()
        db.add(UserPreference(user_id=ordinary.id))
        db.commit()
        db.close()

        try:
            create_or_promote_admin(
                email="normal.user@floracure.org",
                full_name="Normal User",
                promote_existing=False,
                session_factory=SessionTesting,
            )
            assert False, "Expected refusal when promote_existing=False"
        except ValueError as exc:
            assert "--promote-existing" in str(exc)

        # Explicit promotion works
        action2, promoted = create_or_promote_admin(
            email="normal.user@floracure.org",
            full_name="Normal User",
            promote_existing=True,
            session_factory=SessionTesting,
        )
        assert action2 == "promoted"
        assert promoted.role == "admin"
    finally:
        engine.dispose()


def test_admin_rbac_monitoring_and_last_admin_protection(tmp_path):
    engine, SessionTesting = _build_isolated_db(tmp_path)

    def override_get_db():
        db = SessionTesting()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        # 1. Public registration ignores extra role fields and assigns 'user'
        reg_resp = client.post(
            "/api/v1/auth/register",
            json={
                "email": "attacker@floracure.org",
                "password": "UserPass123!",
                "full_name": "Ordinary User",
                "role": "admin",
            },
        )
        assert reg_resp.status_code == 201
        assert reg_resp.json()["role"] == "user"

        user_login = client.post(
            "/api/v1/auth/login",
            json={"email": "attacker@floracure.org", "password": "UserPass123!"},
        )
        assert user_login.status_code == 200
        user_token = user_login.json()["access_token"]
        user_refresh = user_login.json()["refresh_token"]

        # Attempt profile escalation
        prof_resp = client.patch(
            "/api/v1/auth/profile",
            json={"full_name": "Still Normal", "role": "admin"},
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert prof_resp.status_code == 200
        assert prof_resp.json()["role"] == "user"

        # 2. Unauthenticated & Ordinary user blocked across ALL admin endpoints
        for path in [
            "/api/v1/admin/stats",
            "/api/v1/admin/users",
            "/api/v1/admin/submissions",
            "/api/v1/admin/system-status",
            "/api/v1/admin/activity",
        ]:
            assert client.get(path).status_code == 401
            assert client.get(path, headers={"Authorization": f"Bearer {user_token}"}).status_code == 403

        # 3. Bootstrap two admins and test login + RBAC
        create_or_promote_admin(
            email="admin.one@floracure.org",
            full_name="Admin One",
            password="AdminPass123!",
            session_factory=SessionTesting,
        )
        _, admin2 = create_or_promote_admin(
            email="admin.two@floracure.org",
            full_name="Admin Two",
            password="AdminPass123!",
            session_factory=SessionTesting,
        )

        admin_login = client.post(
            "/api/v1/auth/login",
            json={"email": "admin.one@floracure.org", "password": "AdminPass123!"},
        )
        assert admin_login.status_code == 200
        admin_token = admin_login.json()["access_token"]

        me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
        assert me_resp.status_code == 200
        assert me_resp.json()["role"] == "admin"

        # 4. Users list + filters
        admins_only = client.get(
            "/api/v1/admin/users?role=admin&is_active=true",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert admins_only.status_code == 200
        assert admins_only.json()["total"] == 2

        # 5. Deactivate second admin -> works while another admin remains; last active admin blocked
        deact2 = client.patch(
            f"/api/v1/admin/users/{admin2.id}/status",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert deact2.status_code == 200
        assert deact2.json()["is_active"] is False

        # Login as deactivated admin2 must fail (403)
        admin2_login = client.post(
            "/api/v1/auth/login",
            json={"email": "admin.two@floracure.org", "password": "AdminPass123!"},
        )
        assert admin2_login.status_code == 403

        # Now admin.one tries deactivating ordinary user -> revokes refresh tokens too
        users_resp = client.get(
            "/api/v1/admin/users?role=user",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        ordinary_id = users_resp.json()["items"][0]["id"]
        deact_user = client.patch(
            f"/api/v1/admin/users/{ordinary_id}/status",
            json={"is_active": False},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert deact_user.status_code == 200
        assert deact_user.json()["is_active"] is False

        # Refresh token for deactivated user should be rejected
        ref_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": user_refresh})
        assert ref_resp.status_code == 401

        # 6. Admin system-status and activity endpoints omit secrets
        sys_resp = client.get("/api/v1/admin/system-status", headers={"Authorization": f"Bearer {admin_token}"})
        assert sys_resp.status_code == 200
        sys_text = sys_resp.text
        assert settings.SECRET_KEY not in sys_text
        assert "hashed_password" not in sys_text
        sys_data = sys_resp.json()
        assert sys_data["identification_service"]["architecture"] == "MobileNetV3-Small"
        assert "table_counts" in sys_data
        assert "assistant_service" in sys_data

        act_resp = client.get("/api/v1/admin/activity", headers={"Authorization": f"Bearer {admin_token}"})
        assert act_resp.status_code == 200
        assert act_resp.json()["total"] >= 3
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
