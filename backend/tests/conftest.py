import sys
from pathlib import Path
import pytest

# Add backend directory to sys.path first before any app imports
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from starlette.testclient import TestClient
from app.core.security import create_access_token
from app.core.rate_limiter import limiter

# Hook TestClient.request to provide default valid bearer authentication for legacy regression tests
_orig_request = TestClient.request


def _patched_request(self, method, url, *args, **kwargs):
    headers = kwargs.get("headers")
    if headers is None:
        headers = {}
        kwargs["headers"] = headers

    # If test explicitly sets X-No-Auth, remove it and do NOT add Authorization header
    if headers.get("X-No-Auth"):
        del headers["X-No-Auth"]
    elif "Authorization" not in headers:
        # Provide default Administrator/Supervisor test token for backward-compatible regression tests
        token = create_access_token(subject="admin", role="Administrator", user_id=1)
        headers["Authorization"] = f"Bearer {token}"

    return _orig_request(self, method, url, *args, **kwargs)


TestClient.request = _patched_request


@pytest.fixture(autouse=True)
def reset_rate_limiter_each_test():
    """Ensure in-memory rate limiter is reset before each automated test."""
    limiter.reset()
    yield
    limiter.reset()
