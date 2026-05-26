from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict, Any


class ReportResponse(BaseModel):
    id: int
    project_id: int
    filename: str

    lines_of_code: int
    num_functions: int
    num_classes: int
    cyclomatic_complexity: float
    maintainability_index: float
    nesting_depth: int

    pylint_score: float
    pylint_issues: List[Dict[str, Any]]

    bandit_score: float
    security_issues: List[Dict[str, Any]]
    security_issues_count: int

    complexity_details: Dict[str, Any]
    halstead_metrics: Dict[str, Any]

    bug_risk: str
    bug_probability: float

    ast_bugs: List[Dict[str, Any]]
    semantic_summary: Optional[str]
    ai_suggestions: List[str]

    created_at: datetime

    class Config:
        from_attributes = True


class AnalyticsSummary(BaseModel):
    total_projects: int
    total_reports: int
    avg_pylint_score: float
    avg_bug_probability: float
    risk_distribution: Dict[str, int]
    recent_reports: List[Dict[str, Any]]
