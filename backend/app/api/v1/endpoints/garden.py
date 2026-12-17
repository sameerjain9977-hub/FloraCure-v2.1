"""FloraCure – Personal Herb Garden Management Endpoints
Handles user garden plants, care tracking logs, care schedules, and in-app reminders.
Enforces authenticated ownership on all queries and mutations.
"""

from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_, and_
from sqlalchemy.orm import Session, joinedload

from backend.app.api.deps import get_current_active_user
from backend.app.database.session import get_db
from backend.app.models.garden import GardenPlant, PlantCareLog, PlantCareSchedule
from backend.app.models.herb import Herb
from backend.app.models.user import User
from backend.app.schemas.garden import (
    GardenPlantCreate,
    GardenPlantUpdate,
    GardenPlantResponse,
    GardenPlantDetailResponse,
    GardenPlantListResponse,
    PlantCareLogCreate,
    PlantCareLogResponse,
    PlantCareLogListResponse,
    PlantCareScheduleCreate,
    PlantCareScheduleUpdate,
    PlantCareScheduleResponse,
    ScheduleCompleteRequest,
    CareReminderResponse,
    GardenStatsResponse,
    HerbSummary,
)
from backend.app.services.image_service import (
    ImageValidationError,
    save_image_and_thumbnail,
    validate_image_bytes,
)

router = APIRouter()


def _build_plant_response(plant: GardenPlant, db: Session) -> GardenPlantResponse:
    """Helper to assemble summary response with herb metadata and next due task."""
    herb_summary = None
    if plant.herb:
        default_img = plant.herb.images[0].file_path if plant.herb.images else None
        herb_summary = HerbSummary(
            id=plant.herb.id,
            common_name=plant.herb.common_name,
            scientific_name=plant.herb.scientific_name,
            family=plant.herb.family,
            default_image=default_img,
            is_model_supported=plant.herb.is_model_supported,
        )

    # Calculate active schedules and next due date
    active_scheds = [s for s in plant.care_schedules if s.is_active]
    next_task = None
    next_date = None
    if active_scheds:
        sorted_scheds = sorted(active_scheds, key=lambda s: s.next_due_date)
        next_task = sorted_scheds[0].activity_type
        next_date = sorted_scheds[0].next_due_date

    return GardenPlantResponse(
        id=plant.id,
        user_id=plant.user_id,
        herb_id=plant.herb_id,
        nickname=plant.nickname,
        quantity=plant.quantity,
        location=plant.location,
        date_planted=plant.date_planted,
        notes=plant.notes,
        image_url=plant.image_url,
        thumbnail_url=plant.thumbnail_url,
        created_at=plant.created_at,
        updated_at=plant.updated_at,
        herb=herb_summary,
        active_schedules_count=len(active_scheds),
        next_due_task=next_task,
        next_due_date=next_date,
    )


# ---------------------------------------------------------------------------
# Garden Stats & Overview
# ---------------------------------------------------------------------------

@router.get("/stats", response_model=GardenStatsResponse, summary="Get Garden Overview Statistics")
def get_garden_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)

    total_plants = db.query(func.count(GardenPlant.id)).filter(GardenPlant.user_id == current_user.id).scalar() or 0
    unique_species = db.query(func.count(func.distinct(GardenPlant.herb_id))).filter(GardenPlant.user_id == current_user.id).scalar() or 0

    overdue_tasks = (
        db.query(func.count(PlantCareSchedule.id))
        .filter(
            PlantCareSchedule.user_id == current_user.id,
            PlantCareSchedule.is_active == True,
            PlantCareSchedule.next_due_date < now,
        )
        .scalar()
        or 0
    )

    upcoming_tasks = (
        db.query(func.count(PlantCareSchedule.id))
        .filter(
            PlantCareSchedule.user_id == current_user.id,
            PlantCareSchedule.is_active == True,
            PlantCareSchedule.next_due_date >= now,
        )
        .scalar()
        or 0
    )

    logs_this_month = (
        db.query(func.count(PlantCareLog.id))
        .filter(
            PlantCareLog.user_id == current_user.id,
            PlantCareLog.activity_date >= month_start,
        )
        .scalar()
        or 0
    )

    return GardenStatsResponse(
        total_plants=total_plants,
        total_species=unique_species,
        overdue_tasks_count=overdue_tasks,
        upcoming_tasks_count=upcoming_tasks,
        care_logs_this_month=logs_this_month,
    )


# ---------------------------------------------------------------------------
# Care Reminders (Aggregated Across All User Plants)
# ---------------------------------------------------------------------------

