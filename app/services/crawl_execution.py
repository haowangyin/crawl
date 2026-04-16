from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.content import ParsedContent, RawContent
from app.models.crawl import CrawlJob, CrawlTask, CrawlTaskDetail, CrawlTaskLog
from app.models.site import Site, SiteRule
from app.core.config import get_settings
from app.services.parser import extract_detail_fields, extract_detail_links, extract_next_page_url
from app.services.crawlers.factory import get_crawler
from app.services.storage import get_object_storage


settings = get_settings()
object_storage = get_object_storage()


def append_task_log(db: Session, task_id: int, level: str, message: str) -> None:
    db.add(CrawlTaskLog(task_id=task_id, log_level=level, message=message, logged_at=datetime.utcnow()))


def has_existing_content_url(db: Session, url: str, exclude_task_id: int | None = None) -> bool:
    stmt = select(ParsedContent.id).where(ParsedContent.url == url)
    if exclude_task_id is not None:
        stmt = stmt.where(ParsedContent.task_id != exclude_task_id)
    return db.scalar(stmt.limit(1)) is not None


def has_existing_content_hash(db: Session, content_hash: str | None, exclude_task_id: int | None = None) -> bool:
    if not content_hash:
        return False
    stmt = select(ParsedContent.id).where(ParsedContent.content_hash == content_hash)
    if exclude_task_id is not None:
        stmt = stmt.where(ParsedContent.task_id != exclude_task_id)
    return db.scalar(stmt.limit(1)) is not None


def append_task_detail(
    db: Session,
    task_id: int,
    request_url: str,
    response_status_code: int | None,
    raw_file_path: str | None,
    fingerprint: str | None,
) -> None:
    db.add(
        CrawlTaskDetail(
            task_id=task_id,
            request_url=request_url,
            request_method="GET",
            response_status_code=response_status_code,
            raw_file_path=raw_file_path,
            fingerprint=fingerprint,
            created_at=datetime.utcnow(),
        )
    )


def enqueue_child_task(task_id: int) -> None:
    if settings.crawl_run_mode == "sync":
        from app.db.session import SessionLocal

        child_db = SessionLocal()
        try:
            execute_crawl_task(child_db, task_id)
        finally:
            child_db.close()
        return

    from app.worker.tasks import execute_task

    execute_task.delay(task_id)


def _create_detail_tasks(db: Session, parent_task: CrawlTask, urls: list[str]) -> tuple[list[int], int]:
    created_task_ids: list[int] = []
    skipped_existing = 0
    parent_job = db.get(CrawlJob, parent_task.job_id)
    for index, url in enumerate(urls, start=1):
        exists = db.scalar(select(CrawlTask).where(CrawlTask.job_id == parent_task.job_id, CrawlTask.seed_url == url))
        if exists is not None:
            continue
        if parent_job is not None and parent_job.job_type == "increment" and has_existing_content_url(db, url):
            skipped_existing += 1
            continue
        detail_task = CrawlTask(
            job_id=parent_task.job_id,
            site_id=parent_task.site_id,
            rule_id=parent_task.rule_id,
            task_no=f"{parent_task.task_no}-D{index}",
            task_type="detail",
            seed_url=url,
            status="pending",
            priority=parent_task.priority,
            retry_count=0,
            max_retry_count=parent_task.max_retry_count,
        )
        db.add(detail_task)
        db.flush()
        created_task_ids.append(detail_task.id)
    return created_task_ids, skipped_existing


def _handle_list_task(db: Session, task: CrawlTask, site: Site, rule: SiteRule) -> None:
    crawler = get_crawler(site.crawl_mode)
    current_url = task.seed_url
    page_no = 0
    max_depth = max(rule.max_depth or 1, 1)
    visited_pages: set[str] = set()
    collected_links: list[str] = []

    while current_url and page_no < max_depth:
        if current_url in visited_pages:
            append_task_log(db, task.id, "WARNING", f"Pagination stopped on repeated page: {current_url}")
            break

        visited_pages.add(current_url)
        page_no += 1
        result = crawler.fetch(current_url)
        stored_page = object_storage.save_text(
            result.content_html or "",
            suffix=".html",
            prefix=f"raw/site-{task.site_id}/task-{task.id}/list-page",
        )
        append_task_detail(
            db=db,
            task_id=task.id,
            request_url=result.url,
            response_status_code=result.status_code,
            raw_file_path=stored_page.storage_path,
            fingerprint=result.content_hash,
        )

        page_links = extract_detail_links(result.url, result.content_html or "", rule)
        for link in page_links:
            if link not in collected_links:
                collected_links.append(link)

        append_task_log(db, task.id, "INFO", f"Fetched list page {page_no}: {result.url}, collected {len(page_links)} links")

        if not rule.is_pagination:
            break

        next_url = extract_next_page_url(result.url, result.content_html or "", rule)
        if not next_url:
            append_task_log(db, task.id, "INFO", "Pagination finished: next page not found")
            break
        current_url = next_url

    created_task_ids, skipped_existing = _create_detail_tasks(db, task, collected_links)
    task.status = "success"
    task.finished_at = datetime.utcnow()
    task.error_message = None
    append_task_log(
        db,
        task.id,
        "INFO",
        f"List task finished, crawled {page_no} page(s), collected {len(collected_links)} unique links, enqueued {len(created_task_ids)} detail tasks, skipped {skipped_existing} existing links",
    )
    db.add(task)
    db.commit()
    for child_task_id in created_task_ids:
        enqueue_child_task(child_task_id)


