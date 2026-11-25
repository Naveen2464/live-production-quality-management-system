# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# SYSTEM INSTALLATION & DEPLOYMENT GUIDE

**Version:** 1.0.0-enterprise  
**Audience:** Company IT Administrators, DevOps Engineers, and Infrastructure Leads  

---

## 1. System Requirements

### Hardware Requirements:
- **CPU:** 4 physical cores minimum (8 cores recommended for concurrent shop-floor usage).
- **RAM:** 16 GB minimum (32 GB recommended for Docker + PostgreSQL host).
- **Storage:** 100 GB SSD storage minimum with RAID-1 redundancy.
- **Network:** 1 Gbps local corporate network; low-latency Ethernet to test benches.

### Software Requirements:
- **Operating System:** Linux (Ubuntu 22.04 LTS / RHEL 9) or Windows Server 2022.
- **Database:** PostgreSQL 16 (or Docker Compose containerized PostgreSQL).
- **Runtimes (Native installation):** Python 3.11+, Node.js 20 LTS.
- **Runtimes (Containerized installation):** Docker Engine $\ge 24.0$, Docker Compose $\ge v2.20$.
- **Analytics:** Microsoft Power BI Desktop 2024 (Windows workstations).

---

## 2. Containerized Deployment (Recommended)

1. Clone repository to deployment directory:
   ```bash
   git clone <repo-url> /opt/nidec
   cd /opt/nidec
   ```
2. Initialize production environment file:
   ```bash
   cp .env.docker.example .env
   ```
3. Generate and insert secure credentials:
   ```bash
   # Generate 64-char hex key for SECRET_KEY
   openssl rand -hex 32
   ```
   Edit `.env` and set:
   - `POSTGRES_PASSWORD=<strong-random-password>`
   - `SECRET_KEY=<generated-64-char-hex>`
   - `ENVIRONMENT=production`
   - `USE_SQLITE_FALLBACK=False`
4. Launch orchestration:
   ```bash
   docker compose up --build -d
   ```
5. Confirm service health:
   ```bash
   docker compose ps
   # Frontend: http://<server-ip>:80
   # Backend Health: http://<server-ip>:80/api/health
   ```

---

## 3. Native Manual Deployment (Alternative)

### Database Provisioning:
```bash
sudo -u postgres psql
CREATE DATABASE nidec_db;
CREATE USER nidec_admin WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE nidec_db TO nidec_admin;
\c nidec_db
\i database/migrations/001_initial_schema.sql
\i database/migrations/002_import_history.sql
\i database/migrations/003_reporting_views.sql
\i database/migrations/004_add_wo_and_serial_numbers.sql
\i database/migrations/005_add_composite_production_index.sql
```

### Backend Setup:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .\.venv\Scripts\Activate.ps1
pip install -r backend/requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Frontend Setup:
```bash
cd frontend
npm ci
npm run build
# Serve dist/ via Nginx or standard reverse proxy
```
