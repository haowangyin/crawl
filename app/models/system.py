from datetime import datetime

from sqlalchemy import ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JsonType
from app.models.mixins import TimestampMixin


class OperationLog(Base):
    __tablename__ = "operation_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    module: Mapped[str | None] = mapped_column(String(64))
    action: Mapped[str | None] = mapped_column(String(64))
    target_type: Mapped[str | None] = mapped_column(String(64))
    target_id: Mapped[int | None]
    request_uri: Mapped[str | None] = mapped_column(String(512))
    request_method: Mapped[str | None] = mapped_column(String(16))
    request_ip: Mapped[str | None] = mapped_column(String(64))
    request_params_json: Mapped[dict | None] = mapped_column(JsonType)
    result_code: Mapped[str | None] = mapped_column(String(32))
    result_message: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime | None]


class LoginLog(Base):
    __tablename__ = "login_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    username: Mapped[str | None] = mapped_column(String(64))
    login_ip: Mapped[str | None] = mapped_column(String(64))
    login_location: Mapped[str | None] = mapped_column(String(128))
    device_info: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[int | None] = mapped_column(SmallInteger)
    message: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime | None]


class SystemConfig(Base, TimestampMixin):
    __tablename__ = "system_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    config_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    config_value: Mapped[str | None] = mapped_column(Text)
    config_group: Mapped[str | None] = mapped_column(String(64))
    remark: Mapped[str | None] = mapped_column(String(255))
