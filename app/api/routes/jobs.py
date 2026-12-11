from fastapi import APIRouter, HTTPException, Depends
from app.schemas.models import JobSearchRequest, JobResult, SearchSessionOut
from app.core.deps import get_current_user_id
from app.core.config import get_settings
from app.db.connection import get_db
from datetime import datetime, timezone
import boto3
import json
import uuid

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("/search")
async def trigger_search(body: JobSearchRequest, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    session_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    db.table("search_sessions").insert({
        "id": session_id,
        "user_id": user_id,
        "query": body.query,
        "location": body.location,
        "work_mode": body.work_mode,
        "time_filter": body.time_filter,
        "fit_threshold": body.fit_threshold,
        "status": "running",
        "jobs_fetched": 0,
        "jobs_scored": 0,
        "jobs_shown": 0,
        "triggered_at": now,
        "completed_at": None,
        "error": None,
    }).execute()

    # Invoke job_search Lambda async
    try:
        settings = get_settings()
        lam = boto3.client(
            "lambda",
            region_name=settings.aws_region_data,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        lam.invoke(
            FunctionName="jobfit-job-search",
            InvocationType="Event",  # async
            Payload=json.dumps({
                "session_id": session_id,
                "user_id": user_id,
                "query": body.query,
                "location": body.location or "South Africa",
                "work_mode": body.work_mode,
                "fit_threshold": body.fit_threshold,
                "job_source": body.job_source,
            }),
        )
    except Exception as e:
        print(f"[jobs/search] Lambda invoke error: {e}")
        # Don't fail the request — session is created, worker will be triggered manually or retried

    return {"session_id": session_id, "message": "Job scan triggered", "estimated_seconds": 30}


@router.get("/session/{session_id}", response_model=SearchSessionOut)
async def get_session(session_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("search_sessions").select("*").eq("id", session_id).eq("user_id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Session not found"})
    return SearchSessionOut(**result.data)


@router.get("", response_model=dict)
async def list_jobs(
    fit_threshold: int = 45,
    work_mode: str = None,
    session_id: str = None,
    limit: int = 50,
    offset: int = 0,
    user_id: str = Depends(get_current_user_id),
):
    db = get_db()

    # If session_id provided, only return jobs from that session
    if session_id:
        session_result = db.table("search_sessions").select("triggered_at").eq("id", session_id).eq("user_id", user_id).single().execute()
        if not session_result.data:
            return {"data": [], "total": 0, "offset": offset}
        triggered_at = session_result.data["triggered_at"]
        query = (
            db.table("jobs")
            .select("*, fit_scores(*)")
            .eq("user_id", user_id)
            .gte("fetched_at", triggered_at)
            .order("fetched_at", desc=True)
            .range(offset, offset + limit - 1)
        )
    else:
        query = (
            db.table("jobs")
            .select("*, fit_scores(*)")
            .eq("user_id", user_id)
            .order("fetched_at", desc=True)
            .range(offset, offset + limit - 1)
        )

    if work_mode:
        query = query.eq("work_mode", work_mode)
    result = query.execute()

    jobs = []
    for j in (result.data or []):
        scores = j.get("fit_scores") or []
        score = scores[0] if scores else None
        if score and score.get("fit_pct", 0) >= fit_threshold:
            j["fit_score"] = score
            j["location"] = j.get("location_raw") or j.get("city") or ""
            jobs.append(j)

    jobs.sort(key=lambda j: j["fit_score"]["fit_pct"], reverse=True)

    # Mark applied — check if any application matches title+company
    apps_result = db.table("applications").select("job_title,company").eq("user_id", user_id).execute()
    applied_set = {
        (a["job_title"].lower().strip(), a["company"].lower().strip())
        for a in (apps_result.data or [])
    }
    for j in jobs:
        key = (j.get("title", "").lower().strip(), j.get("company", "").lower().strip())
        j["applied"] = key in applied_set

    return {"data": jobs, "total": len(jobs), "offset": offset}


@router.patch("/{job_id}/star", response_model=dict)
async def toggle_star(job_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("jobs").select("starred").eq("id", job_id).eq("user_id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Job not found"})
    new_val = not result.data["starred"]
    db.table("jobs").update({"starred": new_val}).eq("id", job_id).eq("user_id", user_id).execute()
    return {"starred": new_val}


@router.get("/{job_id}", response_model=dict)
async def get_job(job_id: str, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("jobs").select("*, fit_scores(*)").eq("id", job_id).eq("user_id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Job not found"})
    job = result.data
    scores = job.get("fit_scores") or []
    job["fit_score"] = scores[0] if scores else None
    job["location"] = job.get("location_raw") or job.get("city") or ""
    return job
