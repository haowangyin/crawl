from pydantic import BaseModel


class UserCreate(BaseModel):
    username: str
    password: str
    nickname: str | None = None
    email: str | None = None
    phone: str | None = None


class UserUpdate(BaseModel):
    nickname: str | None = None
    email: str | None = None
    phone: str | None = None
    status: int | None = None


class RolePermissionUpdate(BaseModel):
    permission_ids: list[int]