def _handle_detail_task(db: Session, task: CrawlTask, site: Site, rule: SiteRule) -> None:
    crawler = get_crawler(site.crawl_mode)
    result = crawler.fetch(task.seed_url)
    fields = extract_detail_fields(result.content_html or "", rule)
    duplicate_by_url = has_existing_content_url(db, result.url, exclude_task_id=task.id)
    duplicate_by_hash = has_existing_content_hash(db, result.content_hash, exclude_task_id=task.id)
    dedup_status = 2 if (duplicate_by_url or duplicate_by_hash) else 1
    stored_page = object_storage.save_text(
        result.content_html or "",
        suffix=".html",
        prefix=f"raw/site-{task.site_id}/task-{task.id}/detail",
    )

    raw_content = RawContent(
        site_id=task.site_id,
        task_id=task.id,
        url=result.url,
        content_type="html",
        storage_path=stored_page.storage_path,
        content_hash=result.content_hash,
        fetched_at=datetime.utcnow(),
    )
    db.add(raw_content)
    append_task_detail(
        db=db,
        task_id=task.id,
        request_url=result.url,
        response_status_code=result.status_code,
        raw_file_path=stored_page.storage_path,
        fingerprint=result.content_hash,
    )

    parsed_content = db.scalar(select(ParsedContent).where(ParsedContent.task_id == task.id))
    if parsed_content is None:
        parsed_content = ParsedContent(
            site_id=task.site_id,
            task_id=task.id,
            url=result.url,
            title=fields["title"] or result.title,
            author=fields["author"] or result.author,
            summary=result.summary,
            content_text=fields["content_text"] or result.content_text,
            content_html=fields["content_html"] or result.content_html,
            content_hash=result.content_hash,
            parse_status=1,
            dedup_status=dedup_status,
        )
    else:
        parsed_content.url = result.url
        parsed_content.title = fields["title"] or result.title
        parsed_content.author = fields["author"] or result.author
        parsed_content.summary = result.summary
        parsed_content.content_text = fields["content_text"] or result.content_text
        parsed_content.content_html = fields["content_html"] or result.content_html
        parsed_content.content_hash = result.content_hash
        parsed_content.parse_status = 1
        parsed_content.dedup_status = dedup_status

    db.add(parsed_content)
    task.status = "success"
    task.finished_at = datetime.utcnow()
    task.error_message = None
    if dedup_status == 2:
        append_task_log(db, task.id, "INFO", "Detail task finished with duplicate content detected")
    else:
        append_task_log(db, task.id, "INFO", "Detail task finished successfully")
    db.add(task)
    db.commit()


def execute_crawl_task(db: Session, task_id: int) -> None:
    task = db.get(CrawlTask, task_id)
    if task is None:
        return

    site = db.get(Site, task.site_id)
    rule = db.get(SiteRule, task.rule_id)
    if site is None or rule is None or not task.seed_url:
        task.status = "failed"
        task.error_message = "Missing site, rule, or seed URL"
        append_task_log(db, task.id, "ERROR", task.error_message)
        db.add(task)
        db.commit()
        return

    task.status = "running"
    task.started_at = datetime.utcnow()
    append_task_log(db, task.id, "INFO", f"Task started for {task.seed_url}")
    db.add(task)
    db.commit()

    try:
        if task.task_type == "list":
            _handle_list_task(db, task, site, rule)
        else:
            _handle_detail_task(db, task, site, rule)
    except Exception as exc:
        task.status = "failed"
        task.finished_at = datetime.utcnow()
        task.error_message = str(exc)
        append_task_log(db, task.id, "ERROR", f"Task failed: {exc}")
        db.add(task)
        db.commit()
        raise
