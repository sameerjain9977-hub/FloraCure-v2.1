"""FloraCure – Herb Submissions & Admin Review Endpoints
Handles community submissions of unknown/new herbs and admin review workflow.
"""

from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_active_user, get_current_admin
from backend.app.database.session import get_db
from backend.app.models.submission import HerbSubmission
from backend.app.models.user import User
from backend.app.schemas.submission import (
    HerbSubmissionListResponse,
    HerbSubmissionResponse,
    HerbSubmissionReviewRequest,
)
from backend.app.services.image_service import (
    ImageValidationError,
    save_image_and_thumbnail,
    validate_image_bytes,
)

router = APIRouter()


@router.post(
    "",
    response_model=HerbSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new herb with photo for community review",
)
async def submit_herb(
    proposed_name: str = Form(..., min_length=2, max_length=100),
    scientific_name: Optional[str] = Form(None, max_length=150),
    user_notes: Optional[str] = Form(None, max_length=2000),
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    try:
        content = await image.read()
        loaded_img, fmt = validate_image_bytes(content)
        image_url, thumb_url, _ = save_image_and_thumbnail(
            loaded_img, fmt, category="submissions"
        )
    except ImageValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process image: {str(e)}",
        )

    submission = HerbSubmission(
        user_id=current_user.id,
        proposed_name=proposed_name.strip(),
        scientific_name=scientific_name.strip() if scientific_name else None,
        image_path=image_url,
        user_notes=user_notes.strip() if user_notes else None,
        status="pending",
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    return submission


@router.get(
    "/my",
    response_model=HerbSubmissionListResponse,
    summary="List submissions created by current user",
)
def get_my_submissions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(HerbSubmission)
        .filter(HerbSubmission.user_id == current_user.id)
        .order_by(HerbSubmission.created_at.desc())
        .all()
    )
    return HerbSubmissionListResponse(items=items, total=len(items))


@router.get(
    "/admin",
    response_model=HerbSubmissionListResponse,
    summary="Admin endpoint to list all user submissions",
)
def list_all_submissions(
    status_filter: Optional[str] = Query(None, alias="status", pattern="^(pending|approved|rejected)$"),
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    query = db.query(HerbSubmission)
    if status_filter:
        query = query.filter(HerbSubmission.status == status_filter)
    items = query.order_by(HerbSubmission.created_at.desc()).all()
    return HerbSubmissionListResponse(items=items, total=len(items))


@router.get(
    "/{submission_id}",
    response_model=HerbSubmissionResponse,
    summary="Get single submission by ID",
)
def get_submission(
    submission_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    sub = db.query(HerbSubmission).filter(HerbSubmission.id == submission_id).first()
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )

    # Ownership check: user can only view their own submission unless they are admin
    if sub.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this submission",
        )

    return sub


@router.patch(
    "/admin/{submission_id}/review",
    response_model=HerbSubmissionResponse,
    summary="Admin endpoint to approve or reject a herb submission",
)
def review_submission(
    submission_id: str,
    review: HerbSubmissionReviewRequest,
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    sub = db.query(HerbSubmission).filter(HerbSubmission.id == submission_id).first()
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )

    sub.status = review.status
    sub.admin_feedback = review.admin_feedback.strip() if review.admin_feedback else None
    sub.reviewed_by = current_admin.id
    sub.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(sub)
    return sub
