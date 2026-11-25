"""
Nidec Live Production & Quality Management System
Phase 13: Monitoring, Auditing, and Enterprise Operations Automated Test Suite
"""
import uuid
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.db.session import SessionLocal
from app.models.all_models import AuditLog
from app.core.security import create_access_token

client = TestClient(app)


def test_request_correlation_id_tracing():
    """Verify X-Correlation-ID is generated and returned on all HTTP requests."""
    res1 = client.get("/api/health")
    assert res1.status_code == 200
    assert "X-Correlation-ID" in res1.headers
    corr_id1 = res1.headers["X-Correlation-ID"]
    assert len(corr_id1) > 0

    # Custom caller-provided correlation ID must be preserved
    custom_id = f"TRACE-{uuid.uuid4().hex[:12]}"
    res2 = client.get("/api/health", headers={"X-Correlation-ID": custom_id})
    assert res2.headers["X-Correlation-ID"] == custom_id


def test_authentication_audit_event_logged():
    """Verify successful login event is immutably recorded in audit_logs."""
    db = SessionLocal()
    initial_log_count = db.query(AuditLog).filter(AuditLog.module == "AUTH", AuditLog.action == "LOGIN").count()
    db.close()

    res = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "Admin@123"}
    )
    assert res.status_code == 200

    db = SessionLocal()
    new_log = db.query(AuditLog).filter(
        AuditLog.module == "AUTH",
        AuditLog.action == "LOGIN",
        AuditLog.username == "admin"
    ).order_by(AuditLog.id.desc()).first()
    assert new_log is not None
    assert new_log.new_values == {"status": "SUCCESS"}
    db.close()


def test_production_and_approval_audit_trail():
    """Verify production approvals are recorded with previous and new values in audit_logs."""
    sup_token = create_access_token(subject="supervisor_rajesh", role="Supervisor", user_id=2)
    headers = {"Authorization": f"Bearer {sup_token}"}

    res = client.patch(
        "/api/v1/production/1/approve",
        json={"action": "APPROVE", "supervisor_id": 2},
        headers=headers
    )
    assert res.status_code == 200

    db = SessionLocal()
    approval_log = db.query(AuditLog).filter(
        AuditLog.module == "PRODUCTION",
        AuditLog.action == "APPROVE"
    ).order_by(AuditLog.id.desc()).first()
    assert approval_log is not None
    assert approval_log.username == "supervisor_rajesh"
    db.close()


def test_system_and_db_health_probes():
    """Verify both service-level and database-level health probes succeed."""
    service_health = client.get("/api/health")
    assert service_health.status_code == 200
    assert service_health.json()["status"] == "healthy"

    db_health = client.get("/api/health/db")
    assert db_health.status_code == 200
    assert db_health.json()["status"] == "healthy"
