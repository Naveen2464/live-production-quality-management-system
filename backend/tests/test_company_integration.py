"""
Test Suite: test_company_integration.py
Validates Work Order Number, Motor Serial Number, Company Master Data,
Atomic Quality/NC ticket creation, and Rework Hours conversion.
"""
import datetime as dt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.db.session import SessionLocal
from app.models.all_models import ProductionRecord, QualityRecord, NCRecord, Frame, Customer, Shift, User

client = TestClient(app)

@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_company_master_data_seeded(db_session: Session):
    """Verify company frames, customers, shifts, and operators are properly seeded."""
    # Frames
    frames = ["1848E", "UL-16", "L-12", "LSA53.1 XL11", "LSA55.3 ZL18"]
    for f in frames:
        obj = db_session.query(Frame).filter(Frame.frame_code == f).first()
        assert obj is not None, f"Frame {f} missing in DB"

    # Customers
    customers = ["CAT", "MAXWATT", "STERLING"]
    for c in customers:
        obj = db_session.query(Customer).filter(Customer.customer_code == c).first()
        assert obj is not None, f"Customer {c} missing in DB"

    # Shift GEN
    shift_gen = db_session.query(Shift).filter(Shift.shift_name == "GEN").first()
    assert shift_gen is not None, "Shift GEN missing in DB"

    # Supervisor & Operators
    supervisor = db_session.query(User).filter(User.username == "sachin_bs").first()
    assert supervisor is not None and supervisor.full_name == "Sachin B S"

    operator = db_session.query(User).filter(User.username == "pradeep").first()
    assert operator is not None and operator.full_name == "Pradeep"

def test_create_production_with_wo_and_serial(db_session: Session):
    """Verify production creation with WO Number and Motor Serial Number."""
    frame = db_session.query(Frame).filter(Frame.frame_code == "1848E").first()
    customer = db_session.query(Customer).filter(Customer.customer_code == "CAT").first()
    shift = db_session.query(Shift).filter(Shift.shift_name == "GEN").first()
    operator = db_session.query(User).filter(User.username == "pradeep").first()
    supervisor = db_session.query(User).filter(User.username == "sachin_bs").first()

    payload = {
        "date": "2026-11-20",
        "wo_number": "WO-2026-9901",
        "motor_serial_number": "9Y812999",
        "machine_id": 3,
        "frame_id": frame.id,
        "shift_id": shift.id,
        "customer_id": customer.id,
        "operator_id": operator.id,
        "supervisor_id": supervisor.id,
        "static_time": 45.0,
        "mounting_time": 60.0,
        "rotational_time": 40.0,
        "dismantling_time": 35.0,
        "test_result": "PASS",
        "nc_raised": False,
        "notes": "Company integration test motor"
    }

    # Clean existing if any
    db_session.query(ProductionRecord).filter(
        ProductionRecord.machine_id == 3,
        ProductionRecord.date == dt.date(2026, 11, 20),
        ProductionRecord.shift_id == shift.id
    ).delete()
    db_session.commit()

    resp = client.post("/api/v1/production/", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["wo_number"] == "WO-2026-9901"
    assert data["motor_serial_number"] == "9Y812999"
    assert data["total_testing_time"] == 180.0
    assert data["cycle_time_hours"] == 3.0

def test_atomic_nc_creation_with_rework_hours(db_session: Session):
    """Verify atomic NC creation and rework hours-to-minutes conversion."""
    frame = db_session.query(Frame).filter(Frame.frame_code == "UL-16").first()
    customer = db_session.query(Customer).filter(Customer.customer_code == "STERLING").first()
    shift = db_session.query(Shift).filter(Shift.shift_name == "A").first()
    operator = db_session.query(User).filter(User.username == "saikumar").first()
    supervisor = db_session.query(User).filter(User.username == "sachin_bs").first()

    # Clean test slot
    db_session.query(ProductionRecord).filter(
        ProductionRecord.machine_id == 4,
        ProductionRecord.date == dt.date(2026, 11, 21),
        ProductionRecord.shift_id == shift.id
    ).delete()
    db_session.commit()

    payload = {
        "date": "2026-11-21",
        "wo_number": "WO-2026-9902",
        "motor_serial_number": "LJS3HG26F99999",
        "machine_id": 4,
        "frame_id": frame.id,
        "shift_id": shift.id,
        "customer_id": customer.id,
        "operator_id": operator.id,
        "supervisor_id": supervisor.id,
        "static_time": 50.0,
        "mounting_time": 80.0,
        "rotational_time": 45.0,
        "dismantling_time": 40.0,
        "test_result": "FAIL",
        "nc_raised": True,
        "rework_hours": 1.5,
        "nc_description": "Excessive drive-end shaft vibration during dynamic load test",
        "defect_category": "Mechanical"
    }

    resp = client.post("/api/v1/production/", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    prod_id = data["id"]
    
    # 1.5 rework hours converted to 90 minutes
    assert data["rework_time"] == 90.0
    assert data["nc_raised"] is True

    # Verify atomic linked QualityRecord was created
    qr = db_session.query(QualityRecord).filter(QualityRecord.production_record_id == prod_id).first()
    assert qr is not None
    assert qr.rework_minutes == 90.0
    assert "shaft vibration" in qr.defect_description

    # Verify atomic linked NCRecord was created
    nc = db_session.query(NCRecord).filter(NCRecord.production_record_id == prod_id).first()
    assert nc is not None
    assert nc.status == "OPEN"
    assert nc.nc_number.startswith("NC-")
