from pydantic import BaseModel


class ContentTagCreate(BaseModel):
    tag_name: str
    tag_type: str = "manual"
