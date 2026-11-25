# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# DOCKER PRODUCTION CONTAINER DEPLOYMENT GUIDE

**Version:** 1.0.0-enterprise  
**Audience:** Company IT Infrastructure & Cloud Operations  

---

## 1. Container Topology

```text
[ WORKSTATIONS ]
       │ HTTP / WebSocket :80
       ▼
┌───────────────────────────────┐
│     nidec_frontend (Nginx)    │
│  - Static Asset Caching       │
│  - Reverse Proxy: /api/*      │
│  - WebSocket Proxy: /ws/*     │
└──────────────┬────────────────┘
               │ Internal Bridge: nidec_network
       ┌───────┴───────┐
       ▼               ▼
┌──────────────┐┌──────────────┐
│nidec_backend ││nidec_postgres│
│  FastAPI     ││PostgreSQL 16 │
│  Python 3.11 ││Alpine        │
│  UID: 10001  ││Named Volume  │
└──────────────┘└──────────────┘
```

---

## 2. Quick-Start Deployment Runbook

```bash
# 1. Enter repository root
cd /opt/nidec

# 2. Configure environment file
cp .env.docker.example .env
# Set strong production secrets in .env

# 3. Build and launch containers in background
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d

# 4. Verify running health status
docker compose ps
```

---

## 3. Maintenance Commands

- **View live backend logs:**
  ```bash
  docker compose logs -f backend
  ```
- **Inspect database health:**
  ```bash
  docker compose exec postgres pg_isready -U nidec_admin -d nidec_db
  ```
- **Restart application without data loss:**
  ```bash
  docker compose restart backend frontend
  ```