@router.get("/reminders", response_model=List[CareReminderResponse], summary="List In-App Care Reminders")
def get_reminders(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)

    schedules = (
        db.query(PlantCareSchedule)
        .options(joinedload(PlantCareSchedule.plant).joinedload(GardenPlant.herb))
        .filter(
            PlantCareSchedule.user_id == current_user.id,
            PlantCareSchedule.is_active == True,
        )
        .order_by(PlantCareSchedule.next_due_date.asc())
        .all()
    )

    reminders = []
    for s in schedules:
        plant = s.plant
        if not plant:
            continue

        # normalize tz if needed
        due_date = s.next_due_date
        if due_date.tzinfo is None:
            due_date = due_date.replace(tzinfo=timezone.utc)

        is_overdue = due_date < now
        delta = due_date - now
        days_until = delta.days

        img = plant.image_url
        if not img and plant.herb and plant.herb.images:
            img = plant.herb.images[0].file_path

        herb_name = plant.herb.common_name if plant.herb else "Unknown Plant"

        reminders.append(
            CareReminderResponse(
                schedule_id=s.id,
                plant_id=plant.id,
                plant_nickname=plant.nickname,
                herb_common_name=herb_name,
                plant_image=img,
                activity_type=s.activity_type,
                next_due_date=due_date,
                frequency_days=s.frequency_days,
                is_overdue=is_overdue,
                days_until_due=days_until,
                notes=s.notes,
            )
        )

    return reminders


# ---------------------------------------------------------------------------
# Garden Plants CRUD
# ---------------------------------------------------------------------------

@router.get("/plants", response_model=GardenPlantListResponse, summary="List User Garden Plants")
def list_garden_plants(
    q: Optional[str] = Query(None, description="Search by nickname, location, common name, or scientific name"),
    location: Optional[str] = Query(None, description="Filter by garden location"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(GardenPlant)
        .options(
            joinedload(GardenPlant.herb).joinedload(Herb.images),
            joinedload(GardenPlant.care_schedules),
        )
        .filter(GardenPlant.user_id == current_user.id)
    )

    if location:
        query = query.filter(GardenPlant.location.ilike(f"%{location.strip()}%"))

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.join(GardenPlant.herb).filter(
            or_(
                GardenPlant.nickname.ilike(term),
                GardenPlant.location.ilike(term),
                GardenPlant.notes.ilike(term),
                Herb.common_name.ilike(term),
                Herb.scientific_name.ilike(term),
            )
        )

    total = query.count()
    plants = (
        query.order_by(GardenPlant.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [_build_plant_response(p, db) for p in plants]
    return GardenPlantListResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("/plants", response_model=GardenPlantDetailResponse, status_code=status.HTTP_201_CREATED, summary="Add Plant to Garden")
def add_garden_plant(
    data: GardenPlantCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # Verify herb exists in catalog
    herb = db.query(Herb).filter(Herb.id == data.herb_id).first()
    if not herb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Herb with id {data.herb_id} does not exist in catalog.",
        )

    plant = GardenPlant(
        user_id=current_user.id,
        herb_id=data.herb_id,
        nickname=data.nickname.strip() if data.nickname else None,
        quantity=data.quantity,
        location=data.location.strip() if data.location else None,
        date_planted=data.date_planted or datetime.now(timezone.utc),
        notes=data.notes.strip() if data.notes else None,
    )
    db.add(plant)
    db.commit()
    db.refresh(plant)

    # Return full detail
    herb_summary = HerbSummary(
        id=herb.id,
        common_name=herb.common_name,
        scientific_name=herb.scientific_name,
        family=herb.family,
        default_image=herb.images[0].file_path if herb.images else None,
        is_model_supported=herb.is_model_supported,
    )

    return GardenPlantDetailResponse(
        id=plant.id,
        user_id=plant.user_id,
        herb_id=plant.herb_id,
        nickname=plant.nickname,
        quantity=plant.quantity,
        location=plant.location,
        date_planted=plant.date_planted,
        notes=plant.notes,
        image_url=plant.image_url,
        thumbnail_url=plant.thumbnail_url,
        created_at=plant.created_at,
        updated_at=plant.updated_at,
        herb=herb_summary,
        care_logs=[],
        care_schedules=[],
    )


@router.get("/plants/{plant_id}", response_model=GardenPlantDetailResponse, summary="Get Garden Plant Details")
def get_garden_plant(
    plant_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = (
        db.query(GardenPlant)
        .options(
            joinedload(GardenPlant.herb).joinedload(Herb.images),
            joinedload(GardenPlant.care_logs),
            joinedload(GardenPlant.care_schedules),
        )
        .filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id)
        .first()
    )

    if not plant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Garden plant not found or does not belong to your account.",
        )

    herb_summary = None
    if plant.herb:
        default_img = plant.herb.images[0].file_path if plant.herb.images else None
        herb_summary = HerbSummary(
            id=plant.herb.id,
            common_name=plant.herb.common_name,
            scientific_name=plant.herb.scientific_name,
            family=plant.herb.family,
            default_image=default_img,
            is_model_supported=plant.herb.is_model_supported,
        )

    return GardenPlantDetailResponse(
        id=plant.id,
        user_id=plant.user_id,
        herb_id=plant.herb_id,
        nickname=plant.nickname,
        quantity=plant.quantity,
        location=plant.location,
        date_planted=plant.date_planted,
        notes=plant.notes,
        image_url=plant.image_url,
        thumbnail_url=plant.thumbnail_url,
        created_at=plant.created_at,
        updated_at=plant.updated_at,
        herb=herb_summary,
        care_logs=[PlantCareLogResponse.model_validate(log) for log in plant.care_logs],
        care_schedules=[PlantCareScheduleResponse.model_validate(sched) for sched in plant.care_schedules],
    )


@router.patch("/plants/{plant_id}", response_model=GardenPlantResponse, summary="Update Garden Plant Details")
def update_garden_plant(
    plant_id: str,
    data: GardenPlantUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = (
        db.query(GardenPlant)
        .options(
            joinedload(GardenPlant.herb).joinedload(Herb.images),
            joinedload(GardenPlant.care_schedules),
        )
        .filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id)
        .first()
    )

    if not plant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Garden plant not found or does not belong to your account.",
        )

    if data.nickname is not None:
        plant.nickname = data.nickname.strip() if data.nickname else None
    if data.quantity is not None:
        plant.quantity = data.quantity
    if data.location is not None:
        plant.location = data.location.strip() if data.location else None
    if data.date_planted is not None:
        plant.date_planted = data.date_planted
    if data.notes is not None:
        plant.notes = data.notes.strip() if data.notes else None

    db.commit()
    db.refresh(plant)
    return _build_plant_response(plant, db)


@router.delete("/plants/{plant_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete Garden Plant")
def delete_garden_plant(
    plant_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = (
        db.query(GardenPlant)
        .filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id)
        .first()
    )

    if not plant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Garden plant not found or does not belong to your account.",
        )

    db.delete(plant)
    db.commit()
    return None


