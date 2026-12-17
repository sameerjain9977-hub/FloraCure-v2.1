"""FloraCure – Admin Panel Management Endpoints
Provides system overview statistics, user account status control, submission reviews,
safe botanical catalog curation, activity monitoring, and runtime service diagnostics.
Protected strictly by get_current_admin dependency (403 Forbidden for non-admin).
"""

import json
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.app.agent.providers.router import AIProviderRouter
from backend.app.api.deps import get_current_admin
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.database.session import check_database_connectivity, get_db
from backend.app.ml.inference import DEFAULT_CHECKPOINT_PATH, _classifier_instance
from backend.app.models.chat import ChatSession
from backend.app.models.garden import GardenPlant
from backend.app.models.herb import Herb
from backend.app.models.identification import IdentificationHistory
from backend.app.models.submission import HerbSubmission
from backend.app.models.user import RefreshToken, User
from backend.app.schemas.admin import (
    AdminActivityItem,
    AdminActivityListResponse,
    AdminHerbUpdateRequest,
    AdminStatsResponse,
    AdminSystemStatusResponse,
    AdminUserListItem,
    AdminUserListResponse,
    AdminUserStatusUpdateRequest,
)
from backend.app.schemas.submission import HerbSubmissionResponse

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[4]


def _serialize_admin_user(db: Session, u: User) -> AdminUserListItem:
    scans_count = db.query(func.count(IdentificationHistory.id)).filter(IdentificationHistory.user_id == u.id).scalar() or 0
    plants_count = db.query(func.count(GardenPlant.id)).filter(GardenPlant.user_id == u.id).scalar() or 0
    submissions_count = db.query(func.count(HerbSubmission.id)).filter(HerbSubmission.user_id == u.id).scalar() or 0
    return AdminUserListItem(
        id=u.id,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        is_active=u.is_active,
        is_verified=u.is_verified,
        scans_count=scans_count,
        garden_plants_count=plants_count,
        submissions_count=submissions_count,
        created_at=u.created_at,
    )


