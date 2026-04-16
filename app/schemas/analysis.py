from pydantic import BaseModel


class AnalysisTaskCreate(BaseModel):
    task_type: str
    target_type: str
    target_ids: list[int]
