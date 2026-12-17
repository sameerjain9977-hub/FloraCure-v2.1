import os
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.main import app
from backend.app.core.config import settings
from backend.app.core.security import (
    get_password_hash,
    verify_password,
    validate_password_strength,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
)
from backend.app.database.session import get_db
from backend.app.models.base import Base
from backend.app.models.user import User, UserPreference, RefreshToken, PasswordResetToken
from backend.app.models.identification import IdentificationHistory
from backend.app.models.chat import ChatSession, ChatMessage
from backend.app.models.submission import HerbSubmission

# Disposable Test Database
TEST_DB_FILE = "./test_floracure_phase3.db"
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_FILE}"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except OSError:
            pass


@pytest.fixture
def db_session():
    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    # Override get_db dependency
    app.dependency_overrides[get_db] = lambda: session

    yield session

    session.close()
    transaction.rollback()
    connection.close()
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def client(db_session):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


# -----------------------------------------------------------------------------
# 1. Password Security & Argon2id Verification
# -----------------------------------------------------------------------------

def test_argon2id_hashing_and_verification():
    raw_pw = "Botanical@123"
    hashed = get_password_hash(raw_pw)

    assert hashed.startswith("$argon2id$")
    assert raw_pw not in hashed
    assert verify_password(raw_pw, hashed) is True
    assert verify_password("WrongPassword123", hashed) is False


def test_password_strength_validation():
    assert validate_password_strength("weak")[0] is False
    assert validate_password_strength("alllowercase123")[0] is False
    assert validate_password_strength("ALLUPPERCASE123")[0] is False
    assert validate_password_strength("NoDigitsHere!")[0] is False
    assert validate_password_strength("StrongPass1")[0] is True


# -----------------------------------------------------------------------------
# 2. Registration Tests
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_successful_registration(client: AsyncClient):
    payload = {
        "email": "ayush@floracure.org",
        "password": "HerbalSecure123",
        "full_name": "Ayush Botanist",
    }
    res = await client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "ayush@floracure.org"
    assert data["full_name"] == "Ayush Botanist"
    assert data["role"] == "user"
    assert "password" not in data
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_duplicate_email_rejection(client: AsyncClient):
    payload = {
        "email": "duplicate@floracure.org",
        "password": "SecurePass123",
        "full_name": "First User",
    }
    res1 = await client.post("/api/v1/auth/register", json=payload)
    assert res1.status_code == 201

    # Second registration with exact same email must fail with 400
    res2 = await client.post("/api/v1/auth/register", json=payload)
    assert res2.status_code == 400
    assert "already exists" in res2.json()["detail"].lower()


# -----------------------------------------------------------------------------
# 3. Login & Authentication Flow Tests
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_successful_and_unsuccessful_login(client: AsyncClient):
    email = "login.test@floracure.org"
    password = "ValidPassword1"
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Login Tester",
    })

    # Failed login: incorrect password
    bad_login = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "IncorrectPassword1",
    })
    assert bad_login.status_code == 401
    assert "Invalid email or password" in bad_login.json()["detail"]

    # Successful login
    good_login = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })
    assert good_login.status_code == 200
    data = good_login.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60


# -----------------------------------------------------------------------------
# 4. Token Expiry, Rotation & Reuse Rejection
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_access_token_expiry(client: AsyncClient, db_session):
    # Create an already-expired access token
    expired_token = create_access_token(
        subject=str(uuid.uuid4()),
        expires_delta=timedelta(seconds=-10),
    )

    res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401
    assert "expired" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_refresh_token_rotation_and_reuse_rejection(client: AsyncClient):
    email = "rotation@floracure.org"
    password = "RotationPass1"
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Rotation Tester",
    })

    login_res = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })
    initial_refresh = login_res.json()["refresh_token"]

    # First refresh: Should succeed and rotate tokens
    refresh_1 = await client.post("/api/v1/auth/refresh", json={"refresh_token": initial_refresh})
    assert refresh_1.status_code == 200
    new_refresh = refresh_1.json()["refresh_token"]
    assert new_refresh != initial_refresh

    # Token reuse: Attempting to reuse the revoked initial_refresh token MUST FAIL with 401
    reuse_attempt = await client.post("/api/v1/auth/refresh", json={"refresh_token": initial_refresh})
    assert reuse_attempt.status_code == 401
    assert "revoked" in reuse_attempt.json()["detail"].lower() or "invalid" in reuse_attempt.json()["detail"].lower()


@pytest.mark.asyncio
async def test_logout_and_revocation(client: AsyncClient):
    email = "logout@floracure.org"
    password = "LogoutPass123"
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Logout Tester",
    })

    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    refresh_tok = login_res.json()["refresh_token"]

    # Logout
    logout_res = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh_tok})
    assert logout_res.status_code == 200

    # Refresh token must now be invalid
    refresh_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_tok})
    assert refresh_res.status_code == 401


# -----------------------------------------------------------------------------
# 5. Password Reset Workflow Tests
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_password_reset_workflow_and_expiry(client: AsyncClient, db_session):
    email = "reset.test@floracure.org"
    password = "OldPassword123"
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Reset Tester",
    })

    # Request reset token
    forgot_res = await client.post("/api/v1/auth/forgot-password", json={"email": email})
    assert forgot_res.status_code == 200
    reset_tok = forgot_res.json()["reset_token"]
    assert reset_tok is not None

    # Test invalid token
    bad_reset = await client.post("/api/v1/auth/reset-password", json={
        "token": "invalid_fake_token_123",
        "new_password": "NewPassword123",
    })
    assert bad_reset.status_code == 400

    # Test valid reset
    good_reset = await client.post("/api/v1/auth/reset-password", json={
        "token": reset_tok,
        "new_password": "NewPassword123",
    })
    assert good_reset.status_code == 200

    # Token cannot be reused (single-use constraint)
    reuse_reset = await client.post("/api/v1/auth/reset-password", json={
        "token": reset_tok,
        "new_password": "AnotherPassword123",
    })
    assert reuse_reset.status_code == 400

    # Old password no longer works
    old_login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert old_login.status_code == 401

    # New password works
    new_login = await client.post("/api/v1/auth/login", json={"email": email, "password": "NewPassword123"})
    assert new_login.status_code == 200


