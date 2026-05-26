from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
import tempfile
import os
from app.database import get_db
from app.models.report import Report
from app.models.project import Project
from app.models.user import User
from app.schemas.report import ReportResponse, AnalyticsSummary
from app.utils.security import get_current_user
from app.services.report_service import generate_pdf_report

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/", response_model=List[ReportResponse])
def list_reports(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_project_ids = [
        p.id for p in db.query(Project).filter(Project.owner_id == current_user.id).all()
    ]
    query = db.query(Report).filter(Report.project_id.in_(user_project_ids))
    if project_id:
        query = query.filter(Report.project_id == project_id)
    return query.order_by(Report.created_at.desc()).all()


@router.get("/analytics/summary", response_model=AnalyticsSummary)
def analytics_summary(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_project_ids = [
        p.id for p in db.query(Project).filter(Project.owner_id == current_user.id).all()
    ]

    if project_id:
        if project_id not in user_project_ids:
            raise HTTPException(status_code=403, detail="Access denied")
        report_project_ids = [project_id]
        total_projects = 1
    else:
        report_project_ids = user_project_ids
        total_projects = len(user_project_ids)

    reports = db.query(Report).filter(Report.project_id.in_(report_project_ids)).all()
    total_reports = len(reports)
    avg_pylint = round(sum(r.pylint_score for r in reports) / max(total_reports, 1), 2)
    avg_bug_prob = round(sum(r.bug_probability for r in reports) / max(total_reports, 1), 2)

    risk_dist = {"Low": 0, "Medium": 0, "High": 0}
    for r in reports:
        risk_dist[r.bug_risk] = risk_dist.get(r.bug_risk, 0) + 1

    recent = []
    for r in sorted(reports, key=lambda x: x.created_at, reverse=True)[:5]:
        recent.append({
            "id": r.id,
            "filename": r.filename,
            "bug_risk": r.bug_risk,
            "pylint_score": r.pylint_score,
            "created_at": r.created_at.isoformat(),
        })

    return AnalyticsSummary(
        total_projects=total_projects,
        total_reports=total_reports,
        avg_pylint_score=avg_pylint,
        avg_bug_probability=avg_bug_prob,
        risk_distribution=risk_dist,
        recent_reports=recent,
    )


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_project_ids = [
        p.id for p in db.query(Project).filter(Project.owner_id == current_user.id).all()
    ]
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.project_id.in_(user_project_ids)
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_project_ids = [
        p.id for p in db.query(Project).filter(Project.owner_id == current_user.id).all()
    ]
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.project_id.in_(user_project_ids)
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    pdf_path = generate_pdf_report(report)
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"report_{report.filename}_{report.id}.pdf",
    )


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    user_project_ids = [
        p.id for p in db.query(Project).filter(Project.owner_id == current_user.id).all()
    ]
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.project_id.in_(user_project_ids)
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    db.delete(report)
    db.commit()
    return {"message": "Report deleted"}
