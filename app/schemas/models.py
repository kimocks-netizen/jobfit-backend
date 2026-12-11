from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ── CV ────────────────────────────────────────────────────────────────────────

class CVMeta(BaseModel):
    id: str
    user_id: str
    file_name: str
    file_size_bytes: int
    s3_key: str
    file_url: Optional[str] = None
    cv_content: Optional[str] = None
    status: str
    kb_sync_status: str
    kb_synced_at: Optional[datetime] = None
    created_at: datetime


# ── Jobs ──────────────────────────────────────────────────────────────────────

class FitScore(BaseModel):
    fit_label: str
    fit_pct: int
    why_fit: list[str]
    gaps: list[str]
    recommendation: str


class JobResult(BaseModel):
    id: str
    title: str
    company: Optional[str]
    location: Optional[str]
    city: Optional[str]
    country: Optional[str]
    work_mode: Optional[str]
    employment_type: Optional[str]
    salary_min: Optional[float]
    salary_max: Optional[float]
    salary_currency: Optional[str]
    salary_raw: Optional[str]
    apply_url: Optional[str]
    employer_logo: Optional[str]
    posted_at: Optional[datetime]
    source: str
    publisher: Optional[str]
    description: Optional[str] = None
    fit_score: Optional[FitScore] = None


class JobSearchRequest(BaseModel):
    query: str
    location: Optional[str] = None
    work_mode: Optional[str] = None
    time_filter: str = "last_week"
    fit_threshold: int = 45
    job_source: str = "jsearch"  # auto | jsearch | adzuna | careerjet


class SearchSessionOut(BaseModel):
    id: str
    status: str
    jobs_fetched: int
    jobs_scored: int
    jobs_shown: int
    triggered_at: datetime
    completed_at: Optional[datetime]
    error: Optional[str]


# ── Applications ──────────────────────────────────────────────────────────────

class ApplicationCreate(BaseModel):
    job_title: str
    company: str
    apply_url: Optional[str] = None
    status: str = "applied"
    applied_date: str
    follow_up_date: Optional[str] = None
    tailored_cv_id: Optional[str] = None
    notes: Optional[str] = None
    salary_offered: Optional[float] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    follow_up_date: Optional[str] = None
    notes: Optional[str] = None
    outcome: Optional[str] = None
    salary_offered: Optional[float] = None


class ApplicationOut(BaseModel):
    id: str
    user_id: str
    job_title: str
    company: str
    apply_url: Optional[str]
    status: str
    applied_date: str
    follow_up_date: Optional[str]
    tailored_cv_id: Optional[str]
    notes: Optional[str]
    outcome: Optional[str]
    salary_offered: Optional[float]
    created_at: datetime
    updated_at: datetime


# ── Tailor ────────────────────────────────────────────────────────────────────

class TailorRequest(BaseModel):
    job_description: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    job_id: Optional[str] = None
    notes: Optional[str] = None


class TailoredCVOut(BaseModel):
    id: str
    user_id: str
    job_title: Optional[str]
    company: Optional[str]
    cv_content: str
    gaps_identified: list[str]
    keywords_added: list[str]
    model_used: str
    created_at: datetime


# ── Tenders ───────────────────────────────────────────────────────────────────

class TenderResult(BaseModel):
    id: str
    title: str
    issuing_body: str
    reference_number: Optional[str]
    value_estimate: Optional[str]
    deadline: Optional[str]
    apply_url: Optional[str]
    fit_label: Optional[str]
    fit_pct: Optional[int]
    why_fit: list[str]
    disqualifiers: list[str]
    recommendation: Optional[str]
    response_draft: Optional[str]
    scored_at: Optional[datetime]
