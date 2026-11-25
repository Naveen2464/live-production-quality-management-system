# NIDEC LIVE PRODUCTION & QUALITY MANAGEMENT SYSTEM
# SYSTEM TROUBLESHOOTING & INCIDENT RESOLUTION GUIDE

**Version:** 1.0.0-enterprise  
**Audience:** IT Support, System Administrators & DevOps Engineers  

---

## 1. Common Diagnostics & Solutions

| Symptom | Probable Cause | Diagnostic Command / Resolution |
|:---|:---|:---|
| **API returns 401 Unauthorized** | Token expired or missing Bearer header | User session expired (8-hour shift TTL). Log out and log back in to refresh JWT. |
| **API returns 403 Forbidden** | Role lacks permissions for target action | Verify user's assigned role. Operations such as NC closure require `Quality Engineer` or `Administrator`. |
| **API returns 409 Conflict** | Duplicate motor serial on same bench/date/shift | Inspect error message for conflicting Record ID. Re-testing same motor in same shift is blocked to prevent double-counting. |
| **API returns 413 Content Too Large** | Uploaded Excel file exceeds 20 MB ceiling | Compress workbook or split data. Ensure file does not contain embedded high-resolution graphics. |
| **API returns 429 Too Many Requests** | Rate limit threshold exceeded | Rapid requests detected from client IP. Wait 60 seconds for sliding window counter reset. |
| **WebSocket disconnects with code 1008** | Handshake missing valid authentication token | Verify client appends `?token=<jwt_token>` during WebSocket initiation. |
| **Backend fails startup in production** | Missing or weak `SECRET_KEY` or default password | Review container logs: `docker compose logs backend`. Ensure `SECRET_KEY` has at least 32 characters and DB password is not default. |
| **Power BI refresh error** | Network gateway unreachable or bad credentials | Check On-Premises Data Gateway service status. Verify `nidec_reporting_user` password in Gateway configuration. |

---

## 2. Service Log Extraction

```bash
# Backend application logs
docker compose logs --tail=100 -f backend

# Reverse proxy access & error logs
docker compose logs --tail=100 -f frontend

# PostgreSQL query logs
docker compose logs --tail=100 -f postgres
```
