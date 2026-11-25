# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# POSTGRESQL BACKUP, RESTORATION & DISASTER RECOVERY GUIDE

**Version:** 1.0.0-enterprise  
**Database:** PostgreSQL 16  
**Audience:** Database Administrators & Infrastructure Operations  

---

## 1. Backup Strategy & Policies

- **Full Daily Backups:** Automated compressed binary dumps (`pg_dump -F c`).
- **Retention Schedule:**
  - Daily backups retained for 30 days.
  - Weekly snapshots retained for 12 weeks.
  - Monthly archives retained for 7 years (compliance requirement).
- **Storage Location:** Primary local storage backed up off-site to secondary corporate NAS/S3 storage.

---

## 2. Backup Execution

### Standalone / Docker PostgreSQL Backup:
```bash
# Automated cron script
BACKUP_DIR="/var/backups/nidec"
mkdir -p "$BACKUP_DIR"
DATE_STR=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="$BACKUP_DIR/nidec_db_$DATE_STR.dump"

docker compose exec -T postgres pg_dump -U nidec_admin -d nidec_db -F c -b > "$BACKUP_FILE"
echo "Backup successfully created at $BACKUP_FILE"
```

---

## 3. Disaster Recovery & Restoration

> [!WARNING]
> Restoring a database drops and recreates schema objects. Always perform an on-demand snapshot of the existing database before running `pg_restore`.

```bash
# 1. Terminate active application traffic
docker compose stop backend

# 2. Restore from archive dump
docker compose exec -T postgres pg_restore -U nidec_admin -d nidec_db --clean --if-exists < "/path/to/nidec_db_YYYYMMDD.dump"

# 3. Resume backend services
docker compose start backend

# 4. Verify data integrity
curl -f http://localhost:80/api/health/db
```
