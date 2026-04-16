from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.audit import write_operation_log
from app.core.response import success
from app.core.security import create_access_token, verify_password
from app.models.system import LoginLog
from app.models.user import User
from app.schemas.auth import LoginRequest


router = APIRouter()


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db_session)) -> dict:
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    user.last_login_at = datetime.utcnow()
    db.add(user)
    db.add(
        LoginLog(
            user_id=user.id,
            username=user.username,
            status=1,
            message="login success",
        )
    )
    write_operation_log(
        db=db,
        user=user,
        module="auth",
        action="login",
        target_type="user",
        target_id=user.id,
    )
    db.commit()

    token = create_access_token(str(user.id))
    return success(
        {
            "token": token,
            "refreshToken": token,
            "user": {"id": user.id, "username": user.username, "roles": ["super_admin"]},
        }
    )


@router.post("/logout")
def logout() -> dict:
    return success(message="logged out")


@router.get("/profile")
def profile(current_user: User = Depends(get_current_user)) -> dict:
    return success(
        {
            "id": current_user.id,
            "username": current_user.username,
            "roles": ["super_admin"],
            "permissions": ["site:view", "job:run", "content:export"],
        }
    )


@router.post("/refresh")
def refresh_token() -> dict:
    return success({"token": "new-jwt-token"})
