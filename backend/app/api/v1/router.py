from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    admin,
    auth,
    chat,
    garden,
    guidance,
    health,
    herbs,
    identification,
    submissions,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(herbs.router, prefix="/herbs", tags=["Herbs"])
api_router.include_router(submissions.router, prefix="/submissions", tags=["Herb Submissions"])
api_router.include_router(identification.router, prefix="/identification", tags=["Plant Identification"])
api_router.include_router(chat.router, prefix="/chat", tags=["Botanical Chat"])
api_router.include_router(garden.router, prefix="/garden", tags=["Personal Herb Garden"])
api_router.include_router(guidance.router, prefix="/guidance", tags=["Disease & Symptom Guidance"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin Panel"])
