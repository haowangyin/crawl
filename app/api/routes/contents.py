from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.response import page_result, success
from app.models.content import ContentTag, ParsedContent, RawContent
from app.models.crawl import CrawlTaskDetail
from app.models.user import User
from app.services.storage import get_object_storage
from app.schemas.content import ContentTagCreate


router = APIRouter()
object_storage = get_object_storage()


@router.get("/contents")
def list_contents(
    page: int = 1,
    pageSize: int = 20,
    siteId: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(ParsedContent)
    if siteId is not None:
        stmt = stmt.where(ParsedContent.site_id == siteId)
    if keyword:
        stmt = stmt.where(ParsedContent.title.ilike(f"%{keyword}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(ParsedContent.id.desc()).offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [{"id": row.id, "siteId": row.site_id, "title": row.title, "publishTime": row.publish_time, "parseStatus": row.parse_status} for row in rows]
    return page_result(items, page, pageSize, total=total)


@router.get("/contents/{content_id}")
def get_content(content_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    content = db.get(ParsedContent, content_id)
    if content is None:
        raise HTTPException(status_code=404, detail="Content not found")
    return success(
        {
            "id": content.id,
            "siteId": content.site_id,
            "title": content.title,
            "summary": content.summary,
            "contentText": content.content_text,
            "contentHtml": content.content_html,
            "parseStatus": content.parse_status,
        }
    )


@router.get("/contents/{content_id}/raw")
def get_raw_content(content_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    content = db.get(ParsedContent, content_id)
    if content is None:
        raise HTTPException(status_code=404, detail="Content not found")
    raw = db.scalar(select(RawContent).where(RawContent.task_id == content.task_id))
    if raw is None:
        return success({"contentId": content_id})
    raw_html = object_storage.read_text(raw.storage_path)
    return success({"contentId": content_id, "storagePath": raw.storage_path, "url": raw.url, "rawHtml": raw_html})


@router.get("/tasks/{task_id}/raw")
def get_task_raw_content(task_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    detail = db.scalar(
        select(CrawlTaskDetail)
        .where(CrawlTaskDetail.task_id == task_id, CrawlTaskDetail.raw_file_path.is_not(None))
        .order_by(CrawlTaskDetail.id.desc())
    )
    if detail is None or not detail.raw_file_path:
        raise HTTPException(status_code=404, detail="Raw content not found for task")
    raw_html = object_storage.read_text(detail.raw_file_path)
    return success({"taskId": task_id, "storagePath": detail.raw_file_path, "requestUrl": detail.request_url, "rawHtml": raw_html})


@router.delete("/contents/{content_id}")
def delete_content(content_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    content = db.get(ParsedContent, content_id)
    if content is None:
        raise HTTPException(status_code=404, detail="Content not found")
    db.delete(content)
    db.commit()
    return success({"id": content_id}, message="content deleted")


@router.post("/contents/{content_id}/tags")
def add_content_tag(
    content_id: int,
    payload: ContentTagCreate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    tag = ContentTag(content_id=content_id, **payload.model_dump())
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return success({"id": tag.id, "contentId": content_id, **payload.model_dump()}, message="tag added")


@router.delete("/contents/{content_id}/tags/{tag_id}")
def delete_content_tag(content_id: int, tag_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    tag = db.get(ContentTag, tag_id)
    if tag is None:
        raise HTTPException(status_code=404, detail="Tag not found")
    db.delete(tag)
    db.commit()
    return success({"contentId": content_id, "tagId": tag_id}, message="tag deleted")


@router.post("/contents/batch/export")
def export_contents(content_ids: list[int] = Body(...), _: User = Depends(get_current_user)) -> dict:
    return success({"contentIds": content_ids, "filePath": "/exports/contents.xlsx"})


@router.get("/contents/search")
def search_contents(
    q: str,
    page: int = 1,
    pageSize: int = 20,
    siteId: int | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(ParsedContent).where(ParsedContent.title.ilike(f"%{q}%"))
    if siteId is not None:
        stmt = stmt.where(ParsedContent.site_id == siteId)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [{"id": row.id, "siteId": row.site_id, "title": row.title} for row in rows]
    return page_result(items, page, pageSize, total=total)
