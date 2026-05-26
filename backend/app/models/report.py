from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=True)

    lines_of_code = Column(Integer, default=0)
    num_functions = Column(Integer, default=0)
    num_classes = Column(Integer, default=0)
    cyclomatic_complexity = Column(Float, default=0.0)
    maintainability_index = Column(Float, default=0.0)
    nesting_depth = Column(Integer, default=0)

    pylint_score = Column(Float, default=0.0)
    pylint_issues = Column(JSON, default=list)

    bandit_score = Column(Float, default=0.0)
    security_issues = Column(JSON, default=list)
    security_issues_count = Column(Integer, default=0)

    complexity_details = Column(JSON, default=dict)
    halstead_metrics = Column(JSON, default=dict)

    bug_risk = Column(String(20), default="Low")
    bug_probability = Column(Float, default=0.0)

    ast_bugs = Column(JSON, default=list)
    semantic_summary = Column(Text, nullable=True)
    ai_suggestions = Column(JSON, default=list)

    created_at = Column(DateTime, default=datetime.utcnow)

    project = relationship("Project", back_populates="reports")
