from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.response import page_result, success
from app.core.security import hash_password
from app.models.user import Permission, Role, RolePermission, User
from app.schemas.user import RolePermissionUpdate, UserCreate, UserUpdate


router = APIRouter()


@router.get("/users")
def list_users(
    page: int = 1,
    pageSize: int = 20,
    username: str | None = None,
    status: int | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(User)
    if username:
        stmt = stmt.where(User.username.ilike(f"%{username}%"))
    if status is not None:
        stmt = stmt.where(User.status == status)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [
        {
            "id": row.id,
            "username": row.username,
            "nickname": row.nickname,
            "email": row.email,
            "phone": row.phone,
            "status": row.status,
        }
        for row in rows
    ]
    return page_result(items, page, pageSize, total=total)


@router.post("/users")
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    exists = db.scalar(select(User).where(User.username == payload.username))
    if exists is not None:
        raise HTTPException(status_code=400, detail="Username already exists")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        nickname=payload.nickname,
        email=payload.email,
        phone=payload.phone,
        status=1,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return success({"id": user.id, **payload.model_dump(exclude={"password"})}, message="user created")


@router.get("/users/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return success({"id": user.id, "username": user.username, "nickname": user.nickname, "status": user.status})


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    db.add(user)
    db.commit()
    return success({"id": user_id, **payload.model_dump(exclude_none=True)}, message="user updated")


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.status = 0
    db.add(user)
    db.commit()
    return success({"id": user_id}, message="user deleted")


@router.put("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    status_value: int = Body(..., embed=True),
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.status = status_value
    db.add(user)
    db.commit()
    return success({"id": user_id, "status": status_value}, message="status updated")


@router.put("/users/{user_id}/reset-password")
def reset_password(
    user_id: int,
    password: str = Body(..., embed=True),
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.password_hash = hash_password(password)
    db.add(user)
    db.commit()
    return success({"id": user_id}, message="password reset")


@router.get("/roles")
def list_roles(db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rows = db.scalars(select(Role).order_by(Role.id.asc())).all()
    return success([{"id": row.id, "name": row.name, "description": row.description} for row in rows])


@router.post("/roles")
def create_role(
    name: str = Body(..., embed=True),
    description: str | None = Body(None, embed=True),
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    role = Role(name=name, description=description)
    db.add(role)
    db.commit()
    db.refresh(role)
    return success({"id": role.id, "name": role.name, "description": role.description}, message="role created")


@router.put("/roles/{role_id}")
def update_role(
    role_id: int,
    name: str = Body(..., embed=True),
    description: str | None = Body(None, embed=True),
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    role.name = name
    role.description = description
    db.add(role)
    db.commit()
    return success({"id": role_id, "name": name, "description": description}, message="role updated")


@router.delete("/roles/{role_id}")
def delete_role(role_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    db.delete(role)
    db.commit()
    return success({"id": role_id}, message="role deleted")


@router.get("/permissions")
def list_permissions(db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rows = db.scalars(select(Permission).order_by(Permission.id.asc())).all()
    return success([{"id": row.id, "code": row.code, "name": row.name, "module": row.module} for row in rows])


@router.put("/roles/{role_id}/permissions")
def update_role_permissions(
    role_id: int,
    payload: RolePermissionUpdate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    role = db.get(Role, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    current = db.scalars(select(RolePermission).where(RolePermission.role_id == role_id)).all()
    for row in current:
        db.delete(row)
    for permission_id in payload.permission_ids:
        db.add(RolePermission(role_id=role_id, permission_id=permission_id))
    db.commit()
    return success({"roleId": role_id, "permissionIds": payload.permission_ids}, message="permissions updated")
