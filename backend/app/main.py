from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import create_tables
from app.routers import auth, projects, analysis, reports, project_files

app = FastAPI(
    title="AI-Powered Code Review & Bug Prediction System",
    description="Analyze Python code for bugs, security issues, and get AI-powered suggestions.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(project_files.router)
app.include_router(analysis.router)
app.include_router(reports.router)


@app.on_event("startup")
def on_startup():
    create_tables()
    _migrate_db()


def _migrate_db():
    from app.database import engine
    with engine.connect() as conn:
        try:
            conn.execute(
                __import__("sqlalchemy").text(
                    "ALTER TABLE reports ADD COLUMN IF NOT EXISTS ast_bugs JSON DEFAULT '[]'::json"
                )
            )
            conn.commit()
        except Exception:
            pass


@app.get("/")
def root():
    return {
        "message": "AI-Powered Code Review & Bug Prediction System API",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    return {"status": "ok"}