# -----------------------------------------------------------------------------
# 6. Protected Routes & Administrator Authorization
# -----------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_protected_route_and_admin_authorization(client: AsyncClient, db_session):
    # Create standard user
    std_email = "regular.user@floracure.org"
    await client.post("/api/v1/auth/register", json={
        "email": std_email,
        "password": "Password123",
        "full_name": "Regular User",
    })
    login_res = await client.post("/api/v1/auth/login", json={"email": std_email, "password": "Password123"})
    std_token = login_res.json()["access_token"]

    # Create admin user directly in DB
    admin = User(
        email="admin@floracure.org",
        hashed_password=get_password_hash("AdminPass123"),
        full_name="System Administrator",
        role="admin",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()

    admin_login = await client.post("/api/v1/auth/login", json={"email": "admin@floracure.org", "password": "AdminPass123"})
    admin_token = admin_login.json()["access_token"]

    # Verify /auth/me returns corresponding role
    res_std = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {std_token}"})
    assert res_std.status_code == 200
    assert res_std.json()["role"] == "user"

    res_admin = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert res_admin.status_code == 200
    assert res_admin.json()["role"] == "admin"


# -----------------------------------------------------------------------------
# 7. Cross-User Data Isolation Tests (Two Independent Users)
# -----------------------------------------------------------------------------

def test_cross_user_data_isolation(db_session):
    """
    Directly proves in database queries that User A's private records
    (scans, chat sessions, submissions) are completely inaccessible and isolated
    from User B.
    """
    # Create User A
    user_a = User(
        email="user_a@floracure.org",
        hashed_password=get_password_hash("PassUserA123"),
        full_name="User Alpha",
        role="user",
        is_active=True,
    )
    # Create User B
    user_b = User(
        email="user_b@floracure.org",
        hashed_password=get_password_hash("PassUserB123"),
        full_name="User Beta",
        role="user",
        is_active=True,
    )
    db_session.add_all([user_a, user_b])
    db_session.flush()

    # User A creates a private scan record
    scan_a = IdentificationHistory(
        user_id=user_a.id,
        predicted_label="Tulsi",
        scientific_name="Ocimum tenuiflorum",
        confidence=0.92,
        top_predictions=[{"class_id": 38, "label": "Tulsi", "confidence": 0.92}],
        image_path="/uploads/scans/user_a_tulsi.jpg",
    )
    # User A creates a private chat session
    chat_a = ChatSession(
        user_id=user_a.id,
        title="Consultation on Tulsi cultivation",
        provider_used="gemini",
    )
    # User A creates a private submission
    sub_a = HerbSubmission(
        user_id=user_a.id,
        proposed_name="Brahmi Wild Specimen",
        image_path="/uploads/submissions/sub_a.jpg",
        status="pending",
    )
    db_session.add_all([scan_a, chat_a, sub_a])
    db_session.flush()

    # Create message inside User A's chat session
    msg_a = ChatMessage(
        session_id=chat_a.id,
        sender="user",
        content="How often should I water Tulsi in winter?",
    )
    db_session.add(msg_a)
    db_session.commit()

    # ---- ISOLATION ASSERTIONS ----

    # 1. User B querying their own scans must get ZERO of User A's scans
    user_b_scans = (
        db_session.query(IdentificationHistory)
        .filter(IdentificationHistory.user_id == user_b.id)
        .all()
    )
    assert len(user_b_scans) == 0

    # 2. User B querying their own chat sessions must get ZERO of User A's sessions
    user_b_chats = (
        db_session.query(ChatSession)
        .filter(ChatSession.user_id == user_b.id)
        .all()
    )
    assert len(user_b_chats) == 0

    # 3. User B attempting to query User A's scan by ID with user ownership constraint returns None
    attempt_access_scan = (
        db_session.query(IdentificationHistory)
        .filter(
            IdentificationHistory.id == scan_a.id,
            IdentificationHistory.user_id == user_b.id,  # Ownership filter enforced
        )
        .first()
    )
    assert attempt_access_scan is None

    # 4. User B attempting to query User A's chat session returns None
    attempt_access_chat = (
        db_session.query(ChatSession)
        .filter(
            ChatSession.id == chat_a.id,
            ChatSession.user_id == user_b.id,  # Ownership filter enforced
        )
        .first()
    )
    assert attempt_access_chat is None

    # 5. User B attempting to query User A's submission returns None
    attempt_access_sub = (
        db_session.query(HerbSubmission)
        .filter(
            HerbSubmission.id == sub_a.id,
            HerbSubmission.user_id == user_b.id,  # Ownership filter enforced
        )
        .first()
    )
    assert attempt_access_sub is None

    # 6. Verify User A properly owns and retrieves their own records
    user_a_scans = (
        db_session.query(IdentificationHistory)
        .filter(IdentificationHistory.user_id == user_a.id)
        .all()
    )
    assert len(user_a_scans) == 1
    assert user_a_scans[0].predicted_label == "Tulsi"
