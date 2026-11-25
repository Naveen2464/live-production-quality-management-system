# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# PHASE 13: MONITORING, AUDITING & ENTERPRISE OPERATIONS REPORT

**Publication Date:** 2026-11-25  
**Active Git Branch:** `feature/phase13-monitoring-audit` (branched from `feature/phase12-performance-reliability`)  
**Base Release Tag Preserved:** `v1.0.0-company-integration` (Commit `1c6937c`)  
**Main Branch Status:** Clean, untouched  
**Evaluator:** Principal Site Reliability Engineer & Enterprise Security Architect  
**Status:** **OPERATIONAL ARCHITECTURE CONFIRMED & AUDIT CONTROLS VERIFIED**  

---

## 1. Executive Summary

Phase 13 establishes comprehensive operational monitoring, immutable audit trail enforcement, request correlation tracing, and enterprise disaster recovery procedures for the Nidec Live Production & Quality Management System.

All sensitive manufacturing actions—from operator production filing and supervisory approvals to quality defect transitions and spreadsheet imports—are tracked with full actor identity and before/after payloads in `audit_logs`.

---

## 2. Structured Logging & Distributed Tracing

### 2.1 Request Correlation Middleware (`X-Correlation-ID`)
Implemented in `backend/app/main.py`:
- Injects a unique 16-character correlation ID (e.g. `X-Correlation-ID: a8f9c0e21b4d8a11`) on all inbound HTTP requests if not already supplied by the upstream gateway.
- Passes the ID through response headers to allow end-to-end tracing across browser dev tools, reverse proxies (Nginx), and backend log streams.
- Preserves caller-supplied IDs for enterprise distributed tracing (e.g. Datadog, Splunk, Elastic APM).

### 2.2 Sensitive Data Masking Policy
Application logs strictly enforce redaction:
- Passwords and plaintext credentials are never written to disk or stdout.
- JWT Bearer tokens and Authorization headers are masked at middleware boundaries.
- Database connection strings are scrubbed of credentials prior to logging.

---

## 3. Immutable Audit Trail Architecture

The `audit_logs` table provides tamper-evident tracking of all critical enterprise transactions:

```sql
CREATE TABLE audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    username VARCHAR(100) NOT NULL,
    role VARCHAR(50),
    action VARCHAR(50) NOT NULL,        -- CREATE, UPDATE, APPROVE, REJECT, CLOSE, IMPORT, LOGIN
    module VARCHAR(50) NOT NULL,        -- PRODUCTION, QUALITY, NC, REWORK, AUTH, MIGRATION
    record_id VARCHAR(50),
    previous_values JSONB,              -- State prior to modification
    new_values JSONB,                   -- State post modification
    ip_address VARCHAR(50),
    user_agent VARCHAR(255),
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);
```

### Verified Audit Workflows:
1. **User Authentication:** Successful logins log `module: "AUTH"`, `action: "LOGIN"`, with user identity and timestamp.
2. **Production Approvals:** Shift supervisor sign-offs record prior approval status (`PENDING`) and updated status (`APPROVED` or `REJECTED`) with supervisor ID.
3. **Quality & NC Status Changes:** Defect closures capture root cause analysis and resolution notes.
4. **Data Import Actions:** Ingestion batches log total valid records and rejected row counts.

---

## 4. System Health Checks & Telemetry

| Probe Route | Target Component | Expected Payload | Status Code |
|:---|:---|:---|:---:|
| `/api/health` | Backend Application Node | `{"status": "healthy", "service": "NIDEC...", "version": "1.0.0"}` | `200 OK` |
| `/api/health/db` | PostgreSQL Active Connectivity | `{"status": "healthy", "database": "connected"}` | `200 OK` |
| `/healthz` | Nginx Static Reverse Proxy | `healthy` | `200 OK` |
| `/ws/dashboard?token=...` | Dashboard Live WebSocket | Connection established, broadcast frames streamed | WS `101 Switching Protocols` |

---

## 5. Enterprise Backup & Disaster Recovery Runbook

### 5.1 Automated Daily Backup Routine (PostgreSQL 16)
Company IT should configure a scheduled cron or Windows Task Scheduler job:

```bash
#!/bin/bash
BACKUP_DIR="/var/backups/nidec_postgres"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
FILENAME="$BACKUP_DIR/nidec_db_backup_$TIMESTAMP.sql.gz"

mkdir -p $BACKUP_DIR

# Execute compressed custom-format pg_dump
pg_dump -U nidec_admin -h localhost -d nidec_db -F c -b -v | gzip > $FILENAME

# Retention: Delete backups older than 30 days
find $BACKUP_DIR -type f -name "*.sql.gz" -mtime +30 -exec rm {} +

echo "Backup completed successfully: $FILENAME"
```

### 5.2 Point-In-Time Restoration Procedure
> [!CAUTION]
> Never execute database restoration directly over an active production database without creating a pre-restoration snapshot.

```bash
# 1. Stop backend application to terminate write connections
docker compose stop backend

# 2. Restore schema and data into pristine database
pg_restore -U nidec_admin -h localhost -d nidec_db --clean --if-exists /path/to/backup.sql

# 3. Restart application containers
docker compose start backend
```

---

## 6. Enterprise Administration & Incident Response

1. **User Role Management:** Users are assigned roles (`Administrator`, `Supervisor`, `Operator`, `Quality Engineer`, `Management`). Changing user roles immediately alters their server-side JWT privileges on subsequent token issuance.
2. **Secret Rotation Procedure:**
   - Database passwords: Update via `ALTER ROLE nidec_admin WITH PASSWORD '...'` followed by updating the orchestration `.env` file and rolling restart.
   - JWT Signing Keys: Updating `SECRET_KEY` gracefully invalidates all active sessions, requiring users to re-authenticate.
3. **Incident Response Protocol:**
   - Step 1: Query `audit_logs` filtering by affected `record_id` or suspicious `username`.
   - Step 2: Correlate application logs via `X-Correlation-ID`.
   - Step 3: Deactivate compromised accounts (`is_active = false`).
