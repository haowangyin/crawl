from fastapi import APIRouter, Body, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.audit import write_operation_log
from app.core.response import page_result, success
from app.models.analysis import AnalysisTask
from app.models.content import ParsedContent
from app.models.crawl import CrawlJob, CrawlTask
from app.models.site import Site
from app.models.system import LoginLog, OperationLog, SystemConfig
from app.models.user import User


router = APIRouter()


@router.get("/configs")
def list_configs(db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    rows = db.scalars(select(SystemConfig).order_by(SystemConfig.id.desc())).all()
    return success(
        [
            {
                "id": row.id,
                "configKey": row.config_key,
                "configValue": row.config_value,
                "configGroup": row.config_group,
                "remark": row.remark,
            }
            for row in rows
        ]
    )


@router.put("/configs/{config_key}")
def update_config(
    config_key: str,
    request: Request,
    config_value: str = Body(..., embed=True),
    config_group: str | None = Body(None, embed=True),
    remark: str | None = Body(None, embed=True),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
) -> dict:
    config = db.scalar(select(SystemConfig).where(SystemConfig.config_key == config_key))
    if config is None:
        config = SystemConfig(config_key=config_key, config_value=config_value, config_group=config_group, remark=remark)
    else:
        config.config_value = config_value
        config.config_group = config_group
        config.remark = remark
    db.add(config)
    db.flush()
    write_operation_log(
        db=db,
        user=current_user,
        module="system",
        action="update",
        target_type="system_config",
        target_id=config.id,
        request_uri=str(request.url.path),
        request_method=request.method,
        request_ip=request.client.host if request.client else None,
        request_params_json={
            "config_key": config_key,
            "config_value": config_value,
            "config_group": config_group,
            "remark": remark,
        },
    )
    db.commit()
    return success({"configKey": config_key, "configValue": config_value}, message="config updated")


@router.get("/operation-logs")
def list_operation_logs(
    page: int = 1,
    pageSize: int = 20,
    module: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(OperationLog)
    if module:
        stmt = stmt.where(OperationLog.module == module)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(OperationLog.id.desc()).offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [
        {
            "id": row.id,
            "userId": row.user_id,
            "module": row.module,
            "action": row.action,
            "targetType": row.target_type,
            "targetId": row.target_id,
            "resultCode": row.result_code,
            "resultMessage": row.result_message,
            "createdAt": row.created_at,
        }
        for row in rows
    ]
    return page_result(items, page, pageSize, total=total)


@router.get("/login-logs")
def list_login_logs(
    page: int = 1,
    pageSize: int = 20,
    username: str | None = None,
    db: Session = Depends(get_db_session),
    _: User = Depends(get_current_user),
) -> dict:
    stmt = select(LoginLog)
    if username:
        stmt = stmt.where(LoginLog.username.ilike(f"%{username}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(LoginLog.id.desc()).offset((page - 1) * pageSize).limit(pageSize)).all()
    items = [
        {
            "id": row.id,
            "userId": row.user_id,
            "username": row.username,
            "loginIp": row.login_ip,
            "status": row.status,
            "message": row.message,
            "createdAt": row.created_at,
        }
        for row in rows
    ]
    return page_result(items, page, pageSize, total=total)


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db_session), _: User = Depends(get_current_user)) -> dict:
    user_count = db.scalar(select(func.count()).select_from(User)) or 0
    site_count = db.scalar(select(func.count()).select_from(Site)) or 0
    job_count = db.scalar(select(func.count()).select_from(CrawlJob)) or 0
    today_task_count = db.scalar(
        select(func.count()).select_from(CrawlTask).where(func.date(CrawlTask.created_at) == func.current_date())
    ) or 0
    failed_task_count = db.scalar(select(func.count()).select_from(CrawlTask).where(CrawlTask.status == "failed")) or 0
    queue_backlog_count = db.scalar(select(func.count()).select_from(CrawlTask).where(CrawlTask.status.in_(["pending", "running"]))) or 0
    content_count = db.scalar(select(func.count()).select_from(ParsedContent)) or 0
    analysis_task_count = db.scalar(select(func.count()).select_from(AnalysisTask)) or 0
    return success(
        {
            "userCount": user_count,
            "siteCount": site_count,
            "jobCount": job_count,
            "todayTaskCount": today_task_count,
            "failedTaskCount": failed_task_count,
            "queueBacklogCount": queue_backlog_count,
            "contentCount": content_count,
            "analysisTaskCount": analysis_task_count,
        }
    )
