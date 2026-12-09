from fastapi import APIRouter
from app.db.connection import get_db
from app.core.config import get_settings

router = APIRouter()


@router.get("/health")
async def health():
    settings = get_settings()
    try:
        get_db().table("users").select("id").limit(1).execute()
        db_status = "ok"
    except Exception:
        db_status = "error"
    return {"status": "ok", "db": db_status, "environment": settings.environment}
