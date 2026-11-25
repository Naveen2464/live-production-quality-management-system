# ADMINISTRATOR & SECURITY GUIDE
## Nidec Live Production & Quality Management System

---

## 1. Role-Based Access Control (RBAC) Matrix

| System Action | Operator | Supervisor | Quality Engineer | Plant Management | Administrator |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Create Production Entry** | **Allowed** | **Allowed** | Denied | Denied | **Allowed** |
| **Approve / Reject Production Run** | Denied | **Allowed** | Denied | Denied | **Allowed** |
| **Log Defect / Observation** | **Allowed** | **Allowed** | **Allowed** | Denied | **Allowed** |
| **Update NC Root Cause & CAPA** | Denied | Denied | **Allowed** | Denied | **Allowed** |
| **Close NC Ticket** | Denied | Denied | **Allowed** | Denied | **Allowed** |
| **View Floor & Analytical Dashboards** | Allowed | Allowed | Allowed | **Full Access**| **Full Access** |
| **Import / Migrate Excel Workbooks** | Denied | Denied | Denied | Denied | **Allowed** |
| **Inspect Immutable Audit Logs** | Denied | Denied | Denied | Allowed | **Allowed** |

---

## 2. Password & Credential Security Policy

- **Hashing Standard**: Industry-standard **native bcrypt** algorithm with salt factor 12. Plaintext passwords are never stored or logged.
- **Reporting Isolation**: Power BI connects strictly using `nidec_reporting_user`, which has `SELECT` permission on reporting views and zero permissions on transactional tables or password hashes.
- **Environment Isolation**: Database passwords must be supplied via environment variables (`POSTGRES_PASSWORD`, `NIDEC_REPORTING_PASSWORD`) and never committed to source control.
- **Credential Rotation**: Standard corporate 90-day rotation cadence via `ALTER ROLE nidec_reporting_user WITH PASSWORD '...';`.

---

## 3. Database Backup & Disaster Recovery

### Automated Daily Dump Script
```bash
# Execute nightly PostgreSQL backup
pg_dump -U postgres -h localhost -d nidec_production_db -F c -b -v -f "/backup/nidec_backup_$(date +\%Y\%m\%d).dump"
```

### Recovery from Backup
```bash
pg_restore -U postgres -h localhost -d nidec_production_db -v "/backup/nidec_backup_YYYYMMDD.dump"
```
