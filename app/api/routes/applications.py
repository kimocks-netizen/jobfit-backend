from fastapi import APIRouter, HTTPException, Depends, status
from app.schemas.models import ApplicationCreate, ApplicationUpdate, ApplicationOut
from app.core.deps import get_current_user_id
from app.db.connection import get_db
from datetime import datetime, timezone
import uuid

router = APIRouter(prefix="/applications", tags=["applications"])


@router.get("", response_model=dict)
async def list_applications(
    status: str = None,
    limit: int = 20,
    offset: int = 0,
    user_id: str = Depends(get_current_user_id),
):
    db = get_db()
    query = db.table("applications").select("*").eq("user_id", user_id)
    if status:
        query = query.eq("status", status)
    result = query.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
    return {"data": result.data, "total": len(result.data), "offset": offset}


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ApplicationOut)
async def create_application(body: ApplicationCreate, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()
    row = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        **body.model_dump(),
        "outcome": None,
        "created_at": now,
        "updated_at": now,
    }
    result = db.table("applications").insert(row).execute()
    return ApplicationOut(**result.data[0])


@router.get("/{app_id}", response_model=ApplicationOut)
async def get_application(app_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("applications").select("*").eq("id", app_id).eq("user_id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Application not found"})
    return ApplicationOut(**result.data)


@router.patch("/{app_id}", response_model=ApplicationOut)
async def update_application(app_id: str, body: ApplicationUpdate, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    updates = body.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = db.table("applications").update(updates).eq("id", app_id).eq("user_id", user_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Application not found"})
    return ApplicationOut(**result.data[0])


@router.delete("/{app_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_application(app_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    db.table("applications").delete().eq("id", app_id).eq("user_id", user_id).execute()
