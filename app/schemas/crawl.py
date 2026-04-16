from pydantic import BaseModel


class CrawlJobCreate(BaseModel):
    job_name: str
    job_type: str
    site_id: int
    rule_id: int
    cron_expr: str | None = None
    priority: int = 5


class BatchRetryRequest(BaseModel):
    task_ids: list[int]
