"""
Backend Test Suite: test_phase8_security.py
Phase 8: Enterprise Security Hardening Verification
Validates:
- Authentication & JWT Token Validation
- Role-Based Access Control (RBAC) & Permission Enforcement
- Denial of Service & Streaming Upload Protection
- Excel File Signature & Macro Prohibition
- CORS Origin Restrictions
- Authenticated WebSockets
- Production Secret Enforcement & SQLite Fallback Restrictions
- Rate Limiting Middleware
"""
import io
import pytest
from datetime import timedelta
from fastapi import status
from starlette.testclient import TestClient

from app.main import app
from app.core.config import Settings
from app.core.security import create_access_token
from app.core.rate_limiter import limiter


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


# -------------------------------------------------------------
# 1. AUTHENTICATION TESTS
# -------------------------------------------------------------
def test_login_success(client):
    """Verify that valid user credentials return a signed JWT access token."""
    res = client.post("/api/v1/auth/login", json={
        "username": "admin",
        "password": "Admin@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["username"] == "admin"
    assert data["role"] == "Administrator"


def test_login_invalid_password(client):
    """Verify that incorrect credentials return 401 Unauthorized."""
    res = client.post("/api/v1/auth/login", json={
        "username": "admin",
        "password": "WrongPassword999!"
    })
    assert res.status_code == 401
    assert "Invalid username or password" in res.json()["detail"]


def test_login_nonexistent_user(client):
    """Verify that non-existent username returns 401 Unauthorized."""
    res = client.post("/api/v1/auth/login", json={
        "username": "non_existent_user_xyz",
        "password": "Password@123"
    })
    assert res.status_code == 401


def test_unauthenticated_api_request(client):
    """Verify that requests without an Authorization header return 401 Unauthorized."""
    res = client.get("/api/v1/production/", headers={"X-No-Auth": "true"})
    assert res.status_code == 401
    assert "Authentication credentials were not provided" in res.json()["detail"]


def test_invalid_jwt_token(client):
    """Verify that malformed or forged JWT tokens return 401 Unauthorized."""
    res = client.get("/api/v1/production/", headers={"Authorization": "Bearer forged.token.signature"})
    assert res.status_code == 401
    assert "Invalid or corrupt" in res.json()["detail"]


def test_expired_jwt_token(client):
    """Verify that expired JWT tokens are rejected with 401 Unauthorized."""
    expired_token = create_access_token(
        subject="admin",
        role="Administrator",
        user_id=1,
        expires_delta=timedelta(seconds=-60)
    )
    res = client.get("/api/v1/production/", headers={"Authorization": f"Bearer {expired_token}"})
    assert res.status_code == 401
    assert "token has expired" in res.json()["detail"]


# -------------------------------------------------------------
# 2. RBAC & PERMISSION ENFORCEMENT TESTS
# -------------------------------------------------------------
def test_unauthorized_role_production_approval(client):
    """Verify that Operators cannot approve production records (requires Supervisor/Admin)."""
    op_token = create_access_token(subject="operator_suresh", role="Operator", user_id=3)
    res = client.patch(
        "/api/v1/production/1/approve",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"action": "APPROVE"}
    )
    assert res.status_code == 403
    assert "lacks required permissions" in res.json()["detail"]


def test_unauthorized_role_nc_closure(client):
    """Verify that Operators cannot close NC tickets (requires Quality Engineer/Admin)."""
    op_token = create_access_token(subject="operator_suresh", role="Operator", user_id=3)
    res = client.patch(
        "/api/v1/quality/nc/1/status",
        headers={"Authorization": f"Bearer {op_token}"},
        json={
            "target_status": "CLOSED",
            "user_id": 3,
            "user_role": "Operator",
            "closure_notes": "Attempted close by operator"
        }
    )
    assert res.status_code == 403
    assert "Only Quality Engineers and Administrators" in res.json()["detail"]


def test_unauthorized_excel_upload(client):
    """Verify that Operators cannot upload migration workbooks (requires Supervisor/QE/Admin)."""
    op_token = create_access_token(subject="operator_suresh", role="Operator", user_id=3)
    dummy_xlsx = b"PK\x03\x04dummy_excel_content"
    res = client.post(
        "/api/v1/import/upload",
        headers={"Authorization": f"Bearer {op_token}"},
        files={"file": ("test.xlsx", dummy_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"file_type": "PRODUCTION"}
    )
    assert res.status_code == 403


# -------------------------------------------------------------
# 3. EXCEL UPLOAD SECURITY & DENIAL OF SERVICE TESTS
# -------------------------------------------------------------
def test_oversized_file_rejection_streaming(client):
    """Verify that uploads exceeding 20 MB are rejected via streaming without buffering."""
    admin_token = create_access_token(subject="admin", role="Administrator", user_id=1)
    
    # 21 MB payload
    oversized_bytes = b"PK\x03\x04" + (b"0" * (21 * 1024 * 1024))
    res = client.post(
        "/api/v1/import/upload",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("oversized.xlsx", oversized_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"file_type": "PRODUCTION"}
    )
    assert res.status_code == 413
    assert "exceeds maximum permitted limit" in res.json()["detail"]


def test_macro_enabled_workbook_rejection(client):
    """Verify that macro-enabled files (.xlsm) are explicitly prohibited."""
    admin_token = create_access_token(subject="admin", role="Administrator", user_id=1)
    res = client.post(
        "/api/v1/import/upload",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("exploit.xlsm", b"PK\x03\x04content", "application/vnd.ms-excel.sheet.macroEnabled.12")},
        data={"file_type": "PRODUCTION"}
    )
    assert res.status_code == 400
    assert "Macro-enabled" in res.json()["detail"]


def test_malformed_excel_magic_bytes_rejection(client):
    """Verify that files lacking valid Excel magic byte signatures are rejected."""
    admin_token = create_access_token(subject="admin", role="Administrator", user_id=1)
    # File named .xlsx but containing text/binary garbage
    res = client.post(
        "/api/v1/import/upload",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("fake.xlsx", b"NOT_A_ZIP_OR_EXCEL_FILE_CONTENT", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"file_type": "PRODUCTION"}
    )
    assert res.status_code == 400
    assert "does not match a valid Excel spreadsheet signature" in res.json()["detail"]


# -------------------------------------------------------------
# 4. CORS ORIGIN RESTRICTIONS TESTS
# -------------------------------------------------------------
def test_cors_origin_restrictions(client):
    """Verify that allowed origins receive CORS headers and arbitrary origins do not."""
    # Permitted origin
    res_allowed = client.options(
        "/api/v1/master/dropdowns",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET"
        }
    )
    assert res_allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # Disallowed external origin
    res_disallowed = client.options(
        "/api/v1/master/dropdowns",
        headers={
            "Origin": "https://untrusted-external-site.com",
            "Access-Control-Request-Method": "GET"
        }
    )
    assert res_disallowed.headers.get("access-control-allow-origin") is None


