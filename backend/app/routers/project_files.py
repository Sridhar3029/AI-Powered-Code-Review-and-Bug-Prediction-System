import os
import json
import tempfile
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.project import Project
from app.models.project_file import ProjectFile
from app.models.report import Report
from app.models.user import User
from app.schemas.project_file import ProjectFileCreate, ProjectFileUpdate, ProjectFileResponse, FolderAnalysisResult
from app.utils.security import get_current_user
from app.config import settings
from app.services.static_analysis import run_static_analysis
from app.services.language_analyzer import analyze_language
from app.services.feature_extraction import extract_features
from app.services.ml_service import predict_bug_risk
from app.services.codebert_service import analyze_with_codebert
from app.services.codet5_service import generate_suggestions

router = APIRouter(prefix="/projects", tags=["Project Files"])

DEFAULT_IGNORE_CONTENT = """\
# .codereviewignore — AI Code Review System
# Works like .gitignore: add patterns to exclude files/folders from analysis

# Environment & secrets
.env
.env.*
.env.local
.env.development
.env.production
*.pem
*.key

# Dependencies
node_modules/
venv/
.venv/
env/
Lib/
__pycache__/
*.pyc
*.pyo
*.pyd

# Build outputs
dist/
build/
*.egg-info/
*.egg
.eggs/
htmlcov/
.coverage

# Version control
.git/
.hg/
.svn/

# IDE / Editor
.idea/
.vscode/
*.swp
*.swo
.DS_Store

# Lock files & large binaries
package-lock.json
yarn.lock
Pipfile.lock
poetry.lock
*.lock
*.sqlite
*.db

# Logs
*.log
logs/
"""


_EXT_TYPE = {
    "py": "python",
    "js": "javascript", "jsx": "javascript", "ts": "javascript", "tsx": "javascript", "mjs": "javascript", "cjs": "javascript",
    "java": "java",
    "c": "c", "h": "c",
    "cpp": "cpp", "cc": "cpp", "cxx": "cpp", "hpp": "cpp", "hxx": "cpp",
    "html": "html", "htm": "html",
    "css": "css", "scss": "css", "sass": "css",
    "md": "text", "rst": "text", "txt": "text", "json": "text", "yaml": "text", "yml": "text",
}

ANALYZABLE_TYPES = {"python", "javascript", "java", "c", "cpp", "html", "css"}


