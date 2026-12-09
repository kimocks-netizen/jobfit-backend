from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ProfileOut(BaseModel):
    id: str
    user_id: str
    job_titles: list[str]
    skills: list[str]
    certifications: list[str]
    years_experience: Optional[int]
    seniority_level: Optional[str]
    preferred_locations: list[str]
    work_modes: list[str]
    min_salary_zar: Optional[int]
    min_salary_usd: Optional[int]
    avoid_keywords: list[str]
    summary: Optional[str]
    updated_at: Optional[datetime]


class ProfileUpdateRequest(BaseModel):
    job_titles: Optional[list[str]] = None
    skills: Optional[list[str]] = None
    certifications: Optional[list[str]] = None
    years_experience: Optional[int] = None
    seniority_level: Optional[str] = None
    preferred_locations: Optional[list[str]] = None
    work_modes: Optional[list[str]] = None
    min_salary_zar: Optional[int] = None
    min_salary_usd: Optional[int] = None
    avoid_keywords: Optional[list[str]] = None
    summary: Optional[str] = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str