@router.post("/plants/{plant_id}/photo", response_model=GardenPlantResponse, summary="Upload Photograph for Garden Plant")
async def upload_plant_photo(
    plant_id: str,
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = (
        db.query(GardenPlant)
        .options(
            joinedload(GardenPlant.herb).joinedload(Herb.images),
            joinedload(GardenPlant.care_schedules),
        )
        .filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id)
        .first()
    )

    if not plant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Garden plant not found or does not belong to your account.",
        )

    try:
        content = await image.read()
        loaded_img, fmt = validate_image_bytes(content)
        image_url, thumb_url, _ = save_image_and_thumbnail(
            loaded_img, fmt, category="garden"
        )
    except ImageValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process image: {str(e)}",
        )

    plant.image_url = image_url
    plant.thumbnail_url = thumb_url
    db.commit()
    db.refresh(plant)
    return _build_plant_response(plant, db)


# ---------------------------------------------------------------------------
# Care Activity Logs
# ---------------------------------------------------------------------------

@router.get("/plants/{plant_id}/logs", response_model=PlantCareLogListResponse, summary="Get Care History for Plant")
def get_plant_care_logs(
    plant_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    # Verify plant ownership
    plant = db.query(GardenPlant).filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id).first()
    if not plant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garden plant not found.")

    logs = (
        db.query(PlantCareLog)
        .filter(PlantCareLog.plant_id == plant_id, PlantCareLog.user_id == current_user.id)
        .order_by(PlantCareLog.activity_date.desc())
        .all()
    )

    return PlantCareLogListResponse(
        items=[PlantCareLogResponse.model_validate(l) for l in logs],
        total=len(logs),
    )