def _get_file_type(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if filename == ".codereviewignore":
        return "ignore"
    return _EXT_TYPE.get(ext, "text")


def _owned_project(project_id: int, user_id: int, db: Session) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id, Project.owner_id == user_id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/{project_id}/files", response_model=List[ProjectFileResponse])
def list_files(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)
    return db.query(ProjectFile).filter(ProjectFile.project_id == project_id).order_by(ProjectFile.relative_path).all()


@router.post("/{project_id}/upload-folder", response_model=List[ProjectFileResponse])
async def upload_folder(
    project_id: int,
    files: List[UploadFile] = File(...),
    paths: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)
    relative_paths = json.loads(paths)

    if len(files) != len(relative_paths):
        raise HTTPException(status_code=400, detail="Files and paths count mismatch")

    saved = []
    for upload_file, rel_path in zip(files, relative_paths):
        content_bytes = await upload_file.read()
        try:
            content = content_bytes.decode("utf-8", errors="replace")
        except Exception:
            content = ""

        filename = os.path.basename(rel_path)
        file_type = _get_file_type(filename)

        existing = db.query(ProjectFile).filter(
            ProjectFile.project_id == project_id,
            ProjectFile.relative_path == rel_path,
        ).first()

        if existing:
            existing.content = content
            existing.size = len(content_bytes)
            existing.file_type = file_type
            db.commit()
            db.refresh(existing)
            saved.append(existing)
        else:
            pf = ProjectFile(
                project_id=project_id,
                filename=filename,
                relative_path=rel_path,
                content=content,
                file_type=file_type,
                size=len(content_bytes),
            )
            db.add(pf)
            db.flush()
            saved.append(pf)

    db.commit()
    for pf in saved:
        db.refresh(pf)
    return saved


@router.post("/{project_id}/files", response_model=ProjectFileResponse)
def create_file(
    project_id: int,
    payload: ProjectFileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)

    existing = db.query(ProjectFile).filter(
        ProjectFile.project_id == project_id,
        ProjectFile.relative_path == payload.relative_path,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="A file at that path already exists")

    content = payload.content or ""
    file_type = _get_file_type(payload.filename) if payload.file_type == "text" else payload.file_type
    pf = ProjectFile(
        project_id=project_id,
        filename=payload.filename,
        relative_path=payload.relative_path,
        content=content,
        file_type=file_type,
        size=len(content.encode("utf-8")),
    )
    db.add(pf)
    db.commit()
    db.refresh(pf)
    return pf


@router.put("/{project_id}/files/{file_id}", response_model=ProjectFileResponse)
def update_file(
    project_id: int,
    file_id: int,
    payload: ProjectFileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)
    pf = db.query(ProjectFile).filter(
        ProjectFile.id == file_id, ProjectFile.project_id == project_id
    ).first()
    if not pf:
        raise HTTPException(status_code=404, detail="File not found")
    pf.content = payload.content
    pf.size = len(payload.content.encode("utf-8"))
    db.commit()
    db.refresh(pf)
    return pf


@router.delete("/{project_id}/files/{file_id}")
def delete_file(
    project_id: int,
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)
    pf = db.query(ProjectFile).filter(
        ProjectFile.id == file_id, ProjectFile.project_id == project_id
    ).first()
    if not pf:
        raise HTTPException(status_code=404, detail="File not found")
    db.delete(pf)
    db.commit()
    return {"message": "File deleted"}


@router.post("/{project_id}/default-ignore", response_model=ProjectFileResponse)
def create_default_ignore(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)
    existing = db.query(ProjectFile).filter(
        ProjectFile.project_id == project_id,
        ProjectFile.filename == ".codereviewignore",
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail=".codereviewignore already exists")
    pf = ProjectFile(
        project_id=project_id,
        filename=".codereviewignore",
        relative_path=".codereviewignore",
        content=DEFAULT_IGNORE_CONTENT,
        file_type="ignore",
        size=len(DEFAULT_IGNORE_CONTENT.encode("utf-8")),
    )
    db.add(pf)
    db.commit()
    db.refresh(pf)
    return pf


def _run_analysis_for_file(pf: ProjectFile, project_id: int, db: Session) -> Report:
    content = pf.content or ""
    if not content.strip():
        raise ValueError("File is empty")

    upload_base = os.path.join(settings.UPLOAD_DIR, str(project_id))
    file_dir = os.path.join(upload_base, os.path.dirname(pf.relative_path))
    os.makedirs(file_dir, exist_ok=True)
    file_path = os.path.join(upload_base, pf.relative_path)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    file_type = pf.file_type or "text"
    if file_type == "python":
        analysis = run_static_analysis(file_path, content)
    else:
        analysis = analyze_language(content, file_type)

    features = extract_features(analysis, content, language=file_type)

    if file_type == "python":
        bug_risk, bug_probability = predict_bug_risk(features)
    else:
        ast_bugs_tmp = analysis.get("ast_bugs", [])
        high = sum(1 for b in ast_bugs_tmp if b["severity"] == "High")
        med  = sum(1 for b in ast_bugs_tmp if b["severity"] == "Medium")
        sec  = analysis.get("security_issues_count", 0)
        if high >= 3 or sec >= 2:
            bug_risk, bug_probability = "High", round(0.75 + min(high + sec, 4) * 0.05, 2)
        elif high >= 1 or med >= 3 or sec >= 1:
            bug_risk, bug_probability = "Medium", round(0.45 + med * 0.04, 2)
        else:
            bug_risk, bug_probability = "Low", round(0.1 + len(ast_bugs_tmp) * 0.02, 2)
        bug_probability = min(0.99, bug_probability)

    semantic_summary = analyze_with_codebert(content) if file_type == "python" else None
    ast_bugs = analysis.get("ast_bugs", [])
    ai_suggestions = generate_suggestions(
        content,
        ast_bugs=ast_bugs,
        security_issues=analysis["security_issues"],
        pylint_issues=analysis["pylint_issues"],
    )

    existing = db.query(Report).filter(
        Report.project_id == project_id,
        Report.filename == pf.filename,
    ).first()

    field_map = dict(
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

    if existing:
        for k, v in field_map.items():
            setattr(existing, k, v)
        db.commit()
        db.refresh(existing)
        return existing

    report = Report(project_id=project_id, filename=pf.filename, file_path=file_path, **field_map)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.post("/{project_id}/analyze-file/{file_id}")
def analyze_single_file(
    project_id: int,
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)
    pf = db.query(ProjectFile).filter(
        ProjectFile.id == file_id, ProjectFile.project_id == project_id
    ).first()
    if not pf:
        raise HTTPException(status_code=404, detail="File not found")
    if pf.file_type not in ANALYZABLE_TYPES:
        raise HTTPException(status_code=400, detail=f"File type '{pf.file_type}' is not supported for analysis")
    try:
        report = _run_analysis_for_file(pf, project_id, db)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")
    return {
        "report_id": report.id,
        "filename": pf.filename,
        "bug_risk": report.bug_risk,
        "bug_probability": report.bug_probability,
        "pylint_score": report.pylint_score,
        "security_issues_count": report.security_issues_count,
    }


@router.post("/{project_id}/analyze-all", response_model=FolderAnalysisResult)
def analyze_all_files(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _owned_project(project_id, current_user.id, db)

    py_files = db.query(ProjectFile).filter(
        ProjectFile.project_id == project_id,
        ProjectFile.file_type.in_(list(ANALYZABLE_TYPES)),
    ).all()

    if not py_files:
        raise HTTPException(status_code=400, detail="No analyzable files found in this project")

    report_ids, filenames, skipped = [], [], 0
    os.makedirs(os.path.join(settings.UPLOAD_DIR, str(project_id)), exist_ok=True)

    for pf in py_files:
        try:
            report = _run_analysis_for_file(pf, project_id, db)
            report_ids.append(report.id)
            filenames.append(pf.filename)
        except Exception:
            skipped += 1

    return FolderAnalysisResult(
        analyzed=len(report_ids),
        skipped=skipped,
        report_ids=report_ids,
        filenames=filenames,
    )
