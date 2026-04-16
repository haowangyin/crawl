from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.audit import write_operation_log
from app.core.response import page_result, success
from app.models.analysis import AnalysisResult, AnalysisTask
from app.models.content import ParsedContent
from app.models.crawl import CrawlTask
from app.models.site import Site
from app.models.user import User
from app.schemas.analysis import AnalysisTaskCreate


router = APIRouter()


@router.post("/analysis/tasks")
def create_analysis_task(
    payload: AnalysisTaskCreate,
    request: Request,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> dict:
    task = AnalysisTask(
        task_name=f"{payload.task_type}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        task_type=payload.task_type,
        status="pending",
        target_type=payload.target_type,
        target_id=payload.target_ids[0] if payload.target_ids else None,
    )
    db.add(task)
    db.flush()

    for content_id in payload.target_ids:
        result = AnalysisResult(
            analysis_task_id=task.id,
            content_id=content_id,
            sentiment="unknown",
            score=0,
            summary_text=None,
        )
        db.add(result)

    write_operation_log(
        db=db,
        user=current_user,
        module="analysis",
        action="create",
        target_type="analysis_task",
        target_id=task.id,
        request_uri=str(request.url.path),
        request_method=request.method,
        request_ip=request.client.host if request.client else None,
        request_params_json=payload.model_dump(),
    )
    db.commit()
    return success({"id": task.id, **payload.model_dump(), "status": task.status}, message="analysis task created")


@router.get("/analysis/tasks")
def list_analysis_tasks(
    page: int = 1,
    pageSize: int = 20,
    taskType: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(AnalysisTask)
    if taskType:
        stmt = stmt.where(AnalysisTask.task_type == taskType)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(AnalysisTask.id.desc()).offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [
        {
            "id": row.id,
            "taskName": row.task_name,
            "taskType": row.task_type,
            "status": row.status,
            "targetType": row.target_type,
            "targetId": row.target_id,
            "createdAt": row.created_at,
        }
        for row in rows
    ]
    return page_result(items, page, pageSize, total=total)


@router.get("/analysis/tasks/{task_id}")
def get_analysis_task(task_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    task = db.get(AnalysisTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Analysis task not found")
    results = db.scalars(select(AnalysisResult).where(AnalysisResult.analysis_task_id == task_id)).all()
    return success(
        {
            "id": task.id,
            "taskName": task.task_name,
            "taskType": task.task_type,
            "status": task.status,
            "targetType": task.target_type,
            "targetId": task.target_id,
            "resultCount": len(results),
            "createdAt": task.created_at,
        }
    )


@router.get("/analysis/results")
def list_analysis_results(
    contentId: int | None = None,
    taskType: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(AnalysisResult, AnalysisTask).join(AnalysisTask, AnalysisTask.id == AnalysisResult.analysis_task_id)
    if contentId is not None:
        stmt = stmt.where(AnalysisResult.content_id == contentId)
    if taskType:
        stmt = stmt.where(AnalysisTask.task_type == taskType)
    rows = db.execute(stmt.order_by(AnalysisResult.id.desc())).all()
    return success(
        [
            {
                "id": result.id,
                "analysisTaskId": result.analysis_task_id,
                "contentId": result.content_id,
                "taskType": task.task_type,
                "sentiment": result.sentiment,
                "score": float(result.score) if result.score is not None else None,
                "summaryText": result.summary_text,
                "createdAt": result.created_at,
            }
            for result, task in rows
        ]
    )


@router.get("/analysis/overview")
def overview(db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    content_total = db.scalar(select(func.count()).select_from(ParsedContent)) or 0
    today = datetime.utcnow().date()
    today_new = (
        db.scalar(
            select(func.count())
            .select_from(ParsedContent)
            .where(func.date(ParsedContent.created_at) == today)
        )
        or 0
    )
    dedup_total = db.scalar(select(func.count()).select_from(ParsedContent).where(ParsedContent.dedup_status == 2)) or 0
    task_total = db.scalar(select(func.count()).select_from(CrawlTask)) or 0
    success_total = db.scalar(select(func.count()).select_from(CrawlTask).where(CrawlTask.status == "success")) or 0
    hot_sites_rows = db.execute(
        select(Site.code, func.count(ParsedContent.id).label("cnt"))
        .join(ParsedContent, ParsedContent.site_id == Site.id)
        .group_by(Site.code)
        .order_by(func.count(ParsedContent.id).desc())
        .limit(5)
    ).all()
    return success(
        {
            "contentTotal": content_total,
            "todayNew": today_new,
            "dedupRate": round(dedup_total / content_total, 4) if content_total else 0,
            "crawlSuccessRate": round(success_total / task_total, 4) if task_total else 0,
            "hotSites": [row[0] for row in hot_sites_rows],
            "hotKeywords": [],
        }
    )


@router.get("/analysis/trends")
def trends(
    siteId: int | None = None,
    startDate: str | None = None,
    endDate: str | None = None,
    granularity: str = "day",
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(func.date(ParsedContent.created_at).label("time"), func.count(ParsedContent.id)).group_by(func.date(ParsedContent.created_at)).order_by(func.date(ParsedContent.created_at))
    if siteId is not None:
        stmt = stmt.where(ParsedContent.site_id == siteId)
    if startDate:
        stmt = stmt.where(func.date(ParsedContent.created_at) >= startDate)
    if endDate:
        stmt = stmt.where(func.date(ParsedContent.created_at) <= endDate)
    rows = db.execute(stmt).all()
    return success({"siteId": siteId, "granularity": granularity, "points": [{"time": str(row[0]), "count": row[1]} for row in rows]})


@router.get("/analysis/hot-keywords")
def hot_keywords(db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rows = db.scalars(select(ParsedContent.keywords).where(ParsedContent.keywords.is_not(None))).all()
    counter: dict[str, int] = {}
    for item in rows:
        for keyword in [x.strip() for x in item.split(",") if x.strip()]:
            counter[keyword] = counter.get(keyword, 0) + 1
    result = sorted(counter.items(), key=lambda x: x[1], reverse=True)[:10]
    return success([{"keyword": keyword, "count": count} for keyword, count in result])


@router.get("/analysis/site-quality")
def site_quality(
    siteId: int | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    task_total_stmt = select(func.count()).select_from(CrawlTask)
    success_total_stmt = select(func.count()).select_from(CrawlTask).where(CrawlTask.status == "success")
    content_total_stmt = select(func.count()).select_from(ParsedContent)
    duplicate_total_stmt = select(func.count()).select_from(ParsedContent).where(ParsedContent.dedup_status == 2)
    parse_failed_total_stmt = select(func.count()).select_from(ParsedContent).where(ParsedContent.parse_status == 0)
    if siteId is not None:
        task_total_stmt = task_total_stmt.where(CrawlTask.site_id == siteId)
        success_total_stmt = success_total_stmt.where(CrawlTask.site_id == siteId)
        content_total_stmt = content_total_stmt.where(ParsedContent.site_id == siteId)
        duplicate_total_stmt = duplicate_total_stmt.where(ParsedContent.site_id == siteId)
        parse_failed_total_stmt = parse_failed_total_stmt.where(ParsedContent.site_id == siteId)

    task_total = db.scalar(task_total_stmt) or 0
    success_total = db.scalar(success_total_stmt) or 0
    content_total = db.scalar(content_total_stmt) or 0
    duplicate_total = db.scalar(duplicate_total_stmt) or 0
    parse_failed_total = db.scalar(parse_failed_total_stmt) or 0
    return success(
        {
            "siteId": siteId,
            "successRate": round(success_total / task_total, 4) if task_total else 0,
            "avgResponseMs": None,
            "duplicateRate": round(duplicate_total / content_total, 4) if content_total else 0,
            "parseFailureRate": round(parse_failed_total / content_total, 4) if content_total else 0,
        }
    )
