from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.security import decode_token
from app.db.connection import get_db

bearer = HTTPBearer()


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> str:
    token = credentials.credentials
    try:
        payload = decode_token(token)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"code": "token_invalid", "message": "Invalid or expired token"})

    if payload.get("kind") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"code": "token_invalid", "message": "Not an access token"})

    return payload["sub"]


async def require_admin(user_id: str = Depends(get_current_user_id)) -> str:
    db = get_db()
    result = db.table("user_roles").select("role").eq("user_id", user_id).single().execute()
    if not result.data or result.data.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"code": "admin_required", "message": "Admin access required"})
    return user_id
