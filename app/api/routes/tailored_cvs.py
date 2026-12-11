from fastapi import APIRouter, HTTPException, Depends, status
from app.schemas.models import TailorRequest, TailoredCVOut
from app.core.deps import get_current_user_id
from app.db.connection import get_db
from app.services.bedrock_service import tailor_cv
from datetime import datetime, timezone
import uuid

router = APIRouter(tags=["tailor"])


@router.post("/tailor", response_model=TailoredCVOut)
async def tailor(body: TailorRequest, user_id: str = Depends(get_current_user_id)):
    db = get_db()

    # Get user's active CV content
    cv_result = db.table("cv_documents").select("cv_content, file_name").eq("user_id", user_id).eq("status", "active").limit(1).execute()
    if not cv_result.data or not cv_result.data[0].get("cv_content"):
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "No CV content found. Please upload and edit your CV first."})

    cv_content = cv_result.data[0]["cv_content"]

    # Call Bedrock
    result = tailor_cv(cv_content, body.job_description, notes=body.notes or "")

    now = datetime.now(timezone.utc).isoformat()
    row = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "job_title": body.job_title,
        "company": body.company,
        "job_id": body.job_id,
        "cv_content": result["cv_content"],
        "gaps_identified": result["gaps_identified"],
        "keywords_added": result["keywords_added"],
        "model_used": "anthropic.claude-3-5-haiku-20241022-v1:0",
        "created_at": now,
    }
    db.table("tailored_cvs").insert(row).execute()
    return TailoredCVOut(**row)


@router.get("/tailored-cvs", response_model=dict)
async def list_tailored(limit: int = 20, offset: int = 0, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("tailored_cvs").select("*").eq("user_id", user_id).order("created_at", desc=True).range(offset, offset + limit - 1).execute()
    return {"data": result.data, "total": len(result.data), "offset": offset}


@router.patch("/tailored-cvs/{cv_id}", response_model=TailoredCVOut)
async def update_tailored(cv_id: str, body: dict, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    allowed = {k: v for k, v in body.items() if k in ("cv_content", "job_title", "company")}
    if not allowed:
        raise HTTPException(status_code=400, detail={"code": "bad_request", "message": "Nothing to update"})
    result = db.table("tailored_cvs").update(allowed).eq("id", cv_id).eq("user_id", user_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Tailored CV not found"})
    return TailoredCVOut(**result.data[0])


@router.get("/tailored-cvs/{cv_id}", response_model=TailoredCVOut)
async def get_tailored(cv_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("tailored_cvs").select("*").eq("id", cv_id).eq("user_id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Tailored CV not found"})
    return TailoredCVOut(**result.data)


@router.delete("/tailored-cvs/{cv_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tailored(cv_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    db.table("tailored_cvs").delete().eq("id", cv_id).eq("user_id", user_id).execute()
