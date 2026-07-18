import asyncio
from collections import OrderedDict, deque
from time import monotonic

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse, Response


class ApiRateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, requests_per_minute: int, max_clients: int = 10_000) -> None:
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self.max_clients = max_clients
        self._requests: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = asyncio.Lock()

    @staticmethod
    def _client_ip(request: Request) -> str:
        forwarded = request.headers.get("cf-connecting-ip") or request.headers.get(
            "x-forwarded-for"
        )
        if forwarded:
            return forwarded.split(",", 1)[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if not request.url.path.startswith("/api/"):
            return await call_next(request)

        now = monotonic()
        client_ip = self._client_ip(request)
        async with self._lock:
            timestamps = self._requests.setdefault(client_ip, deque())
            while timestamps and timestamps[0] <= now - 60:
                timestamps.popleft()
            if len(timestamps) >= self.requests_per_minute:
                return JSONResponse(
                    {"detail": "Rate limit exceeded"},
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
            timestamps.append(now)
            self._requests.move_to_end(client_ip)
            while len(self._requests) > self.max_clients:
                self._requests.popitem(last=False)

        return await call_next(request)


class RequestTimeoutMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, timeout_seconds: float) -> None:
        super().__init__(app)
        self.timeout_seconds = timeout_seconds

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await asyncio.wait_for(call_next(request), timeout=self.timeout_seconds)
        except TimeoutError:
            return JSONResponse({"detail": "Request timed out"}, status_code=504)


class ResponseSizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_bytes: int) -> None:
        super().__init__(app)
        self.max_bytes = max_bytes

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        if not request.url.path.startswith("/api/"):
            return response

        chunks: list[bytes] = []
        size = 0
        async for chunk in response.body_iterator:
            size += len(chunk)
            if size > self.max_bytes:
                return JSONResponse({"detail": "Response is too large"}, status_code=413)
            chunks.append(chunk)

        headers = dict(response.headers)
        headers.pop("content-length", None)
        return Response(
            content=b"".join(chunks),
            status_code=response.status_code,
            headers=headers,
            media_type=response.media_type,
        )
