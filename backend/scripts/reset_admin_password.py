"""Securely reset an existing active FloraCure administrator's password.

Usage:
    ./venv/bin/python -m backend.scripts.reset_admin_password --email admin@example.org

The password is read twice with getpass; it is never accepted as a command-line
argument or printed. This tool does not create, promote, or reactivate accounts.
"""

from __future__ import annotations

import argparse
import getpass
import sys
from typing import Callable

from sqlalchemy.orm import Session

from backend.app.core.security import get_password_hash, validate_password_strength
from backend.app.database.session import SessionLocal
from backend.app.models.user import PasswordResetToken, RefreshToken, User


def _require_active_admin(db: Session, email: str) -> User:
    normalized_email = email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if user is None:
        raise ValueError("No account exists for the supplied email address.")
    if user.role != "admin":
        raise ValueError("The account is not an administrator; no changes were made.")
    if not user.is_active:
        raise ValueError("The administrator account is inactive; no changes were made.")
    return user


def verify_reset_target(email: str, session_factory: Callable[[], Session] = SessionLocal) -> None:
    """Check eligibility before prompting; reset rechecks it inside its transaction."""
    db = session_factory()
    try:
        _require_active_admin(db, email)
    finally:
        db.close()


def reset_admin_password(
    email: str,
    new_password: str,
    session_factory: Callable[[], Session] = SessionLocal,
) -> tuple[int, int]:
    """Update only password/security fields; return revoked and invalidated counts."""
    valid, reason = validate_password_strength(new_password)
    if not valid:
        raise ValueError(reason or "Password does not meet the strength requirements.")

    db = session_factory()
    try:
        user = _require_active_admin(db, email)
        user.hashed_password = get_password_hash(new_password)

        revoked_refresh = (
            db.query(RefreshToken)
            .filter(RefreshToken.user_id == user.id, RefreshToken.revoked.is_(False))
            .update({"revoked": True}, synchronize_session=False)
        )
        invalidated_reset = (
            db.query(PasswordResetToken)
            .filter(PasswordResetToken.user_id == user.id, PasswordResetToken.used.is_(False))
            .update({"used": True}, synchronize_session=False)
        )
        db.commit()
        return revoked_refresh, invalidated_reset
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reset the password of an existing active FloraCure administrator."
    )
    parser.add_argument("--email", required=True, help="Email of the active administrator account")
    args = parser.parse_args()

    try:
        verify_reset_target(args.email)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("Error: Could not verify the administrator account or database connection.", file=sys.stderr)
        return 1

    new_password = getpass.getpass("New administrator password: ")
    confirmation = getpass.getpass("Confirm new administrator password: ")
    if new_password != confirmation:
        print("Error: Passwords do not match; no changes were made.", file=sys.stderr)
        return 1

    try:
        revoked_refresh, invalidated_reset = reset_admin_password(args.email, new_password)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("Error: Password reset failed; no success was reported.", file=sys.stderr)
        return 1

    print(
        "Administrator password reset successfully. "
        f"Revoked refresh tokens: {revoked_refresh}; "
        f"invalidated password-reset tokens: {invalidated_reset}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
