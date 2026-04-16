from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.content import ParsedContent, RawContent
from app.models.crawl import CrawlTask
from app.models.site import SiteRule
from app.services.parser import extract_detail_fields
from app.services.storage import get_object_storage


def backfill_parsed_contents() -> None:
    db: Session = SessionLocal()
    storage = get_object_storage()
    try:
        parsed_rows = db.scalars(select(ParsedContent).order_by(ParsedContent.id.asc())).all()
        for parsed in parsed_rows:
            raw = db.scalar(select(RawContent).where(RawContent.task_id == parsed.task_id))
            task = db.get(CrawlTask, parsed.task_id)
            if raw is None or task is None:
                continue
            rule = db.get(SiteRule, task.rule_id)
            if rule is None:
                continue

            html = storage.read_text(raw.storage_path)
            fields = extract_detail_fields(html, rule)

            parsed.title = fields["title"] or parsed.title
            parsed.author = fields["author"] or parsed.author
            parsed.content_text = fields["content_text"] or parsed.content_text
            parsed.content_html = fields["content_html"] or parsed.content_html
            parsed.summary = (parsed.content_text or "")[:500] or parsed.summary
            db.add(parsed)

        db.commit()
    finally:
        db.close()
