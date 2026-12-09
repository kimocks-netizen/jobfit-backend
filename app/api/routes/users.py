from fastapi import APIRouter, HTTPException, Depends, status
from app.schemas.user import ProfileOut, ProfileUpdateRequest, PasswordChangeRequest
from app.core.deps import get_current_user_id
from app.core.security import verify_password, hash_password
from app.db.connection import get_db
from datetime import datetime, timezone

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me/profile", response_model=ProfileOut)
async def get_profile(user_id: str = Depends(get_current_user_id)):
    db = get_db()
    result = db.table("user_profiles").select("*").eq("user_id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Profile not found"})
    return ProfileOut(**result.data)


@router.patch("/me/profile", response_model=ProfileOut)
async def update_profile(body: ProfileUpdateRequest, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    updates = body.model_dump(exclude_none=True)
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    result = db.table("user_profiles").update(updates).eq("user_id", user_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "not_found", "message": "Profile not found"})
    return ProfileOut(**result.data[0])


@router.patch("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(body: PasswordChangeRequest, user_id: str = Depends(get_current_user_id)):
    db = get_db()
    user = db.table("users").select("password_hash").eq("id", user_id).single().execute()
    if not verify_password(body.current_password, user.data["password_hash"]):
        raise HTTPException(status_code=401, detail={"code": "invalid_credentials", "message": "Current password is incorrect"})
    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail={"code": "weak_password", "message": "Password must be at least 6 characters"})
    db.table("users").update({"password_hash": hash_password(body.new_password)}).eq("id", user_id).execute()
