"""FloraCure – Plant Identification & Scan History Endpoints
Integrates MobileNetV3-Small neural network inference, letterbox image preprocessing,
and user-isolated scan history management.
"""

import math
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_active_user
from backend.app.database.session import get_db
from backend.app.models.herb import Herb
from backend.app.models.identification import IdentificationHistory
from backend.app.models.user import User
from backend.app.ml.inference import PlantInferenceError, get_plant_classifier
from backend.app.schemas.identification import (
    IdentificationHistoryItemResponse,
    IdentificationHistoryListResponse,
    IdentificationResponse,
    PredictionItem,
)
from backend.app.services.image_service import (
    ImageValidationError,
    save_image_and_thumbnail,
    validate_image_bytes,
)

router = APIRouter()


@router.post(
    "",
    response_model=IdentificationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload plant photo and run genuine MobileNetV3-Small identification",
)
async def identify_plant(
    image: UploadFile = File(..., description="Plant image file (JPEG, PNG, WEBP)"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    try:
        content = await image.read()
        loaded_img, fmt = validate_image_bytes(content)
        image_url, thumb_url, _ = save_image_and_thumbnail(
            loaded_img, fmt, category="scans"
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

    # Run genuine neural network inference
    try:
        classifier = get_plant_classifier()
        raw_predictions = classifier.predict_image(loaded_img, top_k=3)
    except PlantInferenceError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )

    # Enrich predictions with database herb metadata
    enriched_predictions: List[PredictionItem] = []
    top_herb: Optional[Herb] = None

    for idx, pred in enumerate(raw_predictions):
        class_id = pred["class_id"]
        herb_record = db.query(Herb).filter(Herb.dimpsar_class_id == class_id).first()

        if idx == 0:
            top_herb = herb_record

        enriched_predictions.append(
            PredictionItem(
                class_id=class_id,
                herb_name=pred["herb_name"],
                confidence=pred["confidence"],
                herb_id=herb_record.id if herb_record else None,
                scientific_name=herb_record.scientific_name if herb_record else None,
                family=herb_record.family if herb_record else None,
                description=herb_record.description if herb_record else None,
                is_model_supported=True,
            )
        )

    top_pred = enriched_predictions[0]

    # Save to user's identification history
    history_record = IdentificationHistory(
        user_id=current_user.id,
        herb_id=top_herb.id if top_herb else None,
        predicted_label=top_pred.herb_name,
        scientific_name=top_pred.scientific_name,
        confidence=top_pred.confidence,
        top_predictions=[p.model_dump() for p in enriched_predictions],
        image_path=image_url,
        thumbnail_path=thumb_url,
    )
    db.add(history_record)
    db.commit()
    db.refresh(history_record)

    return IdentificationResponse(
        scan_id=history_record.id,
        image_url=history_record.image_path,
        thumbnail_url=history_record.thumbnail_path,
        predicted_label=history_record.predicted_label,
        scientific_name=history_record.scientific_name,
        confidence=history_record.confidence,
        matched_herb_id=history_record.herb_id,
        top_predictions=enriched_predictions,
        created_at=history_record.created_at,
    )


@router.get(
    "/history",
    response_model=IdentificationHistoryListResponse,
    summary="Get current user's identification scan history",
)
def get_user_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(IdentificationHistory)
        .filter(IdentificationHistory.user_id == current_user.id)
        .order_by(IdentificationHistory.created_at.desc())
    )

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size
    items = query.offset(offset).limit(page_size).all()

    formatted_items = [
        IdentificationHistoryItemResponse(
            id=item.id,
            predicted_label=item.predicted_label,
            scientific_name=item.scientific_name,
            confidence=item.confidence,
            image_path=item.image_path,
            thumbnail_path=item.thumbnail_path,
            matched_herb_id=item.herb_id,
            top_predictions=item.top_predictions,
            created_at=item.created_at,
        )
        for item in items
    ]

    return IdentificationHistoryListResponse(
        items=formatted_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/history/{scan_id}",
    response_model=IdentificationHistoryItemResponse,
    summary="Get single scan history detail",
)
def get_scan_detail(
    scan_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    scan = (
        db.query(IdentificationHistory)
        .filter(IdentificationHistory.id == scan_id)
        .first()
    )
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan record not found",
        )

    # Ownership check
    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this scan record",
        )

    return IdentificationHistoryItemResponse(
        id=scan.id,
        predicted_label=scan.predicted_label,
        scientific_name=scan.scientific_name,
        confidence=scan.confidence,
        image_path=scan.image_path,
        thumbnail_path=scan.thumbnail_path,
        matched_herb_id=scan.herb_id,
        top_predictions=scan.top_predictions,
        created_at=scan.created_at,
    )


@router.delete(
    "/history/{scan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a scan record from history",
)
def delete_scan_record(
    scan_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    scan = (
        db.query(IdentificationHistory)
        .filter(IdentificationHistory.id == scan_id)
        .first()
    )
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan record not found",
        )

    # Ownership check
    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this scan record",
        )

    db.delete(scan)
    db.commit()
    return None
