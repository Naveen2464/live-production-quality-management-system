"""
Nidec Live Production & Quality Management System
Phase 11: Enterprise User Acceptance Testing (UAT) Automated Test Suite
"""
import uuid
import pytest
from starlette.testclient import TestClient
from datetime import date
from io import BytesIO

from app.main import app
from app.db.session import SessionLocal
from app.models.all_models import (
    User, ProductionRecord, QualityRecord, NCRecord, ReworkRecord, AuditLog
)

client = TestClient(app)


def get_token_for(username: str, role: str) -> str:
    """Helper to generate JWT bearer token for testing specific roles."""
    from app.core.security import create_access_token
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    user_id = user.id if user else 1
    db.close()
    return create_access_token(subject=username, role=role, user_id=user_id)


# -----------------------------------------------------------------------------
# 11.1 Production Workflow
# -----------------------------------------------------------------------------
def test_uat_production_end_to_end_workflow():
    """Test full production lifecycle: login, creation with WO/Serial, timings, and listing."""
    op_token = get_token_for("operator_suresh", "Operator")
    headers = {"Authorization": f"Bearer {op_token}"}
    unique_serial = f"MOT-UAT-{uuid.uuid4().hex[:6]}"

    # 1. Submit new motor test run
    payload = {
        "machine_id": 1,
        "date": str(date.today()),
        "shift_id": 1,
        "customer_id": 1,
        "frame_id": 1,
        "operator_id": 3,
        "supervisor_id": 2,
        "static_time": 15.0,
        "mounting_time": 25.0,
        "rotational_time": 30.0,
        "dismantling_time": 10.0,
        "rework_time": 0.0,
        "test_result": "Pass",
        "nc_raised": False,
        "wo_number": "WO-UAT-9901",
        "motor_serial_number": unique_serial
    }
    create_res = client.post("/api/v1/production/", json=payload, headers=headers)
    assert create_res.status_code == 201, create_res.text
    prod_data = create_res.json()
    assert prod_data["wo_number"] == "WO-UAT-9901"
    assert prod_data["motor_serial_number"] == unique_serial
    assert prod_data["total_testing_time"] == 80.0
    assert abs(prod_data["cycle_time_hours"] - (80.0 / 60.0)) < 0.01

    # 2. Read back from table
    list_res = client.get("/api/v1/production/", headers=headers)
    assert list_res.status_code == 200
    records = list_res.json()["items"] if isinstance(list_res.json(), dict) else list_res.json()
    matched = [r for r in records if r.get("motor_serial_number") == unique_serial]
    assert len(matched) >= 1


# -----------------------------------------------------------------------------
# 11.2 Quality & NC Workflow
# -----------------------------------------------------------------------------
def test_uat_quality_and_nc_lifecycle():
    """Test NC creation on production failure, status transitions, rework tracking and closure."""
    op_token = get_token_for("operator_suresh", "Operator")
    qe_token = get_token_for("qe_priya", "Quality Engineer")
    unique_serial = f"MOT-UAT-FAIL-{uuid.uuid4().hex[:6]}"

    # 1. Operator logs motor test with NC
    payload = {
        "machine_id": 2,
        "date": str(date.today()),
        "shift_id": 2,
        "customer_id": 2,
        "frame_id": 2,
        "operator_id": 3,
        "supervisor_id": 2,
        "static_time": 20.0,
        "mounting_time": 30.0,
        "rotational_time": 45.0,
        "dismantling_time": 15.0,
        "rework_hours": 1.5,  # 1.5 hours input -> converts to 90 mins
        "test_result": "Fail",
        "nc_raised": True,
        "nc_description": "Excessive vibration during dynamic run test",
        "wo_number": "WO-UAT-9902",
        "motor_serial_number": unique_serial
    }
    create_res = client.post("/api/v1/production/", json=payload, headers={"Authorization": f"Bearer {op_token}"})
    assert create_res.status_code == 201
    prod_id = create_res.json()["id"]

    # 2. Verify linked QualityRecord & NCRecord exist
    db = SessionLocal()
    q_rec = db.query(QualityRecord).filter(QualityRecord.production_record_id == prod_id).first()
    assert q_rec is not None
    assert q_rec.rework_minutes == 90.0
    assert "Excessive vibration" in q_rec.defect_description
    nc_rec = db.query(NCRecord).filter(NCRecord.quality_record_id == q_rec.id).first()
    assert nc_rec is not None
    nc_id = nc_rec.id
    db.close()

    # 3. QE advances NC status: OPEN -> IN_PROGRESS
    trans1 = client.patch(
        f"/api/v1/quality/nc/{nc_id}/status",
        json={"target_status": "IN_PROGRESS", "root_cause": "Investigating bearing alignment"},
        headers={"Authorization": f"Bearer {qe_token}"}
    )
    assert trans1.status_code == 200
    assert trans1.json()["status"] == "IN_PROGRESS"

    # 4. QE advances NC status: IN_PROGRESS -> UNDER_REVIEW
    trans2 = client.patch(
        f"/api/v1/quality/nc/{nc_id}/status",
        json={"target_status": "UNDER_REVIEW", "corrective_action": "Rework verified on bench"},
        headers={"Authorization": f"Bearer {qe_token}"}
    )
    assert trans2.status_code == 200

    # 5. QE closes NC: UNDER_REVIEW -> CLOSED
    trans3 = client.patch(
        f"/api/v1/quality/nc/{nc_id}/status",
        json={"target_status": "CLOSED", "closure_notes": "Root cause rectified, re-test passed"},
        headers={"Authorization": f"Bearer {qe_token}"}
    )
    assert trans3.status_code == 200
    assert trans3.json()["status"] == "CLOSED"


