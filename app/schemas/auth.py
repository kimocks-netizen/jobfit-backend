from pydantic import BaseModel, EmailStr
from datetime import datetime


class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class PublicUser(BaseModel):
    id: str
    full_name: str
    email: str
    avatar_initials: str
    status: str
    role: str
    created_at: datetime


class AuthResponse(BaseModel):
    user: PublicUser
    access_token: str
    refresh_token: str
