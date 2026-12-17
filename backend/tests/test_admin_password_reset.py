from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.core.security import get_password_hash, verify_password
from backend.app.models.base import Base
from backend.app.models.user import PasswordResetToken, RefreshToken, User
from backend.scripts.reset_admin_password import reset_admin_password, verify_reset_target


@pytest.fixture
def isolated_sessions(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'reset_admin_test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        yield factory
    finally:
        engine.dispose()


def _add_user(factory, *, email, role="admin", active=True):
    db = factory()
    try:
        user = User(
            email=email,
            hashed_password=get_password_hash("OldPassword123"),
            full_name="Account to preserve",
            role=role,
            is_active=active,
            is_verified=True,
        )
        db.add(user)
        db.flush()
        db.add(RefreshToken(
            user_id=user.id,
            token_hash=f"refresh-{user.id}",
            expires_at=datetime.now(timezone.utc) + timedelta(days=1),
            revoked=False,
        ))
        db.add(PasswordResetToken(
            user_id=user.id,
            token_hash=f"reset-{user.id}",
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
            used=False,
        ))
        db.commit()
        return user.id
    finally:
        db.close()


def test_successful_reset_preserves_account_and_revokes_tokens(isolated_sessions):
    admin_id = _add_user(isolated_sessions, email="admin@example.test")

    revoked, invalidated = reset_admin_password(
        "ADMIN@example.test", "NewStrongPassword123", session_factory=isolated_sessions
    )

    assert (revoked, invalidated) == (1, 1)
    db = isolated_sessions()
    try:
        admin = db.query(User).filter(User.id == admin_id).one()
        assert admin.email == "admin@example.test"
        assert admin.role == "admin"
        assert admin.is_active is True
        assert admin.is_verified is True
        assert admin.full_name == "Account to preserve"
        assert verify_password("NewStrongPassword123", admin.hashed_password)
        assert not verify_password("OldPassword123", admin.hashed_password)
        assert all(token.revoked for token in db.query(RefreshToken).filter_by(user_id=admin_id))
        assert all(token.used for token in db.query(PasswordResetToken).filter_by(user_id=admin_id))
    finally:
        db.close()


@pytest.mark.parametrize(
    ("email", "role", "active", "expected_message"),
    [
        ("missing@example.test", "admin", True, "No account exists"),
        ("user@example.test", "user", True, "not an administrator"),
        ("inactive@example.test", "admin", False, "account is inactive"),
    ],
)
def test_invalid_reset_targets_make_no_changes(
    isolated_sessions, email, role, active, expected_message
):
    if email != "missing@example.test":
        user_id = _add_user(isolated_sessions, email=email, role=role, active=active)
    else:
        user_id = None

    with pytest.raises(ValueError, match=expected_message):
        reset_admin_password(email, "NewStrongPassword123", session_factory=isolated_sessions)

    if user_id:
        db = isolated_sessions()
        try:
            user = db.query(User).filter_by(id=user_id).one()
            assert verify_password("OldPassword123", user.hashed_password)
            assert not any(
                token.revoked
                for token in db.query(RefreshToken).filter_by(user_id=user_id)
            )
            assert not any(
                token.used
                for token in db.query(PasswordResetToken).filter_by(user_id=user_id)
            )
        finally:
            db.close()


def test_weak_password_is_rejected_without_database_changes(isolated_sessions):
    admin_id = _add_user(isolated_sessions, email="admin@example.test")
    with pytest.raises(ValueError, match="at least 8 characters"):
        reset_admin_password("admin@example.test", "weak", session_factory=isolated_sessions)

    db = isolated_sessions()
    try:
        admin = db.query(User).filter_by(id=admin_id).one()
        assert verify_password("OldPassword123", admin.hashed_password)
        assert not db.query(RefreshToken).filter_by(user_id=admin_id).one().revoked
    finally:
        db.close()
