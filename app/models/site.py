from sqlalchemy import Boolean, ForeignKey, Integer, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JsonType
from app.models.mixins import TimestampMixin


class Site(Base, TimestampMixin):
    __tablename__ = "sites"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    base_url: Mapped[str] = mapped_column(String(512), nullable=False)
    domain: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    crawl_mode: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    charset: Mapped[str | None] = mapped_column(String(32))
    remark: Mapped[str | None] = mapped_column(String(255))
    created_by: Mapped[int | None]


class SiteRule(Base, TimestampMixin):
    __tablename__ = "site_rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(128), nullable=False)
    list_url: Mapped[str | None] = mapped_column(String(512))
    list_selector: Mapped[str | None] = mapped_column(Text)
    detail_selector: Mapped[str | None] = mapped_column(Text)
    title_selector: Mapped[str | None] = mapped_column(String(255))
    content_selector: Mapped[str | None] = mapped_column(String(255))
    author_selector: Mapped[str | None] = mapped_column(String(255))
    publish_time_selector: Mapped[str | None] = mapped_column(String(255))
    next_page_selector: Mapped[str | None] = mapped_column(String(255))
    extract_type: Mapped[str] = mapped_column(String(16), default="css", nullable=False)
    is_pagination: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    max_depth: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class SiteRequestConfig(Base, TimestampMixin):
    __tablename__ = "site_request_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False, unique=True)
    headers_json: Mapped[dict | None] = mapped_column(JsonType)
    cookies_json: Mapped[dict | None] = mapped_column(JsonType)
    user_agent: Mapped[str | None] = mapped_column(String(255))
    proxy_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    timeout_ms: Mapped[int | None]
    retry_times: Mapped[int | None]
    sleep_min_ms: Mapped[int | None]
    sleep_max_ms: Mapped[int | None]
    rate_limit_per_minute: Mapped[int | None]
