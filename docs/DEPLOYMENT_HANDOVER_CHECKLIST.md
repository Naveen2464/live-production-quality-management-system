# DEPLOYMENT HANDOVER CHECKLIST FOR COMPANY IT
## Nidec Live Production & Quality Management System

**Target Environment:** Internal Enterprise Staging & Production Infrastructure  
**Prepared For:** Nidec Corporate IT & Infrastructure Engineering Team  
**Release Version:** `v1.0.0-company-integration`  
**Git Branch:** `feature/company-integration-phase7`  

---

## 1. System Requirements & Infrastructure

| Component | Minimum Specification | Recommended Specification |
|-----------|-----------------------|---------------------------|
| **Operating System** | Ubuntu Linux 22.04 LTS / RHEL 9 | Ubuntu Linux 22.04 LTS |
| **CPU** | 4 Cores (x86_64) | 8 Cores (x86_64) |
| **Memory (RAM)** | 8 GB | 16 GB |
| **Storage** | 50 GB SSD | 100 GB NVMe SSD |
| **Network** | 1 Gbps Ethernet | 1 Gbps LAN (Internal Subnet) |
| **Database** | PostgreSQL 16.x | PostgreSQL 16.x Enterprise |
| **Reverse Proxy** | Nginx 1.22+ with SSL | Nginx 1.24+ with Corporate SSL |

---

## 2. IT Pre-Deployment Checklist

### A. Database Provisioning (PostgreSQL 16)
- [ ] PostgreSQL 16 instance installed and configured on corporate subnet.
- [ ] Application database created: `nidec_production_db`.
- [ ] Application user created with schema write permissions: `nidec_app_user`.
- [ ] Dedicated read-only reporting user created: `nidec_reporting_user`.
- [ ] Grant read-only access on reporting views to `nidec_reporting_user`.
- [ ] Migrations executed sequentially in order:
  - `database/migrations/001_initial_schema.sql`
  - `database/migrations/002_import_history.sql`
  - `database/migrations/003_reporting_views.sql`
  - `database/migrations/004_add_wo_and_serial_numbers.sql`
- [ ] Automated daily pg_dump backup scheduled via cron job (`0 2 * * *`).

### B. Environment & Secrets Management
- [ ] Production `.env` file generated from `.env.example`.
- [ ] `SECRET_KEY` generated using cryptographically secure random string (`openssl rand -hex 32`).
- [ ] Database credentials loaded securely via environment variables or company vault (HashiCorp Vault / AWS Secrets Manager).
- [ ] Plaintext credentials excluded from logs and repository files.
- [ ] `USE_SQLITE_FALLBACK` set to `"false"` in production `.env`.

### C. Backend Application Service (FastAPI)
- [ ] Python 3.11+ runtime installed in virtual environment `/opt/nidec/.venv`.
- [ ] Dependencies installed: `pip install -r backend/requirements.txt`.
- [ ] Systemd service `/etc/systemd/system/nidec-api.service` configured and enabled:
  - User: `nidec`
  - ExecStart: `/opt/nidec/.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 4`
  - Restart: `always`
- [ ] Health check verified: `curl -f http://127.0.0.1:8000/api/v1/health`.

### D. Frontend Web Service (React & Nginx)
- [ ] Static SPA build generated: `cd frontend && npm install && npm run build`.
- [ ] Production static assets deployed to `/var/www/nidec/dist`.
- [ ] Nginx virtual host configured:
  - Static files served at `/var/www/nidec/dist` with `try_files $uri $uri/ /index.html;`.
  - API proxy configured: `location /api/ { proxy_pass http://127.0.0.1:8000; }`.
  - WebSocket proxy configured: `location /ws/ { proxy_pass http://127.0.0.1:8000; proxy_http_version 1.1; proxy_set_header Upgrade $http_upgrade; proxy_set_header Connection "upgrade"; }`.
- [ ] HTTPS enforced on Port 443 with valid corporate SSL certificate.

### E. Power BI Reporting Handover
- [ ] PostgreSQL ODBC Driver installed on Power BI Gateway machine.
- [ ] Power BI Gateway configured with read-only credentials (`nidec_reporting_user`).
- [ ] Scheduled daily dataset refresh configured in Power BI Service.
- [ ] Verified that Fact and Dimension views load without permission errors.

---

## 3. Post-Deployment Verification Steps

1. **API Health:** Check `https://<internal-url>/api/v1/health` $\to$ Returns `{"status": "healthy"}`.
2. **Database Health:** Check `https://<internal-url>/api/v1/health/db` $\to$ Returns `{"database": "connected"}`.
3. **Web UI Access:** Open `https://<internal-url>` in browser $\to$ Login screen renders.
4. **WebSocket Feed:** Open Dashboard $\to$ Confirm WebSocket connection established (green status indicator).
5. **Excel Migration Check:** Test dry-run upload with a sample batch to confirm validation rules.

---

## 4. IT Handover Sign-Off

| Role | Name | Department | Signature / Date |
|------|------|------------|------------------|
| **Lead Developer** | Senior Engineering Team | Systems Development | Signed (2026-11-25) |
| **IT Systems Admin** | _______________________ | Infrastructure & DevOps | ________________ |
| **Database Admin** | _______________________ | Enterprise Data Services | ________________ |
| **Plant Operations** | _______________________ | Production & Quality | ________________ |
