"""Health-check and system-status routes."""
from fastapi import APIRouter

from app.core.config import get_settings
from app.services.concurrency import get_limiter

router = APIRouter(tags=["health"])


@router.get("/")
@router.get("/health")
def health_check():
    settings = get_settings()
    limiter = get_limiter()
    return {
        "status": "online",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "concurrent_runs": {"in_flight": limiter.in_flight, "limit": limiter.limit},
    }
