from app.core.config import settings
from fastapi import APIRouter

router = APIRouter(tags=["observability"])

@router.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
    }