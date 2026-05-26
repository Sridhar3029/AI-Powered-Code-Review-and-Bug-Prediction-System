from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class ProjectFileCreate(BaseModel):
    filename: str
    relative_path: str
    content: Optional[str] = ""
    file_type: Optional[str] = "text"


class ProjectFileUpdate(BaseModel):
    content: str


class ProjectFileResponse(BaseModel):
    id: int
    project_id: int
    filename: str
    relative_path: str
    content: Optional[str]
    file_type: str
    size: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FolderAnalysisResult(BaseModel):
    analyzed: int
    skipped: int
    report_ids: List[int]
    filenames: List[str]
