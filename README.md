# Medisense (AI-HMS) — Enterprise AI-Augmented Hospital Management System

Medisense is an enterprise hospital management system engineered with modern Next.js frontends, FastAPI asynchronous backends, PostgreSQL 18 relational storage with strict clinical constraint enforcement, and integrated clinical AI pipelines (dense neural network chest radiograph screening, structured LLM triage, hybrid RAG knowledge retrieval, and emergency circuit breakers).

---

## 1. System Requirements & Prerequisites

Ensure the following runtimes and services are available on your system:

| Component | Minimum Version | Verified Production Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Python** | `3.12.0` | `3.12.10` | Backend API, async ORM, AI/ML inference |
| **Node.js** | `20.0.0+` | `v24.18.0` | Frontend Next.js 16 application |
| **npm** | `10.0.0+` | `11.16.0` | Frontend package management |
| **PostgreSQL** | `16.0+` | `18.0` | Relational database (requires `btree_gist`, `pg_trgm`, `uuid-ossp`) |

---

## 2. Dependency Manifest Structure

The project maintains clearly partitioned, authoritative dependency manifests to prevent runtime bloat and ensure zero ambient dependency leakage:

- **[`requirements.txt`](file:///c:/AI_HMS/requirements.txt)**: Core backend runtime dependencies required to boot and run FastAPI, SQLAlchemy asynchronous sessions, authentication, data validation, and core LLM triage integrations (`fastapi`, `uvicorn`, `sqlalchemy`, `asyncpg`, `google-genai`, `pyjwt`, `bcrypt`, `pydantic`, `httpx`, `anyio`).
- **[`requirements-ml.txt`](file:///c:/AI_HMS/requirements-ml.txt)**: Model-serving and clinical AI dependencies (`torch`, `torchvision`, `scikit-learn`, `xgboost`, `shap`, `scipy`, `pandas`, `numpy`, `pillow`).
- **[`requirements-dev.txt`](file:///c:/AI_HMS/requirements-dev.txt)**: Complete development, testing, and linting environment. References both `requirements.txt` and `requirements-ml.txt`, plus `pytest`, `pytest-asyncio`, and `pytest-playwright`.
- **[`requirements.lock`](file:///c:/AI_HMS/requirements.lock)**: Fully resolved, pinned transitive dependency lockfile capturing exact wheel versions and platform bindings.
- **[`frontend/package.json`](file:///c:/AI_HMS/frontend/package.json)** & **[`frontend/package-lock.json`](file:///c:/AI_HMS/frontend/package-lock.json)**: Authoritative frontend manifest and lockfile locking Next.js 16.4.6, React 19, Lucide, Tailwind CSS, and Radix UI primitives.

---

## 3. Clean-Environment Setup Guide

### A. Backend Setup

1. **Clone the repository and navigate to root**:
   ```bash
   git clone <repository-url>
   cd AI_HMS
   ```

2. **Create and activate a clean virtual environment**:
   ```bash
   # Windows PowerShell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   # For production backend runtime only:
   pip install -r requirements.txt

   # For backend runtime with AI/ML model inference:
   pip install -r requirements.txt -r requirements-ml.txt

   # For development and executing the full test suite:
   pip install -r requirements-dev.txt

   # For exact bit-for-bit reproduction of all transitive dependencies:
   pip install -r requirements.lock
   ```

4. **Verify import integrity**:
   ```bash
   python -c "import fastapi, sqlalchemy, asyncpg, google.genai, jwt, bcrypt, pydantic, httpx, xgboost, shap, torch, torchvision; print('All core modules imported successfully')"
   ```

### B. Database Setup & Migrations

1. Ensure PostgreSQL 18 is running and initialize the database:
   ```sql
   CREATE DATABASE ai_hms;
   ```

2. Configure environment variables in your deployment environment (e.g., `.env` or system environment):
   ```ini
   DATABASE_URL=postgresql+asyncpg://postgres:<password>@localhost:5432/ai_hms
   SYNC_DATABASE_URL=postgresql://postgres:<password>@localhost:5432/ai_hms
   JWT_SECRET_KEY=<generate_secure_random_32_bytes_key>
   ```

3. Apply database migrations sequentially (from `database/migrations/V001` through `database/migrations/V040`):
   ```bash
   # Linux / macOS / Bash
   for file in $(ls database/migrations/*.sql | sort -V); do
     psql -h localhost -U postgres -d ai_hms -f "$file"
   done

   # Windows PowerShell
   Get-ChildItem -Path database\migrations\*.sql | Sort-Object Name | ForEach-Object {
     psql -h localhost -U postgres -d ai_hms -f $_.FullName
   }
   ```

### C. Frontend Setup

1. Navigate to the `frontend/` directory:
   ```bash
   cd frontend
   ```

2. Perform a reproducible clean installation from the lockfile:
   ```bash
   npm ci
   ```

3. Build the Next.js production bundle:
   ```bash
   npm run build
   ```

---

## 4. Running the Application

### Development Mode
- **Backend API**:
  ```bash
  uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
  ```
  API Documentation will be available at `http://localhost:8000/docs`.

- **Frontend Client**:
  ```bash
  cd frontend
  npm run dev
  ```
  Access the web application at `http://localhost:3000`.

---

## 5. Testing & Verification

All automated tests are maintained under [`tests/`](file:///c:/AI_HMS/tests/).

1. **Verify Pytest Collection** (verifies zero import or syntax errors across all test modules):
   ```bash
   pytest tests/ --collect-only -q
   ```

2. **Run Backend Unit & Integration Tests (Non-E2E)**:
   ```bash
   pytest tests/ -v -m "not e2e"
   ```

3. **Run Specific Test Suites**:
   - Appointment Exclusion & Interval Overlap (`APPT-002`):
     ```bash
     pytest tests/test_appointment_exclusion_constraint.py -v
     ```
   - Distributed Emergency Locks & Circuit Breakers (`CLIN-001`):
     ```bash
     pytest tests/test_emergency_escalation_persistence.py -v
     ```
   - Percentage Leakage Validator (`CLIN-002`):
     ```bash
     pytest tests/test_percentage_leakage_validator.py -v
     ```
   - Model Reliability & Fail-Closed Checks (`DL-001`):
     ```bash
     pytest tests/test_dl_chest_xray_remediation.py -v
     ```
   - RAG Knowledge Base & Retrieval Consistency (`RAG-001`):
     ```bash
     pytest tests/test_hybrid_rag_remediation.py -v
     ```

---

## 6. Continuous Integration (CI)

Automated testing is configured via GitHub Actions in [`.github/workflows/ci.yml`](file:///.github/workflows/ci.yml):
- Boots an isolated PostgreSQL service container.
- Installs Python 3.12 dependencies from `requirements-dev.txt`.
- Verifies package importability.
- Runs `pytest --collect-only`.
- Executes database schema migrations.
- Executes the non-E2E backend test suite.
- Performs clean `npm ci` and compiles the Next.js frontend production bundle.

