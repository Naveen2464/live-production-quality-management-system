# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# DATABASE MIGRATIONS & SCHEMA EVOLUTION GUIDE

**Version:** 1.0.0-enterprise  
**Database Engine:** PostgreSQL 16  
**Catalog:** `database/migrations/`  

---

## 1. Migration Sequence & Inventory

All migrations are designed to be strictly backward-compatible and non-destructive:

| Script File | Migration Name | Applied In | Description |
|:---|:---|:---:|:---|
| `001_initial_schema.sql` | Base Master Tables & Core Entities | Phase 1 | Creates `roles`, `users`, `machines`, `customers`, `frames`, `shifts`, `production_records`, `quality_records`, `nc_records`, `rework_records`, and `audit_logs`. |
| `002_import_history.sql` | Excel Migration Ledger | Phase 4 | Creates `import_history` and `import_errors` tables for spreadsheet auditability. |
| `003_reporting_views.sql` | Star Schema Analytical Views | Phase 6 | Creates 8 dimension views (`vw_dim_*`) and 3 fact views (`vw_fact_*`), provisions read-only `nidec_reporting_user`. |
| `004_add_wo_and_serial_numbers.sql` | Work Order & Motor Serial Integration | Phase 7 | Non-destructively adds `wo_number` and `motor_serial_number` to `production_records` and updates `vw_fact_production`. |
| `005_add_composite_production_index.sql` | Production Deduplication Performance Index | Phase 8 | Creates composite index `idx_prod_dup_check` on `(machine_id, date, shift_id, motor_serial_number)`. |

---

## 2. Applying Migrations

### In Docker Deployments:
The `docker-compose.yml` mounts `database/migrations` to `/docker-entrypoint-initdb.d:ro`. PostgreSQL executes scripts sequentially (`001` through `005`) on first container startup.

### In Native PostgreSQL Deployments:
```bash
psql -U nidec_admin -d nidec_db -f database/migrations/001_initial_schema.sql
psql -U nidec_admin -d nidec_db -f database/migrations/002_import_history.sql
psql -U nidec_admin -d nidec_db -f database/migrations/003_reporting_views.sql
psql -U nidec_admin -d nidec_db -f database/migrations/004_add_wo_and_serial_numbers.sql
psql -U nidec_admin -d nidec_db -f database/migrations/005_add_composite_production_index.sql
```
