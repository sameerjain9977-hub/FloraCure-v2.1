"""FloraCure – Herb Catalog Endpoints
Provides search, filtering, family lists, and detail queries for verified botanical records.
"""

import math
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from backend.app.database.session import get_db
from backend.app.models.herb import Herb
from backend.app.schemas.herb import HerbFamilyCount, HerbListResponse, HerbResponse

router = APIRouter()


@router.get(
    "",
    response_model=HerbListResponse,
    summary="List all herbs with pagination and filters",
)
def list_herbs(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(default=None, description="Search common name, scientific name, or family"),
    family: Optional[str] = Query(default=None, description="Filter by botanical family"),
    is_model_supported: Optional[bool] = Query(
        default=None,
        description="Filter by AI vision model support (True for 40 DIMPSAR classes, False for botanical references)",
    ),
    verification_status: Optional[str] = Query(
        default=None,
        description="Filter by verification status (canonical_dimpsar, proposed_addition)",
    ),
    db: Session = Depends(get_db),
):
    query = db.query(Herb).options(selectinload(Herb.images))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Herb.common_name.ilike(pattern),
                Herb.scientific_name.ilike(pattern),
                Herb.family.ilike(pattern),
                Herb.synonyms.ilike(pattern),
            )
        )

    if family:
        query = query.filter(Herb.family == family.strip())

    if is_model_supported is not None:
        query = query.filter(Herb.is_model_supported == is_model_supported)

    if verification_status:
        query = query.filter(Herb.verification_status == verification_status.strip())

    total = query.count()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size

    items = query.order_by(Herb.common_name.asc()).offset(offset).limit(page_size).all()

    return HerbListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/families",
    response_model=List[HerbFamilyCount],
    summary="List distinct botanical families with herb counts",
)
def list_families(db: Session = Depends(get_db)):
    results = (
        db.query(Herb.family, func.count(Herb.id).label("count"))
        .filter(Herb.family.isnot(None))
        .group_by(Herb.family)
        .order_by(Herb.family.asc())
        .all()
    )
    return [{"family": r[0], "count": r[1]} for r in results]


@router.get(
    "/search",
    response_model=List[HerbResponse],
    summary="Fast search herbs by query string",
)
def search_herbs(
    q: str = Query(..., min_length=1, max_length=100, description="Query string"),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    pattern = f"%{q.strip()}%"
    herbs = (
        db.query(Herb)
        .options(selectinload(Herb.images))
        .filter(
            or_(
                Herb.common_name.ilike(pattern),
                Herb.scientific_name.ilike(pattern),
                Herb.family.ilike(pattern),
                Herb.synonyms.ilike(pattern),
            )
        )
        .order_by(Herb.common_name.asc())
        .limit(limit)
        .all()
    )
    return herbs


@router.get(
    "/{herb_id}",
    response_model=HerbResponse,
    summary="Get single herb details by ID",
)
def get_herb(
    herb_id: int,
    db: Session = Depends(get_db),
):
    herb = (
        db.query(Herb)
        .options(selectinload(Herb.images))
        .filter(Herb.id == herb_id)
        .first()
    )
    if not herb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Herb with ID {herb_id} not found in catalog",
        )
    return herb
