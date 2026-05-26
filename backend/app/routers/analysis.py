import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.project import Project
from app.models.report import Report
from app.models.user import User
from app.schemas.report import ReportResponse
from app.utils.security import get_current_user
from app.config import settings
from app.services.static_analysis import run_static_analysis
from app.services.language_analyzer import analyze_language
from app.services.feature_extraction import extract_features
from app.services.ml_service import predict_bug_risk
from app.services.codebert_service import analyze_with_codebert
from app.services.codet5_service import generate_suggestions
from app.routers.project_files import _get_file_type, ANALYZABLE_TYPES

router = APIRouter(prefix="/analysis", tags=["Analysis"])


@router.post("/upload/{project_id}", response_model=ReportResponse)
def upload_and_analyze(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(
        Project.id == project_id, Project.owner_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    file_type = _get_file_type(file.filename)
    if file_type not in ANALYZABLE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported: .py, .js, .jsx, .ts, .java, .c, .cpp, .html, .css"
        )

    project_upload_dir = os.path.join(settings.UPLOAD_DIR, str(project_id))
    os.makedirs(project_upload_dir, exist_ok=True)
    file_path = os.path.join(project_upload_dir, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        code_content = f.read()

    if file_type == "python":
        analysis = run_static_analysis(file_path, code_content)
    else:
        analysis = analyze_language(code_content, file_type)

    features = extract_features(analysis, code_content, language=file_type)

    if file_type == "python":
        bug_risk, bug_probability = predict_bug_risk(features)
        semantic_summary = analyze_with_codebert(code_content)
    else:
        ast_bugs_tmp = analysis.get("ast_bugs", [])
        high = sum(1 for b in ast_bugs_tmp if b["severity"] == "High")
        med  = sum(1 for b in ast_bugs_tmp if b["severity"] == "Medium")
        sec  = analysis.get("security_issues_count", 0)
        if high >= 3 or sec >= 2:
            bug_risk, bug_probability = "High", round(min(0.99, 0.75 + (high + sec) * 0.05), 2)
        elif high >= 1 or med >= 3 or sec >= 1:
            bug_risk, bug_probability = "Medium", round(min(0.99, 0.45 + med * 0.04), 2)
        else:
            bug_risk, bug_probability = "Low", round(min(0.99, 0.1 + len(ast_bugs_tmp) * 0.02), 2)
        semantic_summary = None

    ast_bugs = analysis.get("ast_bugs", [])
    ai_suggestions = generate_suggestions(
        code_content,
        ast_bugs=ast_bugs,
        security_issues=analysis["security_issues"],
        pylint_issues=analysis["pylint_issues"],
    )

    report = Report(
        project_id=project_id,
        filename=file.filename,
        file_path=file_path,
        lines_of_code=features["lines_of_code"],
        num_functions=features["num_functions"],
        num_classes=features["num_classes"],
        cyclomatic_complexity=features["cyclomatic_complexity"],
        maintainability_index=features["maintainability_index"],
        nesting_depth=features["nesting_depth"],
        pylint_score=analysis["pylint_score"],
        pylint_issues=analysis["pylint_issues"],
        bandit_score=analysis["bandit_score"],
        security_issues=analysis["security_issues"],
        security_issues_count=analysis["security_issues_count"],
        complexity_details=analysis["complexity_details"],
        halstead_metrics=analysis["halstead_metrics"],
        bug_risk=bug_risk,
        bug_probability=bug_probability,
        ast_bugs=ast_bugs,
        semantic_summary=semantic_summary,
        ai_suggestions=ai_suggestions,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
