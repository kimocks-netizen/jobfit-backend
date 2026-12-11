from pydantic import BaseModel, EmailStr, HttpUrl, field_validator, model_validator
from typing import Optional
from datetime import datetime
import re


class ProfileOut(BaseModel):
    id: str
    user_id: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    job_titles: list[str]
    skills: list[str]
    certifications: list[str]
    years_experience: Optional[int] = None
    seniority_level: Optional[str] = None
    preferred_locations: list[str]
    work_modes: list[str]
    min_salary_zar: Optional[int] = None
    min_salary_usd: Optional[int] = None
    avoid_keywords: list[str]
    summary: Optional[str] = None
    job_source_preference: str = "jsearch"
    cv_header_style: str = "blue"
    updated_at: Optional[datetime] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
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
    job_source_preference: Optional[str] = None
    cv_header_style: Optional[str] = None
    @classmethod
    def validate_full_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) > 100:
            raise ValueError('Full name must be 100 characters or less')
        return v.strip() if v else v

    @field_validator('email')
    @classmethod
    def validate_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, v.strip()):
            raise ValueError('Invalid email address')
        if len(v) > 254:
            raise ValueError('Email must be 254 characters or less')
        return v.strip()

    @field_validator('github_url', 'linkedin_url', 'portfolio_url')
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v.strip() == '':
            return None
        v = v.strip()
        if not re.match(r'^https?://', v):
            raise ValueError('URL must start with http:// or https://')
        if len(v) > 500:
            raise ValueError('URL must be 500 characters or less')
        return v

    @field_validator('location')
    @classmethod
    def validate_location(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) > 100:
            raise ValueError('Location must be 100 characters or less')
        return v.strip() if v else v

    @field_validator('summary')
    @classmethod
    def validate_summary(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.strip()) > 1000:
            raise ValueError('Summary must be 1000 characters or less')
        return v

    @field_validator('job_titles')
    @classmethod
    def validate_job_titles(cls, v: Optional[list[str]]) -> Optional[list[str]]:
        if v is not None and len(v) > 4:
            raise ValueError('Maximum 4 job titles allowed')
        return v

    @field_validator('years_experience')
    @classmethod
    def validate_years(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and (v < 0 or v > 50):
            raise ValueError('Years experience must be between 0 and 50')
        return v

    @field_validator('min_salary_zar', 'min_salary_usd')
    @classmethod
    def validate_salary(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v < 0:
            raise ValueError('Salary must be a positive number')
        return v


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str

    @field_validator('new_password')
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        return v