@router.post("/plants/{plant_id}/logs", response_model=PlantCareLogResponse, status_code=status.HTTP_201_CREATED, summary="Record Care Activity")
def create_care_log(
    plant_id: str,
    data: PlantCareLogCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = db.query(GardenPlant).filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id).first()
    if not plant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garden plant not found.")

    log = PlantCareLog(
        plant_id=plant_id,
        user_id=current_user.id,
        activity_type=data.activity_type,
        activity_date=data.activity_date or datetime.now(timezone.utc),
        notes=data.notes.strip() if data.notes else None,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@router.delete("/logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete Care Log Entry")
def delete_care_log(
    log_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    log = db.query(PlantCareLog).filter(PlantCareLog.id == log_id, PlantCareLog.user_id == current_user.id).first()
    if not log:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Care log entry not found.")

    db.delete(log)
    db.commit()
    return None


# ---------------------------------------------------------------------------
# Care Schedules
# ---------------------------------------------------------------------------

@router.get("/plants/{plant_id}/schedules", response_model=List[PlantCareScheduleResponse], summary="Get Schedules for Plant")
def get_plant_schedules(
    plant_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = db.query(GardenPlant).filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id).first()
    if not plant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garden plant not found.")

    scheds = (
        db.query(PlantCareSchedule)
        .filter(PlantCareSchedule.plant_id == plant_id, PlantCareSchedule.user_id == current_user.id)
        .order_by(PlantCareSchedule.next_due_date.asc())
        .all()
    )
    return [PlantCareScheduleResponse.model_validate(s) for s in scheds]


@router.post("/plants/{plant_id}/schedules", response_model=PlantCareScheduleResponse, status_code=status.HTTP_201_CREATED, summary="Create Care Schedule")
def create_care_schedule(
    plant_id: str,
    data: PlantCareScheduleCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    plant = db.query(GardenPlant).filter(GardenPlant.id == plant_id, GardenPlant.user_id == current_user.id).first()
    if not plant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garden plant not found.")

    sched = PlantCareSchedule(
        plant_id=plant_id,
        user_id=current_user.id,
        activity_type=data.activity_type,
        frequency_days=data.frequency_days,
        next_due_date=data.next_due_date,
        notes=data.notes.strip() if data.notes else None,
        is_active=True,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    return sched


@router.patch("/schedules/{schedule_id}", response_model=PlantCareScheduleResponse, summary="Update Care Schedule")
def update_care_schedule(
    schedule_id: str,
    data: PlantCareScheduleUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    sched = (
        db.query(PlantCareSchedule)
        .filter(PlantCareSchedule.id == schedule_id, PlantCareSchedule.user_id == current_user.id)
        .first()
    )
    if not sched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Care schedule not found.")

    if data.activity_type is not None:
        sched.activity_type = data.activity_type
    if data.frequency_days is not None:
        sched.frequency_days = data.frequency_days
    if data.next_due_date is not None:
        sched.next_due_date = data.next_due_date
    if data.notes is not None:
        sched.notes = data.notes.strip() if data.notes else None
    if data.is_active is not None:
        sched.is_active = data.is_active

    db.commit()
    db.refresh(sched)
    return sched


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete Care Schedule")
def delete_care_schedule(
    schedule_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    sched = (
        db.query(PlantCareSchedule)
        .filter(PlantCareSchedule.id == schedule_id, PlantCareSchedule.user_id == current_user.id)
        .first()
    )
    if not sched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Care schedule not found.")

    db.delete(sched)
    db.commit()
    return None


@router.post("/schedules/{schedule_id}/complete", response_model=PlantCareScheduleResponse, summary="Mark Care Schedule Task Completed")
def complete_care_schedule(
    schedule_id: str,
    data: ScheduleCompleteRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    sched = (
        db.query(PlantCareSchedule)
        .filter(PlantCareSchedule.id == schedule_id, PlantCareSchedule.user_id == current_user.id)
        .first()
    )
    if not sched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Care schedule not found.")

    now = datetime.now(timezone.utc)
    sched.last_completed_at = now

    # Optionally append care log entry
    if data.log_activity:
        log_entry = PlantCareLog(
            plant_id=sched.plant_id,
            user_id=current_user.id,
            activity_type=sched.activity_type,
            activity_date=now,
            notes=data.notes or f"Completed scheduled {sched.activity_type}.",
        )
        db.add(log_entry)

    # If recurring, advance next_due_date
    if sched.frequency_days and sched.frequency_days > 0:
        sched.next_due_date = now + timedelta(days=sched.frequency_days)
    else:
        # One-off task completes and deactivates
        sched.is_active = False

    db.commit()
    db.refresh(sched)
    return sched
