"""Small in-process rate limiter for local development.

It is deliberately replaceable by a shared Redis/token-bucket middleware in a
multi-worker deployment.
"""
from collections import defaultdict, deque
from time import monotonic

from starlette.requests import Request
from starlette.responses import JSONResponse


class LocalRateLimitMiddleware:
    def __init__(self, app, limit: int = 120, window_seconds: int = 60):
        self.app = app
        self.limit = limit
        self.window_seconds = window_seconds
        self.requests: dict[str, deque[float]] = defaultdict(deque)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path", "").endswith("/health"):
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        key = request.client.host if request.client else "unknown"
        now = monotonic()
        bucket = self.requests[key]
        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()
        if len(bucket) >= self.limit:
            response = JSONResponse({"error": {"code": "rate_limited", "message": "Too many requests."}}, status_code=429)
            await response(scope, receive, send)
            return
        bucket.append(now)
        await self.app(scope, receive, send)
