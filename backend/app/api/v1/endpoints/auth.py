from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import jwt

from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.core.security import (
    get_password_hash,
    verify_password,
    validate_password_strength,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    generate_secure_token,
)
from backend.app.database.session import get_db
from backend.app.api.deps import get_current_active_user
from backend.app.models.user import User, UserPreference, PasswordResetToken, RefreshToken
from backend.app.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    ResetPasswordRequest,
    UserResponse,
    MessageResponse,
    ProfileUpdateRequest,
    ChangePasswordRequest,
    UserPreferenceRequest,
    UserPreferenceResponse,
)

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register New User",
)
def register(request: UserRegisterRequest, db: Session = Depends(get_db)):
    # 1. Check duplicate email
    existing = db.query(User).filter(User.email == request.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address already exists.",
        )

    # 2. Validate password complexity
    valid, err_msg = validate_password_strength(request.password)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg,
        )

    # 3. Hash with Argon2id & create User
    hashed_pw = get_password_hash(request.password)
    user = User(
        email=request.email.lower(),
        hashed_password=hashed_pw,
        full_name=request.full_name.strip(),
        role="user",
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    # 4. Create default preferences
    pref = UserPreference(user_id=user.id)
    db.add(pref)
    db.commit()
    db.refresh(user)

    logger.info(f"Registered new user: {user.email} (id: {user.id})")
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="User Login (Returns JWT Access & Refresh Tokens)",
)
def login(request: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email.lower()).first()
    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Please contact support.",
        )

    # Create tokens
    access_token = create_access_token(subject=user.id, role=user.role)
    raw_refresh, refresh_hash, refresh_expires = create_refresh_token(subject=user.id)

    # Store refresh token hash in DB
    db_token = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        expires_at=refresh_expires,
        revoked=False,
    )
    db.add(db_token)
    db.commit()

    logger.info(f"User logged in: {user.email}")
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Renew Access Token via Refresh Token (With Rotation)",
)
def refresh(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    raw_token = request.refresh_token
    try:
        payload = decode_token(raw_token)
        user_id = payload.get("sub")
        token_type = payload.get("type")
        if not user_id or token_type != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token format.",
            )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired. Please log in again.",
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    token_hash = hash_token(raw_token)
    db_token = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash)
        .first()
    )

    # Token reuse detection
    if not db_token or db_token.revoked:
        if db_token and db_token.revoked:
            # Refresh token reuse detected! Revoke all tokens for this user for security
            logger.warning(f"Security Alert: Revoked refresh token reuse detected for user {user_id}")
            db.query(RefreshToken).filter(RefreshToken.user_id == user_id).update({"revoked": True})
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked refresh token.",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or not found.",
        )

    # Rotate token: revoke old one
    db_token.revoked = True

    # Generate new tokens
    new_access = create_access_token(subject=user.id, role=user.role)
    new_refresh_raw, new_refresh_hash, new_refresh_expires = create_refresh_token(subject=user.id)

    new_db_token = RefreshToken(
        user_id=user.id,
        token_hash=new_refresh_hash,
        expires_at=new_refresh_expires,
        revoked=False,
    )
    db.add(new_db_token)
    db.commit()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh_raw,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke Refresh Token & Logout",
)
def logout(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(request.refresh_token)
    db_token = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if db_token:
        db_token.revoked = True
        db.commit()
    return MessageResponse(message="Successfully logged out.")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Current Authenticated User Profile",
)
def get_me(current_user: User = Depends(get_current_active_user)):
    return current_user


@router.patch(
    "/profile",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Update Current User Profile",
)
def update_profile(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    current_user.full_name = request.full_name.strip()
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change Account Password with Current Password Verification",
)
def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # 1. Verify current password
    if not verify_password(request.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password verification failed.",
        )

    # 2. Validate new password strength
    valid, err_msg = validate_password_strength(request.new_password)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg,
        )

    # 3. Update password hash
    current_user.hashed_password = get_password_hash(request.new_password)

    # 4. Revoke all refresh tokens for security
    db.query(RefreshToken).filter(RefreshToken.user_id == current_user.id).update({"revoked": True})
    db.commit()

    return MessageResponse(message="Password successfully changed. Please use your new credentials on future logins.")


@router.get(
    "/preferences",
    response_model=UserPreferenceResponse,
    status_code=status.HTTP_200_OK,
    summary="Get Current User Preferences",
)
def get_preferences(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if not pref:
        pref = UserPreference(
            user_id=current_user.id,
            theme="system",
            default_llm_provider="auto",
            email_notifications=True,
            compact_mode=False,
            reduced_motion=False,
            high_contrast=False,
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


@router.put(
    "/preferences",
    response_model=UserPreferenceResponse,
    status_code=status.HTTP_200_OK,
    summary="Update Current User Preferences",
)
def update_preferences(
    request: UserPreferenceRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)

    if request.theme is not None:
        pref.theme = request.theme
    if request.default_llm_provider is not None:
        pref.default_llm_provider = request.default_llm_provider
    if request.email_notifications is not None:
        pref.email_notifications = request.email_notifications
    if request.compact_mode is not None:
        pref.compact_mode = request.compact_mode
    if request.reduced_motion is not None:
        pref.reduced_motion = request.reduced_motion
    if request.high_contrast is not None:
        pref.high_contrast = request.high_contrast

    pref.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(pref)
    return pref


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    status_code=status.HTTP_200_OK,
    summary="Request Single-Use Password Reset Token",
)
def forgot_password(request: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == request.email.lower()).first()
    dev_token: str | None = None

    if user and user.is_active:
        raw_reset_token = generate_secure_token(32)
        token_hash = hash_token(raw_reset_token)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES)

        db_token = PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
            used=False,
        )
        db.add(db_token)
        db.commit()

        if settings.ENVIRONMENT == "development":
            dev_token = raw_reset_token
            logger.info(f"[DEV ONLY] Password reset token generated for {user.email}: {raw_reset_token}")

    # Constant message prevents user enumeration
    msg = "If your email is registered in our botanical database, a secure password reset link has been dispatched."
    return ForgotPasswordResponse(
        message=msg,
        reset_token=dev_token,
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset Password with Valid Single-Use Token",
)
def reset_password(request: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(request.token)
    now = datetime.now(timezone.utc)

    db_token = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash)
        .first()
    )

    if not db_token or db_token.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
        )

    # Normalize token expiry datetime to timezone-aware UTC
    token_expiry = db_token.expires_at
    if token_expiry.tzinfo is None:
        token_expiry = token_expiry.replace(tzinfo=timezone.utc)

    if token_expiry < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired. Please request a new one.",
        )

    # Validate new password
    valid, err_msg = validate_password_strength(request.new_password)
    if not valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg,
        )

    user = db.query(User).filter(User.id == db_token.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account associated with this token was not found.",
        )

    # Update password and mark token used
    user.hashed_password = get_password_hash(request.new_password)
    db_token.used = True

    # Revoke all active refresh tokens on password change
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"revoked": True})
    db.commit()

    logger.info(f"Password reset successfully for user: {user.email}")
    return MessageResponse(message="Password has been successfully updated. Please log in with your new password.")
