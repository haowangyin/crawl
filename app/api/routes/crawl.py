from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.config import get_settings
from app.core.response import page_result, success
from app.models.crawl import CrawlJob, CrawlTask, CrawlTaskLog
from app.models.site import SiteRule
from app.models.user import User
from app.services.crawl_execution import execute_crawl_task
from app.schemas.crawl import BatchRetryRequest, CrawlJobCreate
from app.worker.tasks import execute_task


router = APIRouter()
settings = get_settings()


@router.get("/jobs")
def list_jobs(
    page: int = 1,
    pageSize: int = 20,
    siteId: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(CrawlJob)
    if siteId is not None:
        stmt = stmt.where(CrawlJob.site_id == siteId)
    if status:
        stmt = stmt.where(CrawlJob.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(CrawlJob.id.desc()).offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [{"id": row.id, "jobName": row.job_name, "status": row.status, "siteId": row.site_id, "ruleId": row.rule_id} for row in rows]
    return page_result(items, page, pageSize, total=total)


@router.post("/jobs")
def create_job(
    payload: CrawlJobCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> dict:
    job = CrawlJob(**payload.model_dump(), status="ready", created_by=current_user.id)
    db.add(job)
    db.commit()
    db.refresh(job)
    return success({"id": job.id, **payload.model_dump()}, message="job created")


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    job = db.get(CrawlJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return success({"id": job.id, "jobName": job.job_name, "status": job.status, "siteId": job.site_id, "ruleId": job.rule_id})


@router.put("/jobs/{job_id}")
def update_job(
    job_id: int,
    payload: CrawlJobCreate,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    job = db.get(CrawlJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    for key, value in payload.model_dump().items():
        setattr(job, key, value)
    db.add(job)
    db.commit()
    return success({"id": job_id, **payload.model_dump()}, message="job updated")


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    job = db.get(CrawlJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
    return success({"id": job_id}, message="job deleted")


@router.post("/jobs/{job_id}/run")
def run_job(job_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    job = db.get(CrawlJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    rule = db.get(SiteRule, job.rule_id)
    if rule is None or not rule.list_url:
        raise HTTPException(status_code=400, detail="Rule list_url is required before running a job")
    task = CrawlTask(
        job_id=job.id,
        site_id=job.site_id,
        rule_id=job.rule_id,
        task_no=f"TASK{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{job.id}",
        task_type="list",
        seed_url=rule.list_url,
        status="pending",
        priority=job.priority,
        retry_count=0,
        max_retry_count=3,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    if settings.crawl_run_mode == "sync":
        execute_crawl_task(db, task.id)
        return success({"jobId": job_id, "taskId": task.id, "status": "running_sync"}, message="job submitted")

    execute_task.delay(task.id)
    return success({"jobId": job_id, "taskId": task.id, "status": "queued"}, message="job submitted")


@router.put("/jobs/{job_id}/pause")
def pause_job(job_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    job = db.get(CrawlJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = "paused"
    db.add(job)
    db.commit()
    return success({"jobId": job_id, "status": "paused"})


@router.put("/jobs/{job_id}/resume")
def resume_job(job_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    job = db.get(CrawlJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = "ready"
    db.add(job)
    db.commit()
    return success({"jobId": job_id, "status": "ready"})


@router.get("/tasks")
def list_tasks(
    page: int = 1,
    pageSize: int = 20,
    jobId: int | None = None,
    siteId: int | None = None,
    status: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(CrawlTask)
    if jobId is not None:
        stmt = stmt.where(CrawlTask.job_id == jobId)
    if siteId is not None:
        stmt = stmt.where(CrawlTask.site_id == siteId)
    if status:
        stmt = stmt.where(CrawlTask.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(CrawlTask.id.desc()).offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [{"id": row.id, "taskNo": row.task_no, "jobId": row.job_id, "siteId": row.site_id, "status": row.status} for row in rows]
    return page_result(items, page, pageSize, total=total)


@router.get("/tasks/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    task = db.get(CrawlTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return success({"id": task.id, "taskNo": task.task_no, "status": task.status, "errorMessage": task.error_message})


@router.get("/tasks/{task_id}/logs")
def get_task_logs(task_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rows = db.scalars(select(CrawlTaskLog).where(CrawlTaskLog.task_id == task_id).order_by(CrawlTaskLog.id.asc())).all()
    return success([{"taskId": row.task_id, "logLevel": row.log_level, "message": row.message, "loggedAt": row.logged_at} for row in rows])


@router.post("/tasks/{task_id}/retry")
def retry_task(task_id: int, db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    task = db.get(CrawlTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    task.status = "pending"
    task.retry_count += 1
    db.add(task)
    db.commit()
    if settings.crawl_run_mode == "sync":
        execute_crawl_task(db, task.id)
        return success({"taskId": task_id, "status": "running_sync"}, message="task retry submitted")

    execute_task.delay(task.id)
    return success({"taskId": task_id, "status": "queued"}, message="task retry submitted")


@router.post("/tasks/batch-retry")
def batch_retry_tasks(
    payload: BatchRetryRequest,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    rows = db.scalars(select(CrawlTask).where(CrawlTask.id.in_(payload.task_ids))).all()
    for row in rows:
        row.status = "pending"
        row.retry_count += 1
        db.add(row)
    db.commit()
    if settings.crawl_run_mode == "sync":
        for row in rows:
            execute_crawl_task(db, row.id)
        return success({"taskIds": payload.task_ids, "status": "running_sync"}, message="batch retry submitted")

    for row in rows:
        execute_task.delay(row.id)
    return success({"taskIds": payload.task_ids, "status": "queued"}, message="batch retry submitted")
