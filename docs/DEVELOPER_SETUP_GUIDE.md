# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# DEVELOPER SETUP & ONBOARDING GUIDE

**Version:** 1.0.0-enterprise  
**Audience:** Full-Stack Engineers & QA Automation Engineers  

---

## 1. Local Workspace Initialization

### Prerequisites:
- Python 3.11+ (Windows / macOS / Linux)
- Node.js 20+ & npm 10+
- Git 2.40+

### Clone & Branching Model:
```bash
git clone <repository-url> nidec
cd nidec
# Always branch from approved release tags:
git checkout -b feature/your-feature-name feature/phase14-final-enterprise-release
```

---

## 2. Backend Local Setup (with SQLite Fallback)

1. **Create and activate virtual environment:**
   ```powershell
   # Windows PowerShell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r backend/requirements.txt
   ```
3. **Configure development environment:**
   Create `.env` from template:
   ```env
   ENVIRONMENT=development
   SECRET_KEY=dev_secret_key_for_local_debugging_min32chars!
   USE_SQLITE_FALLBACK=True
   SQLITE_DB_PATH=sqlite:///./nidec_local.db
   ```
4. **Run development server:**
   ```powershell
   $env:PYTHONPATH="backend"
   uvicorn app.main:app --reload --port 8000
   ```
   Interactive Swagger docs will be accessible at: `http://localhost:8000/docs`.

---

## 3. Frontend Local Setup

1. **Install Node modules:**
   ```bash
   cd frontend
   npm install
   ```
2. **Start Vite development server:**
   ```bash
   npm run dev
   ```
   Vite UI will open at: `http://localhost:5173`.
   Vite proxies API calls to `http://localhost:8000` automatically.

---

## 4. Running Test Suites & Code Verification

```powershell
# Run full backend test suite (74 tests)
.\.venv\Scripts\pytest backend/tests/ -v

# Run targeted security suite
.\.venv\Scripts\pytest backend/tests/test_phase8_security.py -v

# Run UAT suite
.\.venv\Scripts\pytest backend/tests/test_phase11_uat.py -v

# Run Frontend production build
cd frontend
npm run build
```
