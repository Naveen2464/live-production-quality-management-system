import time
import threading
from collections import defaultdict
from typing import Dict, List, Optional
from fastapi import Request, HTTPException, status
from app.core.config import settings


class InMemoryRateLimiter:
    """
    Thread-safe in-memory sliding-window rate limiter.
    Limits requests per client IP address.
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._requests: Dict[str, List[float]] = defaultdict(list)

    def is_allowed(self, client_id: str, max_requests: int, window_seconds: int = 60) -> bool:
        now = time.time()
        with self._lock:
            # Filter out timestamps older than sliding window
            cutoff = now - window_seconds
            self._requests[client_id] = [t for t in self._requests[client_id] if t > cutoff]
            
            if len(self._requests[client_id]) >= max_requests:
                return False
            
            self._requests[client_id].append(now)
            return True

    def reset(self):
        """Resets all tracked rate limits (useful for test suites)."""
        with self._lock:
            self._requests.clear()


limiter = InMemoryRateLimiter()


class RateLimitDependency:
    """FastAPI dependency callable for route-level rate limiting."""
    def __init__(self, max_requests: Optional[int] = None, window_seconds: int = 60):
        self.max_requests = max_requests or settings.RATE_LIMIT_PER_MINUTE
        self.window_seconds = window_seconds

    async def __call__(self, request: Request):
        # Extract client IP safely (supports X-Forwarded-For if behind proxy)
        client_ip = request.client.host if request.client else "127.0.0.1"
        x_forwarded = request.headers.get("X-Forwarded-For")
        if x_forwarded:
            client_ip = x_forwarded.split(",")[0].strip()

        if not limiter.is_allowed(client_ip, self.max_requests, self.window_seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: Maximum {self.max_requests} requests per {self.window_seconds}s.",
                headers={"Retry-After": str(self.window_seconds)}
            )
