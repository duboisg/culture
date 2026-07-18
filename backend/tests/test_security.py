import importlib

from app.config import get_settings
from app.middleware import ApiRateLimitMiddleware, ResponseSizeLimitMiddleware
from fastapi import FastAPI
from fastapi.testclient import TestClient


def make_client(monkeypatch) -> TestClient:
    monkeypatch.setenv("CULTURE_API_KEY", "service-test-key")
    monkeypatch.setenv("CULTURE_ADMIN_API_KEY", "admin-test-key")
    monkeypatch.setenv("EXPOSE_API_DOCS", "false")
    get_settings.cache_clear()

    import app.main

    return TestClient(importlib.reload(app.main).app)


def test_health_is_public_and_docs_are_disabled(monkeypatch) -> None:
    client = make_client(monkeypatch)

    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_data_routes_require_service_key(monkeypatch) -> None:
    client = make_client(monkeypatch)

    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events", headers={"X-API-Key": "wrong"}).status_code == 401


def test_admin_routes_reject_service_key(monkeypatch) -> None:
    client = make_client(monkeypatch)

    response = client.get("/api/costs", headers={"X-Admin-API-Key": "service-test-key"})

    assert response.status_code == 401


def test_rate_limit_rejects_excess_requests() -> None:
    test_app = FastAPI()
    test_app.add_middleware(ApiRateLimitMiddleware, requests_per_minute=2)

    @test_app.get("/api/test")
    def endpoint() -> dict[str, bool]:
        return {"ok": True}

    client = TestClient(test_app)
    assert client.get("/api/test").status_code == 200
    assert client.get("/api/test").status_code == 200
    assert client.get("/api/test").status_code == 429


def test_response_size_limit_rejects_large_payloads() -> None:
    test_app = FastAPI()
    test_app.add_middleware(ResponseSizeLimitMiddleware, max_bytes=20)

    @test_app.get("/api/test")
    def endpoint() -> dict[str, str]:
        return {"value": "x" * 100}

    assert TestClient(test_app).get("/api/test").status_code == 413
