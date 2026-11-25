# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# ENVIRONMENT CONFIGURATION & SECRETS GUIDE

**Version:** 1.0.0-enterprise  
**Classification:** Company Confidential  

---

## 1. Environment Variable Catalog

| Variable Name | Required in Prod? | Default Value | Description |
|:---|:---:|:---|:---|
| `ENVIRONMENT` | **Yes** | `production` | Environment tier: `production`, `staging`, `development`. When `production`, SQLite fallback is strictly prohibited. |
| `SECRET_KEY` | **Yes** | *None* | 64-character cryptographically secure key for signing JWT tokens. Enforces minimum 32 characters in production. |
| `POSTGRES_SERVER` | **Yes** | `localhost` | Hostname or IP of PostgreSQL database server. |
| `POSTGRES_PORT` | **Yes** | `5432` | Port for PostgreSQL. |
| `POSTGRES_DB` | **Yes** | `nidec_db` | Database catalog name. |
| `POSTGRES_USER` | **Yes** | `nidec_admin` | Database administrative account username. |
| `POSTGRES_PASSWORD`| **Yes** | *None* | High-entropy password for database user. Default passwords (`postgres`, `password`) are rejected in production. |
| `BACKEND_CORS_ORIGINS`| **Yes** | `["http://localhost"]`| JSON array of allowed origin URLs. Wildcards (`*`) are prohibited. |
| `USE_SQLITE_FALLBACK`| **Yes** | `False` | Must be `False` in production to prevent data divergence. |
| `ACCESS_TOKEN_EXPIRE_MINUTES`| No | `480` | JWT token lifetime (default 8 hours matching standard shop shift). |

---

## 2. Secrets Management & Generation SOP

### Generating Production Secret Key:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Rotating Production Credentials:
1. Update database password via psql:
   ```sql
   ALTER USER nidec_admin WITH PASSWORD 'new_super_secure_password';
   ```
2. Update `.env` file on backend container host.
3. Perform rolling container restart:
   ```bash
   docker compose restart backend
   ```
4. Verify connection health: `curl -f http://localhost:80/api/health/db`.
