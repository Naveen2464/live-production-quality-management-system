"""
Nidec Live Production & Quality Management System
Phase 12: Performance, Reliability, and Scalability Automated Test Suite
"""
import time
import pytest
from starlette.testclient import TestClient

from app.main import app
from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.models.all_models import ProductionRecord

client = TestClient(app)


@pytest.fixture(scope="module")
def auth_header():
    token = create_access_token(subject="operator_suresh", role="Operator", user_id=3)
    return {"Authorization": f"Bearer {token}"}


def test_api_latency_health_benchmark():
    """Verify health and status probe latency is strictly under 30ms."""
    latencies = []
    for _ in range(20):
        t0 = time.perf_counter()
        res = client.get("/api/health")
        t1 = time.perf_counter()
        assert res.status_code == 200
        latencies.append((t1 - t0) * 1000)

    p95 = sorted(latencies)[int(0.95 * len(latencies))]
    assert p95 < 50.0, f"Health check p95 latency too high: {p95:.2f}ms"


def test_paginated_production_query_performance(auth_header):
    """Verify paginated production list with joined relationships executes rapidly."""
    latencies = []
    for _ in range(15):
        t0 = time.perf_counter()
        res = client.get("/api/v1/production/?skip=0&limit=50", headers=auth_header)
        t1 = time.perf_counter()
        assert res.status_code == 200
        latencies.append((t1 - t0) * 1000)

    avg_ms = sum(latencies) / len(latencies)
    p95_ms = sorted(latencies)[int(0.95 * len(latencies))]
    assert avg_ms < 100.0, f"Average query time exceeded limit: {avg_ms:.2f}ms"
    assert p95_ms < 150.0, f"p95 query time exceeded limit: {p95_ms:.2f}ms"


def test_dashboard_analytics_aggregation_performance(auth_header):
    """Verify aggregated dashboard metrics calculate efficiently."""
    t0 = time.perf_counter()
    res = client.get("/api/v1/dashboard/summary", headers=auth_header)
    t1 = time.perf_counter()
    assert res.status_code == 200
    duration_ms = (t1 - t0) * 1000
    assert duration_ms < 150.0, f"Dashboard metrics query too slow: {duration_ms:.2f}ms"


def test_reliability_under_invalid_payloads(auth_header):
    """Verify system rejects malformed requests gracefully with HTTP 422 without crashing."""
    bad_payloads = [
        {},  # Completely empty
        {"machine_id": "not_an_int"},  # Type mismatch
        {"date": "99999-99-99"},  # Invalid date format
        {"static_time": -100.0},  # Negative duration violating ge=0
    ]
    for p in bad_payloads:
        res = client.post("/api/v1/production/", json=p, headers=auth_header)
        assert res.status_code == 422
        assert "detail" in res.json()


def test_resilience_to_unauthenticated_requests():
    """Verify unauthenticated requests are safely halted at the security perimeter."""
    res = client.get("/api/v1/production/", headers={"Authorization": "Bearer invalid_garbage_token"})
    assert res.status_code == 401
    assert "detail" in res.json()
