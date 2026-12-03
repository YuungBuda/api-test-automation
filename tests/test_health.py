"""Smoke tests: the service is up and answers in the agreed format."""

from __future__ import annotations

from tests.api_client import ApiClient


def test_health_endpoint_reports_ok(api: ApiClient) -> None:
    response = api.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["Content-Type"].startswith("application/json")


def test_unknown_route_returns_json_404(api: ApiClient) -> None:
    response = api.get("/does-not-exist")

    assert response.status_code == 404
    assert response.headers["Content-Type"].startswith("application/json")
    assert response.json()["error"] == "resource not found"
