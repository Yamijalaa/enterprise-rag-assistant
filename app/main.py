from app.api.routes.health import router as health_router
from app.core.config import settings
from fastapi import FastAPI

app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(health_router)