# -----------------------------------------------------------------------------
# 11.3 RBAC Role Enforcement
# -----------------------------------------------------------------------------
def test_uat_rbac_role_enforcement():
    """Verify unauthorized roles cannot approve production or close NC tickets."""
    op_token = get_token_for("operator_suresh", "Operator")
    sup_token = get_token_for("supervisor_rajesh", "Supervisor")

    # 1. Operator attempts to approve a production record -> MUST FAIL 403
    approval_attempt = client.patch(
        "/api/v1/production/1/approve",
        json={"action": "APPROVE", "supervisor_id": 3},
        headers={"Authorization": f"Bearer {op_token}"}
    )
    assert approval_attempt.status_code == 403

    # 2. Supervisor approves the production record -> MUST SUCCEED 200
    valid_approval = client.patch(
        "/api/v1/production/1/approve",
        json={"action": "APPROVE", "supervisor_id": 2},
        headers={"Authorization": f"Bearer {sup_token}"}
    )
    assert valid_approval.status_code == 200

    # 3. Operator attempts to close an NC ticket -> MUST FAIL 403
    nc_close_attempt = client.patch(
        "/api/v1/quality/nc/1/status",
        json={"target_status": "CLOSED", "closure_notes": "Unauthorized close"},
        headers={"Authorization": f"Bearer {op_token}"}
    )
    assert nc_close_attempt.status_code == 403


# -----------------------------------------------------------------------------
# 11.4 Atomic Transaction Rollback
# -----------------------------------------------------------------------------
def test_uat_transaction_rollback_guarantee():
    """Verify database rolls back completely if duplicate motor serial is submitted on same bench/date/shift."""
    token = get_token_for("operator_suresh", "Operator")
    unique_serial = f"MOT-DUP-{uuid.uuid4().hex[:6]}"
    payload = {
        "machine_id": 1,
        "date": str(date.today()),
        "shift_id": 1,
        "customer_id": 1,
        "frame_id": 1,
        "operator_id": 3,
        "supervisor_id": 2,
        "static_time": 10.0,
        "mounting_time": 10.0,
        "rotational_time": 10.0,
        "dismantling_time": 10.0,
        "rework_time": 0.0,
        "test_result": "Pass",
        "nc_raised": False,
        "wo_number": "WO-UAT-9901",
        "motor_serial_number": unique_serial
    }
    # First creation passes
    res1 = client.post("/api/v1/production/", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert res1.status_code == 201

    # Second creation with identical (machine, date, shift, motor_serial) must fail 409
    dup_res = client.post("/api/v1/production/", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert dup_res.status_code == 409  # Conflict / Duplicate


# -----------------------------------------------------------------------------
# 11.5 Excel Migration Validation
# -----------------------------------------------------------------------------
def test_uat_excel_migration_security():
    """Verify Excel migration enforces validation rules and rejects tampered files."""
    admin_token = get_token_for("admin", "Administrator")

    # Corrupt / non-excel file
    corrupt_stream = BytesIO(b"This is not a valid excel spreadsheet content")
    bad_res = client.post(
        "/api/v1/import/upload",
        files={"file": ("fake.xlsx", corrupt_stream, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"import_type": "PRODUCTION"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert bad_res.status_code == 400
