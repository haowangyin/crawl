from datetime import datetime

from sqlalchemy import ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin


class RawContent(Base):
    __tablename__ = "raw_contents"

    id: Mapped[int] = mapped_column(primary_key=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id"), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    content_type: Mapped[str | None] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(String(512), nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(128))
    fetched_at: Mapped[datetime | None]
    created_at: Mapped[datetime | None]


class ParsedContent(Base, TimestampMixin):
    __tablename__ = "parsed_contents"

    id: Mapped[int] = mapped_column(primary_key=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id"), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    title: Mapped[str | None] = mapped_column(String(512))
    author: Mapped[str | None] = mapped_column(String(255))
    publish_time: Mapped[datetime | None]
    summary: Mapped[str | None] = mapped_column(Text)
    content_text: Mapped[str | None] = mapped_column(Text)
    content_html: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(128))
    language: Mapped[str | None] = mapped_column(String(32))
    source_id: Mapped[str | None] = mapped_column(String(128))
    content_hash: Mapped[str | None] = mapped_column(String(128))
    dedup_status: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    parse_status: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)


class ContentAttachment(Base):
    __tablename__ = "content_attachments"

    id: Mapped[int] = mapped_column(primary_key=True)
    content_id: Mapped[int] = mapped_column(ForeignKey("parsed_contents.id"), nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(255))
    file_type: Mapped[str | None] = mapped_column(String(64))
    file_url: Mapped[str | None] = mapped_column(String(512))
    storage_path: Mapped[str | None] = mapped_column(String(512))
    created_at: Mapped[datetime | None]


class ContentTag(Base):
    __tablename__ = "content_tags"

    id: Mapped[int] = mapped_column(primary_key=True)
    content_id: Mapped[int] = mapped_column(ForeignKey("parsed_contents.id"), nullable=False)
    tag_name: Mapped[str] = mapped_column(String(64), nullable=False)
    tag_type: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime | None]