@router.get("/stats", response_model=AdminStatsResponse, summary="Get System-Wide Admin Statistics")
def get_admin_stats(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(func.count(User.id)).scalar() or 0
    active_users = db.query(func.count(User.id)).filter(User.is_active == True).scalar() or 0
    total_scans = db.query(func.count(IdentificationHistory.id)).scalar() or 0

    total_herbs = db.query(func.count(Herb.id)).scalar() or 0
    model_supported = db.query(func.count(Herb.id)).filter(Herb.is_model_supported == True).scalar() or 0
    regional_herbs = db.query(func.count(Herb.id)).filter(Herb.is_model_supported == False).scalar() or 0

    total_garden_plants = db.query(func.count(GardenPlant.id)).scalar() or 0

    total_submissions = db.query(func.count(HerbSubmission.id)).scalar() or 0
    pending_submissions = db.query(func.count(HerbSubmission.id)).filter(HerbSubmission.status == "pending").scalar() or 0
    approved_submissions = db.query(func.count(HerbSubmission.id)).filter(HerbSubmission.status == "approved").scalar() or 0
    rejected_submissions = db.query(func.count(HerbSubmission.id)).filter(HerbSubmission.status == "rejected").scalar() or 0

    return AdminStatsResponse(
        total_users=total_users,
        active_users=active_users,
        total_scans=total_scans,
        total_herbs=total_herbs,
        model_supported_herbs=model_supported,
        regional_reference_herbs=regional_herbs,
        total_garden_plants=total_garden_plants,
        total_submissions=total_submissions,
        pending_submissions=pending_submissions,
        approved_submissions=approved_submissions,
        rejected_submissions=rejected_submissions,
    )


@router.get("/users", response_model=AdminUserListResponse, summary="List Registered Users with Activity Counts")
def list_users(
    q: Optional[str] = Query(None, description="Search by name or email"),
    role: Optional[str] = Query(None, pattern="^(user|admin)$", description="Filter by role"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)

    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        query = query.filter(or_(User.email.ilike(term), User.full_name.ilike(term)))
    if role:
        query = query.filter(User.role == role)
    if is_active is not None:
        query = query.filter(User.is_active == is_active)

    total = query.count()
    users = (
        query.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [_serialize_admin_user(db, u) for u in users]
    return AdminUserListResponse(items=items, total=total, page=page, page_size=page_size)


@router.patch("/users/{user_id}/status", response_model=AdminUserListItem, summary="Update User Active Status")
def update_user_status(
    user_id: str,
    data: AdminUserStatusUpdateRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account.",
        )

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target_user.role == "admin" and data.is_active is False:
        remaining_admins = (
            db.query(func.count(User.id))
            .filter(User.role == "admin", User.is_active == True, User.id != target_user.id)
            .scalar()
            or 0
        )
        if remaining_admins == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate the last active administrator account.",
            )

    target_user.is_active = data.is_active
    if not data.is_active:
        db.query(RefreshToken).filter(RefreshToken.user_id == target_user.id).update({"revoked": True})

    db.commit()
    db.refresh(target_user)
    logger.info(
        "Admin %s set user %s active=%s",
        admin.email,
        target_user.email,
        target_user.is_active,
    )
    return _serialize_admin_user(db, target_user)


@router.get("/submissions", response_model=List[HerbSubmissionResponse], summary="List Community Submissions for Admin Review")
def list_submissions_admin(
    status_filter: Optional[str] = Query(None, description="Filter by status: pending, approved, rejected"),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(HerbSubmission).order_by(HerbSubmission.created_at.desc())
    if status_filter:
        query = query.filter(HerbSubmission.status == status_filter.strip().lower())
    return query.all()


@router.patch("/herbs/{herb_id}", summary="Safely Update Herb Botanical Metadata")
def update_herb_metadata(
    herb_id: int,
    data: AdminHerbUpdateRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    herb = db.query(Herb).filter(Herb.id == herb_id).first()
    if not herb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Herb not found.")

    # Guardrails: Never allow changing dimpsar_class_id or is_model_supported here to preserve inference mappings
    if data.description is not None:
        herb.description = data.description
    if data.traditional_uses is not None:
        herb.traditional_uses = data.traditional_uses
    if data.preparation_methods is not None:
        herb.preparation_methods = data.preparation_methods
    if data.safety_precautions is not None:
        herb.safety_precautions = data.safety_precautions
    if data.contraindications is not None:
        herb.contraindications = data.contraindications
    if data.synonyms is not None:
        herb.synonyms = data.synonyms
    if data.attribution is not None:
        herb.attribution = data.attribution

    db.commit()
    db.refresh(herb)
    logger.info("Admin %s updated botanical metadata for herb_id=%s (%s)", admin.email, herb.id, herb.common_name)
    return {"message": f"Botanical metadata for '{herb.common_name}' updated successfully.", "id": herb.id}


@router.get("/system-status", response_model=AdminSystemStatusResponse, summary="Admin System, AI, and Dataset Diagnostics")
def get_admin_system_status(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    db_info = check_database_connectivity()
    table_counts = {
        "users": db.query(func.count(User.id)).scalar() or 0,
        "herbs": db.query(func.count(Herb.id)).scalar() or 0,
        "identification_scans": db.query(func.count(IdentificationHistory.id)).scalar() or 0,
        "garden_plants": db.query(func.count(GardenPlant.id)).scalar() or 0,
        "submissions": db.query(func.count(HerbSubmission.id)).scalar() or 0,
        "chat_sessions": db.query(func.count(ChatSession.id)).scalar() or 0,
    }

    model_supported = db.query(func.count(Herb.id)).filter(Herb.is_model_supported == True).scalar() or 0
    reference_only = db.query(func.count(Herb.id)).filter(Herb.is_model_supported == False).scalar() or 0

    identification_service = {
        "architecture": "MobileNetV3-Small",
        "checkpoint_present": DEFAULT_CHECKPOINT_PATH.is_file(),
        "model_loaded_in_memory": _classifier_instance is not None and _classifier_instance._loaded,
        "supported_classes": model_supported,
        "reference_species": reference_only,
    }

    provider_router = AIProviderRouter(db=db)
    assistant_service = {
        "configured_provider": settings.AI_PROVIDER,
        "active_provider": provider_router.get_active_provider_name(),
        "gemini_configured": provider_router.gemini.is_available(),
        "ollama_available": provider_router.ollama.is_available(),
        "ollama_model": settings.OLLAMA_MODEL,
        "fallback_available": True,
    }

    partition_report_path = _PROJECT_ROOT / "datasets/metadata/license_partition_report.json"
    dataset_inventory: dict[str, object] = {
        "available": False,
        "unique_selected_images": 0,
        "commercial_compatible_count": 0,
        "non_commercial_count": 0,
    }
    if partition_report_path.is_file():
        try:
            report_data = json.loads(partition_report_path.read_text(encoding="utf-8"))
            dataset_inventory = {
                "available": True,
                "unique_selected_images": report_data.get("unique_selected_images", 0),
                "commercial_compatible_count": report_data.get("commercial_compatible", {}).get("count", 0),
                "non_commercial_count": report_data.get("non_commercial", {}).get("count", 0),
            }
        except Exception:
            dataset_inventory["available"] = False

    safe_settings = {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "access_token_expire_minutes": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        "refresh_token_expire_days": settings.REFRESH_TOKEN_EXPIRE_DAYS,
        "cors_origins_count": len(settings.CORS_ORIGINS) if isinstance(settings.CORS_ORIGINS, list) else 1,
        "ai_max_context_messages": settings.AI_MAX_CONTEXT_MESSAGES,
        "ai_max_tool_calls_per_turn": settings.AI_MAX_TOOL_CALLS_PER_TURN,
    }

    return AdminSystemStatusResponse(
        database=db_info,
        table_counts=table_counts,
        identification_service=identification_service,
        assistant_service=assistant_service,
        dataset_inventory=dataset_inventory,
        safe_settings=safe_settings,
    )


@router.get("/activity", response_model=AdminActivityListResponse, summary="Recent Platform Activity Feed")
def get_admin_activity(
    limit: int = Query(20, ge=1, le=50),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    events: List[AdminActivityItem] = []

    recent_users = db.query(User).order_by(User.created_at.desc()).limit(limit).all()
    for u in recent_users:
        events.append(
            AdminActivityItem(
                event_type="user_registration",
                title=f"Account registered: {u.full_name}",
                detail=f"Role: {u.role}",
                status="active" if u.is_active else "deactivated",
                actor_email=u.email,
                timestamp=u.created_at,
            )
        )

    recent_scans = db.query(IdentificationHistory).order_by(IdentificationHistory.created_at.desc()).limit(limit).all()
    for scan in recent_scans:
        owner = db.query(User).filter(User.id == scan.user_id).first()
        events.append(
            AdminActivityItem(
                event_type="plant_scan",
                title=f"Plant scan: {scan.predicted_label}",
                detail=f"Confidence {(scan.confidence * 100):.1f}%",
                status="completed",
                actor_email=owner.email if owner else None,
                timestamp=scan.created_at,
            )
        )

    recent_subs = db.query(HerbSubmission).order_by(HerbSubmission.created_at.desc()).limit(limit).all()
    for sub in recent_subs:
        owner = db.query(User).filter(User.id == sub.user_id).first()
        events.append(
            AdminActivityItem(
                event_type="specimen_submission",
                title=f"Specimen submission: {sub.proposed_name}",
                detail=sub.scientific_name or "Pending botanical verification",
                status=sub.status,
                actor_email=owner.email if owner else None,
                timestamp=sub.created_at,
            )
        )

    events.sort(key=lambda item: item.timestamp, reverse=True)
    trimmed = events[:limit]
    return AdminActivityListResponse(items=trimmed, total=len(trimmed))
