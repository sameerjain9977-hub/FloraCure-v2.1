"""FloraCure – Plant Identification & Scan History Endpoints
Integrates MobileNetV3-Small neural network inference, letterbox image preprocessing,
and user-isolated scan history management.
"""

import logging
import math
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_active_user
from backend.app.core.config import settings
from backend.app.database.session import get_db
from backend.app.models.herb import Herb
from backend.app.models.identification import IdentificationHistory
from backend.app.models.user import User
from backend.app.ml.disease_inference import DiseaseInferenceError, get_disease_classifier
from backend.app.ml.inference import PlantInferenceError, get_plant_classifier
from backend.app.schemas.identification import (
    DiseasePredictionItem,
    DiseasePredictionSummary,
    HerbPredictionSummary,
    IdentificationHistoryItemResponse,
    IdentificationHistoryListResponse,
    IdentificationResponse,
    PredictionItem,
)

logger = logging.getLogger("floracure.identification")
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

    herb_threshold = float(settings.HERB_CONFIDENCE_THRESHOLD)
    disease_threshold = float(settings.DISEASE_CONFIDENCE_THRESHOLD)

    # 1. Independent Herb Identification inference
    enriched_predictions: List[PredictionItem] = []
    top_herb: Optional[Herb] = None
    herb_error_msg: Optional[str] = None
    try:
        classifier = get_plant_classifier()
        raw_predictions = classifier.predict_image(loaded_img, top_k=3)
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
    except (PlantInferenceError, Exception) as exc:
        logger.warning("Herb identification unavailable for scan: %s", exc)
        herb_error_msg = str(exc)

    # 2. Independent Plant Disease Classification inference
    disease_predictions: List[DiseasePredictionItem] = []
    disease_error_msg: Optional[str] = None
    try:
        disease_classifier = get_disease_classifier()
        raw_disease_preds = disease_classifier.predict_image(loaded_img, top_k=3)
        disease_predictions = [DiseasePredictionItem(**item) for item in raw_disease_preds]
    except (DiseaseInferenceError, Exception) as exc:
        logger.warning("Plant disease classifier unavailable for scan: %s", exc)
        disease_error_msg = str(exc)

    if not enriched_predictions and not disease_predictions:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Both AI models failed. Herb model: {herb_error_msg or 'unavailable'}. "
                f"Disease model: {disease_error_msg or 'unavailable'}."
            ),
        )

    if enriched_predictions:
        top_pred = enriched_predictions[0]
        herb_confident = top_pred.confidence >= herb_threshold
        herb_summary = HerbPredictionSummary(
            available=True,
            status="confident" if herb_confident else "uncertain",
            confidence_threshold=herb_threshold,
            predicted_label=top_pred.herb_name,
            scientific_name=top_pred.scientific_name,
            confidence=top_pred.confidence,
            matched_herb_id=top_herb.id if top_herb else None,
            top_predictions=enriched_predictions,
            message=(
                None
                if herb_confident
                else (
                    f"Low species confidence ({round(top_pred.confidence * 100)}%, "
                    f"threshold {round(herb_threshold * 100)}%). "
                    "Try uploading a clearer close-up photo of the leaves."
                )
            ),
        )
    else:
        top_pred = None
        herb_summary = HerbPredictionSummary(
            available=False,
            status="unavailable",
            confidence_threshold=herb_threshold,
            top_predictions=[],
            message=herb_error_msg or "Herb identification model is currently unavailable.",
        )

    if disease_predictions:
        top_disease = disease_predictions[0]
        disease_confident = top_disease.confidence >= disease_threshold
        disease_summary = DiseasePredictionSummary(
            available=True,
            status="confident" if disease_confident else "uncertain",
            confidence_threshold=disease_threshold,
            disease_key=top_disease.disease_key,
            display_name=top_disease.display_name,
            confidence=top_disease.confidence,
            is_healthy=top_disease.is_healthy,
            severity_level=top_disease.severity_level,
            guidance_topic_id=top_disease.guidance_topic_id,
            summary=top_disease.summary,
            top_predictions=disease_predictions,
            message=(
                None
                if disease_confident
                else (
                    f"Inconclusive leaf pathology result ({round(top_disease.confidence * 100)}%, "
                    f"threshold {round(disease_threshold * 100)}%). "
                    "Upload a well-lit close-up of affected foliage if symptoms are present."
                )
            ),
        )
    else:
        disease_summary = DiseasePredictionSummary(
            available=False,
            status="unavailable",
            confidence_threshold=disease_threshold,
            top_predictions=[],
            message=disease_error_msg or "Plant disease classification model is currently unavailable.",
        )

    # Save to user's identification history (preserving schema compatibility)
    history_record = IdentificationHistory(
        user_id=current_user.id,
        herb_id=top_herb.id if top_herb else None,
        predicted_label=top_pred.herb_name if top_pred else "Unavailable",
        scientific_name=top_pred.scientific_name if top_pred else None,
        confidence=top_pred.confidence if top_pred else 0.0,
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
        herb_prediction=herb_summary,
        disease_prediction=disease_summary,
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
