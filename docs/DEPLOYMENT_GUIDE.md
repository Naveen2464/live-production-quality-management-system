# PRODUCTION DEPLOYMENT & OPERATIONS GUIDE
## Nidec Live Production & Quality Management System

---

## 1. Production Architecture (Docker & Nginx)

In corporate production, the application is deployed on an internal Linux server via Docker Compose:

```
[ Web Browser Client ]
          │ HTTPS (Port 443)
          ▼
    [ Nginx Reverse Proxy ]
     ├── /api/ & /ws/ ──> [ FastAPI Application Server: Uvicorn ]
     └── / ─────────────> [ Static React SPA Build Files ]
                                   │
                                   ▼
                      [ PostgreSQL 16 Database ]
```

---

## 2. Docker Compose Configuration (`docker-compose.yml`)

```yaml
version: '3.8'

services:
  db:
    image: postgres:16-alpine
    container_name: nidec_db
    restart: always
    environment:
      POSTGRES_DB: nidec_production_db
      POSTGRES_USER: nidec_app_user
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./database/migrations:/docker-entrypoint-initdb.d
    networks:
      - nidec_internal

  backend:
    build:
      context: .
      dockerfile: docker/backend.Dockerfile
    container_name: nidec_api
    restart: always
    environment:
      DATABASE_URL: postgresql://nidec_app_user@db:5432/nidec_production_db
      USE_SQLITE_FALLBACK: "false"
    depends_on:
      - db
    networks:
      - nidec_internal

  frontend:
    build:
      context: .
      dockerfile: docker/frontend.Dockerfile
    container_name: nidec_web
    restart: always
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - backend
    networks:
      - nidec_internal

networks:
  nidec_internal:
    driver: bridge

volumes:
  pgdata:
```

---

## 3. Production Deployment Commands

```bash
# 1. Pull repository on staging/production server
git clone <corporate_repo_url> /opt/nidec
cd /opt/nidec

# 2. Configure production secrets
export DB_PASSWORD=$(cat /etc/secrets/nidec_db_pass)
export NIDEC_REPORTING_PASSWORD=$(cat /etc/secrets/nidec_reporting_pass)

# 3. Build and launch containers
docker-compose up -d --build

# 4. Apply reporting views
docker-compose exec backend python database/scripts/create_reporting_views.py
```
