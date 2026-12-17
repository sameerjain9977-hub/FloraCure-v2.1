"""Secure administrator bootstrap CLI for FloraCure v2.1.

Creates a new administrator account (or explicitly promotes a named existing
account with ``--promote-existing``) without hardcoding any credentials or
exposing public admin registration endpoints.

Usage:
    ./venv/bin/python -m backend.scripts.create_admin --email admin@example.org --full-name "Site Admin"
    # Or non-interactive using an environment variable (never CLI flags):
    FLORACURE_ADMIN_PASSWORD='...' ./venv/bin/python -m backend.scripts.create_admin --email admin@example.org
"""

from __future__ import annotations

import argparse
import getpass
import os
import re
import sys

from backend.app.core.security import get_password_hash, validate_password_strength
from backend.app.database.session import SessionLocal
from backend.app.models.user import User, UserPreference

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def create_or_promote_admin(
    email: str,
    full_name: str,
    password: str | None = None,
    promote_existing: bool = False,
    session_factory=SessionLocal,
) -> tuple[str, User]:
    """Create a new admin account or explicitly promote an existing account."""
    normalized_email = email.strip().lower()
    if not EMAIL_PATTERN.match(normalized_email):
        raise ValueError("Invalid email address format.")

    cleaned_name = full_name.strip()
    if not cleaned_name:
        raise ValueError("Full name cannot be empty.")

    db = session_factory()
    try:
        existing = db.query(User).filter(User.email == normalized_email).first()
        if existing:
            if not promote_existing:
                raise ValueError(
                    f"Account '{normalized_email}' already exists (role={existing.role}). "
                    "Pass --promote-existing to grant administrator privileges intentionally."
                )
            existing.role = "admin"
            existing.is_active = True
            existing.is_verified = True
            if password:
                valid, msg = validate_password_strength(password)
                if not valid:
                    raise ValueError(msg)
                existing.hashed_password = get_password_hash(password)
            db.commit()
            db.refresh(existing)
            return "promoted", existing

        if not password:
            raise ValueError("A strong password is required to create a new administrator account.")

        valid, msg = validate_password_strength(password)
        if not valid:
            raise ValueError(msg)

        user = User(
            email=normalized_email,
            hashed_password=get_password_hash(password),
            full_name=cleaned_name,
            role="admin",
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.flush()
        db.add(UserPreference(user_id=user.id))
        db.commit()
        db.refresh(user)
        return "created", user
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or promote a FloraCure administrator account securely.")
    parser.add_argument("--email", help="Administrator email address")
    parser.add_argument("--full-name", default="FloraCure Administrator", help="Display name for the administrator")
    parser.add_argument(
        "--promote-existing",
        action="store_true",
        help="Explicitly allow promoting an existing user account to admin",
    )
    args = parser.parse_args()

    email = args.email or input("Administrator email: ").strip()
    full_name = args.full_name.strip() if args.full_name else input("Administrator full name: ").strip()

    password = os.environ.get("FLORACURE_ADMIN_PASSWORD")
    if not password and not args.promote_existing:
        pw1 = getpass.getpass("Administrator password (min 8 chars, upper/lower/digit): ")
        pw2 = getpass.getpass("Confirm administrator password: ")
        if pw1 != pw2:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1
        password = pw1

    try:
        action, user = create_or_promote_admin(
            email=email,
            full_name=full_name,
            password=password,
            promote_existing=args.promote_existing,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Administrator account {action}: email={user.email}, role={user.role}, active={user.is_active}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
