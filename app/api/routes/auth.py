from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas.auth import RegisterRequest, LoginRequest, RefreshRequest, LogoutRequest, AuthResponse, PublicUser
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.deps import get_current_user_id
from app.db.connection import get_db
from datetime import datetime, timezone
import uuid

router = APIRouter(prefix="/auth", tags=["auth"])


def _make_initials(full_name: str) -> str:
    parts = full_name.strip().split()
    return "".join(p[0].upper() for p in parts[:2])


def _build_auth_response(user_row: dict, role: str) -> AuthResponse:
    user = PublicUser(
        id=user_row["id"],
        full_name=user_row["full_name"],
        email=user_row["email"],
        avatar_initials=user_row["avatar_initials"],
        status=user_row["status"],
        role=role,
        created_at=user_row["created_at"],
    )
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    # Store refresh token hash in DB
    db = get_db()
    db.table("refresh_tokens").insert({
        "id": str(uuid.uuid4()),
        "user_id": user.id,
        "token": refresh_token,
        "expires_at": (datetime.now(timezone.utc).replace(microsecond=0).isoformat()),
    }).execute()

    return AuthResponse(user=user, access_token=access_token, refresh_token=refresh_token)


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=AuthResponse)
async def register(body: RegisterRequest):
    db = get_db()

    # Check email taken
    existing = db.table("users").select("id").eq("email", body.email).execute()
    if existing.data:
        raise HTTPException(status_code=409, detail={"code": "email_taken", "message": "Email already registered"})

    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail={"code": "weak_password", "message": "Password must be at least 6 characters"})

    user_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    user_row = {
        "id": user_id,
        "full_name": body.full_name,
        "email": body.email,
        "password_hash": hash_password(body.password),
        "avatar_initials": _make_initials(body.full_name),
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    db.table("users").insert(user_row).execute()
    db.table("user_roles").insert({"user_id": user_id, "role": "user"}).execute()
    db.table("user_profiles").insert({"id": str(uuid.uuid4()), "user_id": user_id}).execute()

    return _build_auth_response(user_row, "user")


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginRequest):
    db = get_db()
    result = db.table("users").select("*").eq("email", body.email).execute()
    if not result.data:
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials", "message": "Invalid email or password"})

    user = result.data[0]
    if user["status"] == "suspended":
        raise HTTPException(status_code=403, detail={"code": "account_suspended", "message": "Account suspended"})

    if not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials", "message": "Invalid email or password"})

    role_result = db.table("user_roles").select("role").eq("user_id", user["id"]).execute()
    role = role_result.data[0]["role"] if role_result.data else "user"

    return _build_auth_response(user, role)


@router.post("/refresh", response_model=AuthResponse)
async def refresh(body: RefreshRequest):
    try:
        payload = decode_token(body.refresh_token)
    except ValueError:
        raise HTTPException(status_code=401, detail={"code": "token_invalid", "message": "Invalid refresh token"})

    if payload.get("kind") != "refresh":
        raise HTTPException(status_code=401, detail={"code": "token_invalid", "message": "Not a refresh token"})

    db = get_db()
    stored = db.table("refresh_tokens").select("*").eq("token", body.refresh_token).execute()
    if not stored.data:
        raise HTTPException(status_code=401, detail={"code": "token_invalid", "message": "Token revoked or not found"})

    # Rotate — revoke old, issue new
    db.table("refresh_tokens").delete().eq("token", body.refresh_token).execute()

    user_result = db.table("users").select("*").eq("id", payload["sub"]).execute()
    if not user_result.data:
        raise HTTPException(status_code=401, detail={"code": "token_invalid", "message": "User not found"})

    user = user_result.data[0]
    role_result = db.table("user_roles").select("role").eq("user_id", user["id"]).execute()
    role = role_result.data[0]["role"] if role_result.data else "user"

    return _build_auth_response(user, role)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: LogoutRequest):
    db = get_db()
    db.table("refresh_tokens").delete().eq("token", body.refresh_token).execute()


@router.get("/me", response_model=PublicUser)
async def me(user_id: str = Depends(get_current_user_id)):
    db = get_db()
    user = db.table("users").select("*").eq("id", user_id).single().execute()
    role_result = db.table("user_roles").select("role").eq("user_id", user_id).execute()
    role = role_result.data[0]["role"] if role_result.data else "user"
    u = user.data
    return PublicUser(
        id=u["id"], full_name=u["full_name"], email=u["email"],
        avatar_initials=u["avatar_initials"], status=u["status"],
        role=role, created_at=u["created_at"],
    )
