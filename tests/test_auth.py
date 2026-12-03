"""Authentication and authorisation behaviour."""

from __future__ import annotations

import pytest

from app.main import API_TOKEN, VALID_USER
from tests.api_client import ApiClient

PROTECTED_ENDPOINTS = [
    ("GET", "/api/items"),
    ("POST", "/api/items"),
    ("GET", "/api/items/1"),
    ("DELETE", "/api/items/1"),
]


def test_login_returns_a_token(api: ApiClient) -> None:
    response = api.login(**VALID_USER)

    assert response.status_code == 200
    assert response.json()["token"] == API_TOKEN


def test_login_rejects_a_wrong_password(api: ApiClient) -> None:
    response = api.post(
        "/api/login",
        json={"username": VALID_USER["username"], "password": "not-the-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"] == "invalid credentials"


def test_login_rejects_an_unknown_user(api: ApiClient) -> None:
    response = api.post("/api/login", json={"username": "ghost", "password": "x"})

    assert response.status_code == 401


def test_login_rejects_a_missing_body(api: ApiClient) -> None:
    response = api.post("/api/login")

    assert response.status_code == 401


@pytest.mark.parametrize("method,path", PROTECTED_ENDPOINTS)
def test_protected_endpoints_require_a_token(api: ApiClient, method: str, path: str) -> None:
    response = api.request(method, path)

    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"


@pytest.mark.parametrize("header", ["Bearer wrong-token", "Bearer ", "", "Basic dXNlcjpwYXNz"])
def test_invalid_authorization_header_is_rejected(api: ApiClient, header: str) -> None:
    response = api.get("/api/items", headers={"Authorization": header})

    assert response.status_code == 401


def test_valid_token_grants_access(auth_api: ApiClient) -> None:
    response = auth_api.get("/api/items")

    assert response.status_code == 200
    assert "items" in response.json()
