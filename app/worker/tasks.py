from app.db.session import SessionLocal
from app.services.crawl_execution import execute_crawl_task
from app.worker.celery_app import celery_app


@celery_app.task(name="crawl.execute_task")
def execute_task(task_id: int) -> dict:
    db = SessionLocal()
    try:
        execute_crawl_task(db, task_id)
        return {"taskId": task_id, "status": "done"}
    finally:
        db.close()
