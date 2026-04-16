from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import Permission, Role, RolePermission, User, UserRole


DEFAULT_PERMISSIONS = [
    ("site:view", "View Sites", "site"),
    ("site:create", "Create Sites", "site"),
    ("site:update", "Update Sites", "site"),
    ("job:view", "View Jobs", "job"),
    ("job:run", "Run Jobs", "job"),
    ("content:view", "View Contents", "content"),
    ("content:export", "Export Contents", "content"),
    ("analysis:view", "View Analysis", "analysis"),
    ("system:view", "View System", "system"),
    ("system:update", "Update System", "system"),
]


def seed_initial_data() -> None:
    db: Session = SessionLocal()
    try:
        admin = db.scalar(select(User).where(User.username == "admin"))
        if admin is None:
            admin = User(
                username="admin",
                password_hash=hash_password("admin123"),
                nickname="Administrator",
                email="admin@example.com",
                status=1,
            )
            db.add(admin)
            db.flush()

        role = db.scalar(select(Role).where(Role.name == "super_admin"))
        if role is None:
            role = Role(name="super_admin", description="Default super administrator")
            db.add(role)
            db.flush()

        for code, name, module in DEFAULT_PERMISSIONS:
            permission = db.scalar(select(Permission).where(Permission.code == code))
            if permission is None:
                permission = Permission(code=code, name=name, module=module)
                db.add(permission)
                db.flush()

            role_permission = db.scalar(
                select(RolePermission).where(
                    RolePermission.role_id == role.id,
                    RolePermission.permission_id == permission.id,
                )
            )
            if role_permission is None:
                db.add(RolePermission(role_id=role.id, permission_id=permission.id))

        user_role = db.scalar(select(UserRole).where(UserRole.user_id == admin.id, UserRole.role_id == role.id))
        if user_role is None:
            db.add(UserRole(user_id=admin.id, role_id=role.id))

        db.commit()
    finally:
        db.close()
