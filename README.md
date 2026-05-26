# AI-Powered Code Review & Bug Prediction System

A full-stack web application that performs **multi-language static analysis**, **ML-based bug risk prediction**, and **AI-generated code improvement suggestions** — with detailed reasons and actionable fixes for every detected issue.

![Tech Stack](https://img.shields.io/badge/Backend-FastAPI-009688?style=flat-square&logo=fastapi)
![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vite-61DAFB?style=flat-square&logo=react)
![Database](https://img.shields.io/badge/Database-PostgreSQL-336791?style=flat-square&logo=postgresql)
![Languages](https://img.shields.io/badge/Languages-7%20supported-blueviolet?style=flat-square)

---

## Supported Languages

| Language | Extensions | Analysis Engine |
|---|---|---|
| **Python** | `.py` | Pylint + Bandit + Radon + AST analyzer |
| **JavaScript / React** | `.js` `.jsx` `.ts` `.tsx` `.mjs` | Regex rule engine (15+ rules) |
| **Java** | `.java` | Regex rule engine (11+ rules) |
| **C** | `.c` `.h` | Regex rule engine (10+ rules) |
| **C++** | `.cpp` `.cc` `.hpp` `.hxx` | Regex rule engine (C rules + 4 extra) |
| **HTML** | `.html` `.htm` | Regex rule engine (10+ rules) |
| **CSS** | `.css` `.scss` `.sass` | Regex rule engine (7+ rules) |

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18 + Vite + Tailwind CSS + Recharts |
| **Backend** | FastAPI + Python 3.13 |
| **Database** | PostgreSQL 18 + SQLAlchemy ORM |
| **Auth** | JWT (JSON Web Tokens) + bcrypt |
| **Static Analysis (Python)** | Pylint · Bandit · Radon |
| **Static Analysis (Other)** | Custom regex rule engine (`language_analyzer.py`) |
| **AST Bug Detection** | Python `ast` module (`ast_analyzer.py`) |
| **Bug Prediction** | Random Forest (scikit-learn) |
| **Semantic Analysis** | CodeBERT (`microsoft/codebert-base`) |
| **AI Suggestions** | CodeT5 (`Salesforce/codet5-base`) |
| **PDF Reports** | ReportLab |

---

## Features

- **Multi-Language Support** — Analyze Python, JavaScript/JSX, Java, C, C++, HTML, and CSS in one system
- **User Authentication** — Register, Login, JWT-protected routes
- **Project Management** — Create projects, upload entire folders with `.codereviewignore` support
- **Folder Upload** — Drag-and-drop folder upload with automatic file type detection
- **In-Browser Code Editor** — View and edit uploaded files directly in the UI
- **Static Analysis** — Language-aware checks: buffer overflows, XSS, SQL injection, weak crypto, and 50+ more rules
- **AST Bug Detection** — Python AST-based checks with reason + fix per finding
- **Bug Risk Prediction** — Random Forest predicts **Low / Medium / High** risk
- **Semantic Analysis** — CodeBERT detects hidden patterns in Python code
- **AI Suggestions** — CodeT5 generates targeted recommendations based on actual findings
- **Expandable Finding Cards** — Every issue shows its **reason** (why it's a problem) and **fix** (how to resolve it)
- **Analytics Dashboard** — Charts for bug trends, risk distribution, language breakdown, and scores
- **PDF Reports** — Downloadable full analysis reports per file

---

## Project Structure

```
AI-Powered Code Review and Bug Prediction System/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app + startup DB migration
│   │   ├── config.py                # Settings & env vars
│   │   ├── database.py              # SQLAlchemy engine & session
│   │   ├── models/                  # SQLAlchemy ORM models
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   ├── project_file.py
│   │   │   └── report.py            # Includes ast_bugs JSON column
│   │   ├── schemas/                 # Pydantic request/response schemas
│   │   ├── routers/
│   │   │   ├── auth.py
│   │   │   ├── projects.py
│   │   │   ├── project_files.py     # File upload, analysis dispatch, folder upload
│   │   │   ├── analysis.py          # Single-file upload & analyze endpoint
│   │   │   └── reports.py
│   │   ├── services/
│   │   │   ├── static_analysis.py   # Python: Pylint + Bandit + Radon
│   │   │   ├── language_analyzer.py # Multi-language regex rule engine
│   │   │   ├── ast_analyzer.py      # Python AST-based bug detection
│   │   │   ├── issue_advisor.py     # Maps findings → reason + fix
│   │   │   ├── feature_extraction.py# Universal feature extraction
│   │   │   ├── ml_service.py        # Random Forest prediction
│   │   │   ├── codebert_service.py  # CodeBERT semantic analysis
│   │   │   └── codet5_service.py    # CodeT5 AI suggestions
│   │   └── utils/
│   │       └── security.py          # JWT helpers
│   ├── ml_models/
│   │   ├── train_model.py           # Random Forest training script
│   │   └── bug_predictor.pkl        # Pre-trained model (~170KB)
│   ├── requirements.txt
│   ├── requirements-ai.txt          # Optional: PyTorch, transformers, sentencepiece
│   ├── .env.example
│   └── run.py
└── frontend/
    ├── src/
    │   ├── api/                     # Axios API client
    │   ├── context/                 # Auth context
    │   ├── components/              # Shared UI components
    │   └── pages/
    │       ├── Dashboard.jsx
    │       ├── ProjectDetail.jsx    # File tree, editor, analyze-all
    │       ├── ReportDetail.jsx     # Bug cards with reason + fix panels
    │       ├── Upload.jsx           # Single-file upload & quick analysis
    │       └── Analytics.jsx
    ├── package.json
    └── vite.config.js
```

---

## Setup Instructions

### Prerequisites

- Python **3.10+** (tested on 3.13)
- Node.js **18+**
- PostgreSQL **14+**
- Git

---

### Step 1 — Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-code-review-system.git
cd "ai-code-review-system"
```

---

### Step 2 — Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

# Install core dependencies
pip install -r requirements.txt

# Optional: install AI models (CodeBERT + CodeT5)
# Requires ~4GB RAM and downloads ~1.4GB from HuggingFace
pip install -r requirements-ai.txt
```

---

### Step 3 — Configure Environment Variables

```bash
cp .env.example .env
```

Edit `backend/.env`:

```env
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/code_review_db
SECRET_KEY=your-very-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
UPLOAD_DIR=uploads
ML_MODEL_PATH=ml_models/bug_predictor.pkl
```

> **Never commit your real `.env` file.** Only `.env.example` is tracked by git.

---

### Step 4 — Create PostgreSQL Database

```sql
CREATE DATABASE code_review_db;
```

The application automatically creates all tables on first startup (no Alembic migration needed).

---

### Step 5 — Train the ML Model (optional — pre-trained model included)

The repository includes a pre-trained `bug_predictor.pkl`. If you want to retrain:

```bash
cd backend
python ml_models/train_model.py
```

---

### Step 6 — Run the Backend

```bash
cd backend
python run.py
```

| URL | Description |
|---|---|
| `http://localhost:8000` | Backend API |
| `http://localhost:8000/docs` | Interactive Swagger UI |

---

### Step 7 — Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at: **`http://localhost:5173`**

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/auth/register` | Register new user |
| `POST` | `/auth/token` | Login — returns JWT |
| `GET` | `/projects/` | List all projects |
| `POST` | `/projects/` | Create new project |
| `GET` | `/projects/{id}/files` | List files in project |
| `POST` | `/projects/{id}/upload-folder` | Upload entire folder |
| `POST` | `/projects/{id}/analyze-file/{file_id}` | Analyze a single file |
| `POST` | `/projects/{id}/analyze-all` | Analyze all files in project |
| `POST` | `/analysis/upload/{project_id}` | Quick single-file upload & analyze |
| `GET` | `/reports/` | List all reports |
| `GET` | `/reports/{id}` | Get full report detail |
| `GET` | `/reports/{id}/download` | Download PDF report |
| `GET` | `/analytics/summary` | Dashboard analytics data |

---

## Security Rules Detected (Sample)

| Language | Rule | Severity |
|---|---|---|
| JS | `eval()` — code injection | High |
| JS | `innerHTML` assignment — XSS | High |
| JS | Hardcoded secrets/tokens | High |
| JS | `dangerouslySetInnerHTML` (React) | High |
| Java | SQL string concatenation — injection | High |
| Java | `ObjectInputStream` — unsafe deserialization | High |
| Java | MD5 / SHA-1 — weak hash algorithm | High |
| C | `gets()` — buffer overflow (banned in C11) | High |
| C | `strcpy` / `strcat` / `sprintf` — buffer overflow | High |
| C | `printf(userInput)` — format string attack | High |
| C++ | `new` without `delete` — memory leak | High |
| HTML | Inline event handlers — XSS / CSP violation | High |
| HTML | Missing SRI on external `<script>` | High |
| CSS | `!important` overuse | Medium |
| Python | `eval` / `exec` / `os.system` | High |
| Python | Hardcoded passwords / secrets | High |
| Python | Pickle deserialization | High |

---

## Notes

- **AI models** (CodeBERT, CodeT5) are downloaded from HuggingFace on first use (~500MB + ~900MB). Graceful fallbacks exist if they are not installed.
- **Uploads** (`backend/uploads/`) are excluded from git — they contain user-submitted source files.
- **PostgreSQL** is required. SQLite is not supported due to JSON column usage.
- The system works fully **without the AI models** — static analysis, ML prediction, and rule-based suggestions all run offline with no internet required.
# AI-Powered-Code-Review-and-Bug-Prediction-System
# AI-Powered-Code-Review-and-Bug-Prediction-System
# AI-Powered-Code-Review-and-Bug-Prediction-System
# AI-Powered-Code-Review-and-Bug-Prediction-System
# AI-Powered-Code-Review-and-Bug-Prediction-System
