from datetime import datetime

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JsonType
from app.models.mixins import TimestampMixin


class CrawlJob(Base, TimestampMixin):
    __tablename__ = "crawl_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_name: Mapped[str] = mapped_column(String(128), nullable=False)
    job_type: Mapped[str] = mapped_column(String(32), nullable=False)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    rule_id: Mapped[int] = mapped_column(ForeignKey("site_rules.id"), nullable=False)
    cron_expr: Mapped[str | None] = mapped_column(String(64))
    priority: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)
    last_run_at: Mapped[datetime | None]
    next_run_at: Mapped[datetime | None]
    created_by: Mapped[int | None]


class CrawlTask(Base, TimestampMixin):
    __tablename__ = "crawl_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("crawl_jobs.id"), nullable=False)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    rule_id: Mapped[int] = mapped_column(ForeignKey("site_rules.id"), nullable=False)
    task_no: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False)
    seed_url: Mapped[str | None] = mapped_column(String(1024))
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retry_count: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    worker_name: Mapped[str | None] = mapped_column(String(128))
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]
    error_message: Mapped[str | None] = mapped_column(Text)


class CrawlTaskDetail(Base):
    __tablename__ = "crawl_task_details"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id"), nullable=False)
    request_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    request_method: Mapped[str | None] = mapped_column(String(16))
    request_headers_json: Mapped[dict | None] = mapped_column(JsonType)
    response_status_code: Mapped[int | None]
    response_time_ms: Mapped[int | None]
    redirect_url: Mapped[str | None] = mapped_column(String(1024))
    raw_file_path: Mapped[str | None] = mapped_column(String(512))
    snapshot_file_path: Mapped[str | None] = mapped_column(String(512))
    fingerprint: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime | None]


class CrawlTaskLog(Base):
    __tablename__ = "crawl_task_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id"), nullable=False)
    log_level: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    logged_at: Mapped[datetime | None]