# -------------------------------------------------------------
# 5. WEBSOCKET AUTHENTICATION TESTS
# -------------------------------------------------------------
def test_websocket_authentication_rejected_without_token():
    """Verify that unauthenticated WebSocket connections are rejected with code 1008."""
    with TestClient(app) as c:
        with pytest.raises(Exception):
            with c.websocket_connect("/ws/dashboard") as ws:
                pass


def test_websocket_authentication_accepted_with_token():
    """Verify that WebSocket connections with valid JWT token connect successfully."""
    valid_token = create_access_token(subject="admin", role="Administrator", user_id=1)
    with TestClient(app) as c:
        with c.websocket_connect(f"/ws/dashboard?token={valid_token}") as ws:
            ws.send_text("ping")
            response = ws.receive_text()
            assert response == "pong"


# -------------------------------------------------------------
# 6. PRODUCTION SECRETS & SQLITE FALLBACK ENFORCEMENT
# -------------------------------------------------------------
def test_missing_production_secrets_fails_startup():
    """Verify that production startup aborts if default/weak SECRET_KEY is used."""
    with pytest.raises(ValueError) as exc:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="nidec-super-secret-key-change-in-production-2026-secure-jwt-token"
        )
    assert "In production mode, SECRET_KEY must be a cryptographically strong secret" in str(exc.value)


def test_production_sqlite_fallback_disabled():
    """Verify that production startup aborts if USE_SQLITE_FALLBACK is enabled."""
    with pytest.raises(ValueError) as exc:
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="A_very_strong_custom_production_key_1234567890",
            POSTGRES_PASSWORD="StrongProductionDbPassword123!",
            BACKEND_CORS_ORIGINS=["https://mes.corp.nidec.com"],
            USE_SQLITE_FALLBACK=True
        )
    assert "USE_SQLITE_FALLBACK must be false in production" in str(exc.value)


# -------------------------------------------------------------
# 7. RATE LIMITING TESTS
# -------------------------------------------------------------
def test_api_rate_limiting():
    """Verify that exceeding configured rate limits returns HTTP 429 Too Many Requests."""
    limiter.reset()
    test_ip = "198.51.100.42"
    max_req = 5
    
    # 1. Verify sliding window algorithm enforces ceiling
    for _ in range(max_req):
        assert limiter.is_allowed(test_ip, max_requests=max_req, window_seconds=60) is True
    
    # Exceeding limit must return False
    assert limiter.is_allowed(test_ip, max_requests=max_req, window_seconds=60) is False

    # 2. Verify FastAPI dependency raises HTTP 429
    admin_token = create_access_token(subject="admin", role="Administrator", user_id=1)
    with TestClient(app) as c:
        # Exhaust rate limit for this test client IP on upload endpoint
        for _ in range(10):
            c.post(
                "/api/v1/import/upload",
                headers={"Authorization": f"Bearer {admin_token}", "X-Forwarded-For": "203.0.113.19"},
                files={"file": ("fake.xlsx", b"PK\x03\x04test", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                data={"file_type": "PRODUCTION"}
            )
        # 11th request with same X-Forwarded-For must be throttled with 429
        res_throttled = c.post(
            "/api/v1/import/upload",
            headers={"Authorization": f"Bearer {admin_token}", "X-Forwarded-For": "203.0.113.19"},
            files={"file": ("fake.xlsx", b"PK\x03\x04test", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
            data={"file_type": "PRODUCTION"}
        )
        assert res_throttled.status_code == 429
        assert "Rate limit exceeded" in res_throttled.json()["detail"]
        assert "Retry-After" in res_throttled.headers

    limiter.reset()
