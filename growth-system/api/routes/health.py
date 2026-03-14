from fastapi import APIRouter
from datetime import datetime
from config.settings import settings

router = APIRouter()


@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "mode": settings.OPERATION_MODE,
        "environment": settings.ENVIRONMENT,
        "meta_configured": settings.meta_configured,
        "replit_configured": settings.replit_configured,
    }


@router.get("/")
def root():
    return {"message": "Growth Marketing System – Milano Real Estate 🏠", "docs": "/docs"}
