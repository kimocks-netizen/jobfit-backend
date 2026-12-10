from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, status
from pydantic import BaseModel
from typing import Optional
from app.schemas.models import CVMeta
from app.core.deps import get_current_user_id
from app.db.connection import get_db
from app.services.s3_service import upload_cv, get_signed_url, delete_cv
from datetime import datetime, timezone
import uuid


class CVContentUpdate(BaseModel):
    cv_content: str
    kb_sync_status: Optional[str] = "pending"

router = APIRouter(prefix="/cv", tags=["cv"])

MAX_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/upload", status_code=status.HTTP_201_CREATED, response_model=CVMeta)
async def upload(file: UploadFile = File(...), user_id: str = Depends(get_current_user_id)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail={"code": "validation_error", "message": "Only PDF files accepted"})

    contents = await file.read()
    if len(contents) > MAX_SIZE:
        raise HTTPException(status_code=400, detail={"code": "validation_error", "message": "File must be under 10MB"})

    db = get_db()

    # Archive existing active CV
    db.table("cv_documents").update({"status": "archived"}).eq("user_id", user_id).eq("status", "active").execute()

    cv_id = str(uuid.uuid4())
    s3_key = f"cv/{user_id}/{cv_id}.pdf"
    upload_cv(contents, s3_key)

    now = datetime.now(timezone.utc).isoformat()
    row = {
        "id": cv_id,
        "user_id": user_id,
        "file_name": file.filename,
        "file_size_bytes": len(contents),
        "s3_key": s3_key,
        "status": "active",
        "kb_sync_status": "pending",
        "kb_synced_at": None,
        "created_at": now,
        "updated_at": now,
    }
    db.table("cv_documents").insert(row).execute()
    row["file_url"] = get_signed_url(s3_key)
    return CVMeta(**row)


@router.get("/me", response_model=CVMeta)
async def get_cv(user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("cv_documents").select("*").eq("user_id", user_id).eq("status", "active").order("created_at", desc=True).limit(1).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No CV uploaded yet"})
    row = result.data[0]
    row["file_url"] = get_signed_url(row["s3_key"])
    return CVMeta(**row)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete(user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("cv_documents").select("*").eq("user_id", user_id).eq("status", "active").execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No active CV found"})
    row = result.data[0]
    delete_cv(row["s3_key"])
    db.table("cv_documents").update({"status": "archived"}).eq("id", row["id"]).execute()


@router.patch("/me", response_model=CVMeta)
async def update_cv_content(body: CVContentUpdate, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("cv_documents").select("*").eq("user_id", user_id).eq("status", "active").order("created_at", desc=True).limit(1).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No active CV found"})
    row_id = result.data[0]["id"]
    updated = db.table("cv_documents").update({
        "cv_content": body.cv_content,
        "kb_sync_status": body.kb_sync_status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", row_id).execute()
    row = updated.data[0]
    row["file_url"] = get_signed_url(row["s3_key"])
    return CVMeta(**row)


@router.post("/sync")
async def sync_cv(user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("cv_documents").select("id").eq("user_id", user_id).eq("status", "active").execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No active CV found"})
    db.table("cv_documents").update({"kb_sync_status": "pending"}).eq("id", result.data[0]["id"]).execute()
    return {"message": "KB sync triggered", "kb_sync_status": "pending"}
