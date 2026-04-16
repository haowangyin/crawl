from datetime import date, datetime

from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JsonType
from app.models.mixins import TimestampMixin


class AnalysisTask(Base):
    __tablename__ = "analysis_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_name: Mapped[str] = mapped_column(String(128), nullable=False)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[int | None]
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]
    result_summary: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime | None]


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_task_id: Mapped[int] = mapped_column(ForeignKey("analysis_tasks.id"), nullable=False)
    content_id: Mapped[int] = mapped_column(ForeignKey("parsed_contents.id"), nullable=False)
    sentiment: Mapped[str | None] = mapped_column(String(32))
    score: Mapped[float | None] = mapped_column(Numeric(10, 4))
    topics_json: Mapped[dict | None] = mapped_column(JsonType)
    entities_json: Mapped[dict | None] = mapped_column(JsonType)
    keywords_json: Mapped[dict | None] = mapped_column(JsonType)
    summary_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime | None]


class ReportDefinition(Base, TimestampMixin):
    __tablename__ = "report_definitions"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_name: Mapped[str] = mapped_column(String(128), nullable=False)
    report_type: Mapped[str] = mapped_column(String(64), nullable=False)
    config_json: Mapped[dict | None] = mapped_column(JsonType)
    created_by: Mapped[int | None]


class ReportInstance(Base):
    __tablename__ = "report_instances"

    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("report_definitions.id"), nullable=False)
    report_date: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    result_json: Mapped[dict | None] = mapped_column(JsonType)
    file_path: Mapped[str | None] = mapped_column(String(512))
    generated_at: Mapped[datetime | None]
