"""
lambdas/job_search/handler.py
Invoked async by POST /jobs/search.
Fetches jobs from JSearch v2 + Adzuna + CareerJet, scores with Bedrock, writes to Supabase.
"""
import json
import uuid
import httpx
from datetime import datetime, timezone
from app.core.config import get_settings
from app.db.connection import get_db
from app.services.bedrock_service import score_jobs


# ── Helpers ───────────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fetch_jsearch(query: str, location: str, num_pages: int = 2) -> list[dict]:
    settings = get_settings()
    jobs = []
    try:
        params = {
            "query": f"{query} {location}".strip(),
            "num_pages": str(num_pages),
            "date_posted": "month",
        }
        r = httpx.get(
            "https://jsearch.p.rapidapi.com/search-v2",
            params=params,
            headers={
                "x-rapidapi-host": "jsearch.p.rapidapi.com",
                "x-rapidapi-key": settings.jsearch_api_key,
            },
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        for j in data.get("data", {}).get("jobs", []):
            jobs.append({
                "source": "jsearch",
                "source_job_id": j.get("job_id", ""),
                "publisher": j.get("job_publisher", ""),
                "title": j.get("job_title", ""),
                "company": j.get("employer_name", ""),
                "description": j.get("job_description", ""),
                "apply_url": j.get("job_apply_link", ""),
                "employer_logo": j.get("employer_logo", ""),
                "location_raw": j.get("job_location", ""),
                "city": j.get("job_city", ""),
                "country": j.get("job_country", "ZA"),
                "is_remote": j.get("job_is_remote", False),
                "employment_type": j.get("job_employment_type", ""),
                "salary_min": j.get("job_min_salary"),
                "salary_max": j.get("job_max_salary"),
                "salary_currency": "ZAR",
                "salary_period": j.get("job_salary_period", ""),
                "salary_raw": j.get("job_salary_string", ""),
                "posted_at": j.get("job_posted_at_datetime_utc"),
            })
    except Exception as e:
        print(f"[JSearch] error: {e}")
    return jobs


def _fetch_adzuna(query: str, location: str, pages: int = 2) -> list[dict]:
    settings = get_settings()
    jobs = []
    try:
        for page in range(1, pages + 1):
            r = httpx.get(
                "https://api.adzuna.com/v1/api/jobs/za/search/{page}".format(page=page),
                params={
                    "app_id": settings.adzuna_app_id,
                    "app_key": settings.adzuna_app_key,
                    "results_per_page": 10,
                    "what": query,
                    "where": location or "South Africa",
                    "content-type": "application/json",
                },
                timeout=20,
            )
            r.raise_for_status()
            for j in r.json().get("results", []):
                jobs.append({
                    "source": "adzuna",
                    "source_job_id": str(j.get("id", "")),
                    "publisher": "Adzuna",
                    "title": j.get("title", ""),
                    "company": j.get("company", {}).get("display_name", ""),
                    "description": j.get("description", ""),
                    "apply_url": j.get("redirect_url", ""),
                    "employer_logo": "",
                    "location_raw": j.get("location", {}).get("display_name", ""),
                    "city": j.get("location", {}).get("area", [""])[-1] if j.get("location", {}).get("area") else "",
                    "country": "ZA",
                    "is_remote": False,
                    "employment_type": j.get("contract_type", ""),
                    "salary_min": j.get("salary_min"),
                    "salary_max": j.get("salary_max"),
                    "salary_currency": "ZAR",
                    "salary_period": "YEAR",
                    "salary_raw": "",
                    "posted_at": j.get("created"),
                })
    except Exception as e:
        print(f"[Adzuna] error: {e}")
    return jobs


def _fetch_careerjet(query: str, location: str, pages: int = 2) -> list[dict]:
    settings = get_settings()
    jobs = []
    try:
        for page in range(1, pages + 1):
            r = httpx.get(
                "https://search.api.careerjet.net/v4/query",
                params={
                    "locale_code": "en_ZA",
                    "keywords": query,
                    "location": location or "South Africa",
                    "page_size": 20,
                    "page": page,
                    "sort": "date",
                    "user_ip": "1.2.3.4",
                    "user_agent": "JobFitAI/1.0",
                },
                auth=(settings.careerjet_affid, ""),
                headers={"Referer": "https://www.vula-pay.co.za/"},
                timeout=20,
            )
            r.raise_for_status()
            data = r.json()
            if data.get("type") != "JOBS":
                print(f"[CareerJet] non-JOBS response: {data.get('type')} — {data.get('message','')}")
                break
            for j in data.get("jobs", []):
                jobs.append({
                    "source": "careerjet",
                    "source_job_id": j.get("url", "")[-40:],
                    "publisher": "CareerJet",
                    "title": j.get("title", ""),
                    "company": j.get("company", ""),
                    "description": j.get("description", ""),
                    "apply_url": j.get("url", ""),
                    "employer_logo": "",
                    "location_raw": j.get("locations", ""),
                    "city": j.get("locations", "").split(",")[0].strip(),
                    "country": "ZA",
                    "is_remote": False,
                    "employment_type": "",
                    "salary_min": j.get("salary_min"),
                    "salary_max": j.get("salary_max"),
                    "salary_currency": j.get("salary_currency_code", "ZAR"),
                    "salary_period": j.get("salary_type", ""),
                    "salary_raw": j.get("salary", ""),
                    "posted_at": j.get("date"),
                })
    except Exception as e:
        print(f"[CareerJet] error: {e}")
    return jobs


def _dedupe(jobs: list[dict]) -> list[dict]:
    """Remove duplicate jobs by title+company similarity."""
    seen = set()
    unique = []
    for j in jobs:
        key = f"{j['title'].lower().strip()}|{j['company'].lower().strip()}"
        if key not in seen:
            seen.add(key)
            unique.append(j)
    return unique


def _save_jobs(user_id: str, session_id: str, raw_jobs: list[dict], scored: list[dict]) -> int:
    db = get_db()
    score_map = {s["job_id"]: s for s in scored}
    saved = 0

    for j in raw_jobs:
        job_id = str(uuid.uuid4())
        j["id"] = job_id
        j["user_id"] = user_id

        # Upsert job (skip if source+source_job_id+user_id already exists)
        try:
            db.table("jobs").upsert(j, on_conflict="source,source_job_id,user_id").execute()
        except Exception as e:
            print(f"[save_jobs] upsert error: {e}")
            continue

        # Save fit score if scored
        score = score_map.get(job_id)
        if score:
            try:
                db.table("fit_scores").upsert({
                    "id": str(uuid.uuid4()),
                    "job_id": job_id,
                    "user_id": user_id,
                    "fit_label": score["fit_label"],
                    "fit_pct": score["fit_pct"],
                    "why_fit": score.get("why_fit", []),
                    "gaps": score.get("gaps", []),
                    "recommendation": score.get("recommendation", ""),
                    "scored_at": _now(),
                }, on_conflict="job_id,user_id").execute()
                saved += 1
            except Exception as e:
                print(f"[save_jobs] fit_score error: {e}")

    return saved


# ── Lambda handler ─────────────────────────────────────────────────────────────

def handler(event: dict, context) -> dict:
    """
    Expected event payload:
    {
        "session_id": "...",
        "user_id": "...",
        "query": "Python developer",
        "location": "South Africa",
        "work_mode": "remote",
        "fit_threshold": 45
    }
    """
    session_id = event.get("session_id", "")
    user_id = event.get("user_id", "")
    query = event.get("query", "")
    location = event.get("location", "South Africa")
    fit_threshold = int(event.get("fit_threshold", 45))

    db = get_db()

    try:
        # 1. Fetch jobs from all sources
        print(f"[job_search] Fetching jobs for: {query} in {location}")
        jsearch_jobs = _fetch_jsearch(query, location)
        adzuna_jobs = _fetch_adzuna(query, location)
        # CareerJet disabled — IP restriction issue, see JFA_Docs/careerjet-issue.md
        # careerjet_jobs = _fetch_careerjet(query, location)

        all_jobs = _dedupe(jsearch_jobs + adzuna_jobs)
        print(f"[job_search] Fetched {len(all_jobs)} unique jobs (jsearch={len(jsearch_jobs)}, adzuna={len(adzuna_jobs)})")

        # Update session: jobs_fetched
        db.table("search_sessions").update({
            "jobs_fetched": len(all_jobs),
        }).eq("id", session_id).execute()

        # 2. Get user profile for scoring
        profile_result = db.table("user_profiles").select("*").eq("user_id", user_id).single().execute()
        profile = profile_result.data or {}

        # Add IDs and user_id before scoring
        for j in all_jobs:
            if "id" not in j:
                j["id"] = str(uuid.uuid4())
            j["user_id"] = user_id

        # 3. Score with Bedrock (batch, max 20 at a time to stay within token limits)
        scored = []
        batch_size = 20
        for i in range(0, len(all_jobs), batch_size):
            batch = all_jobs[i:i + batch_size]
            batch_scores = score_jobs(batch, profile)
            scored.extend(batch_scores)

        print(f"[job_search] Scored {len(scored)} jobs above threshold")

        # Filter by threshold
        scored = [s for s in scored if s.get("fit_pct", 0) >= fit_threshold]

        # 4. Save to DB
        score_map = {s["job_id"]: s for s in scored}
        saved = 0
        for j in all_jobs:
            j["user_id"] = user_id  # ensure user_id is set before upsert
            try:
                db.table("jobs").upsert(j, on_conflict="source,source_job_id,user_id").execute()
            except Exception as e:
                print(f"[job_search] job upsert error: {e}")
                continue

            score = score_map.get(j["id"])
            if score:
                try:
                    db.table("fit_scores").upsert({
                        "id": str(uuid.uuid4()),
                        "job_id": j["id"],
                        "user_id": user_id,
                        "fit_label": score["fit_label"],
                        "fit_pct": score["fit_pct"],
                        "why_fit": score.get("why_fit", []),
                        "gaps": score.get("gaps", []),
                        "recommendation": score.get("recommendation", ""),
                        "scored_at": _now(),
                    }, on_conflict="job_id,user_id").execute()
                    saved += 1
                except Exception as e:
                    print(f"[job_search] fit_score error: {e}")

        # 5. Mark session complete
        db.table("search_sessions").update({
            "status": "completed",
            "jobs_fetched": len(all_jobs),
            "jobs_scored": len(scored),
            "jobs_shown": saved,
            "completed_at": _now(),
        }).eq("id", session_id).execute()

        print(f"[job_search] Done. saved={saved}")
        return {"statusCode": 200, "body": json.dumps({"saved": saved})}

    except Exception as e:
        print(f"[job_search] FATAL: {e}")
        db.table("search_sessions").update({
            "status": "failed",
            "error": str(e),
            "completed_at": _now(),
        }).eq("id", session_id).execute()
        return {"statusCode": 500, "body": json.dumps({"error": str(e)})}
