from fastapi import APIRouter, status
from backend.app.core.config import settings
from backend.app.database.session import check_database_connectivity
from backend.app.schemas.health import HealthResponse, DatabaseStatus

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Application & Database Health Status",
    description="Returns API status, version, environment, and verifies DB connectivity via SELECT 1 without modifying tables.",
)
async def get_health() -> HealthResponse:
    db_info = check_database_connectivity()
    return HealthResponse(
        status="ok" if db_info["connected"] else "degraded",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        database=DatabaseStatus(**db_info),
    )
