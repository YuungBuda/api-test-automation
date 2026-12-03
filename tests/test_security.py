"""Security-focused checks.

These are the assertions a QA engineer should be able to run against any API
before it ships: hardened headers, no internal detail in error responses,
input treated as data and never as code, and no silent acceptance of
malformed payloads.
"""

from __future__ import annotations

from app.main import SECURITY_HEADERS
from tests.api_client import ApiClient


def test_security_headers_are_present_on_success(api: ApiClient) -> None:
    response = api.get("/health")

    for header, expected in SECURITY_HEADERS.items():
        assert response.headers.get(header) == expected, f"missing or wrong {header}"


def test_security_headers_are_present_on_error_responses(api: ApiClient) -> None:
    response = api.get("/api/items")

    assert response.status_code == 401
    for header, expected in SECURITY_HEADERS.items():
        assert response.headers.get(header) == expected, f"missing or wrong {header}"


def test_error_responses_do_not_leak_internals(auth_api: ApiClient) -> None:
    response = auth_api.get("/api/items/999999")

    assert response.status_code == 404
    body = response.text.lower()
    for leak in ("traceback", 'file "', "sqlalchemy", "werkzeug", "site-packages"):
        assert leak not in body, f"response leaked {leak!r}"


def test_sql_injection_payload_is_stored_as_plain_data(auth_api: ApiClient) -> None:
    payload = "Robert'); DROP TABLE items;--"

    created = auth_api.post("/api/items", json={"name": payload, "price": 1.0})

    assert created.status_code == 201
    assert created.json()["name"] == payload
    fetched = auth_api.get(f"/api/items/{created.json()['id']}")
    assert fetched.json()["name"] == payload
    assert auth_api.get("/api/items").status_code == 200


def test_xss_payload_is_returned_as_json_not_html(auth_api: ApiClient) -> None:
    payload = "<script>alert('xss')</script>"

    created = auth_api.post("/api/items", json={"name": payload, "price": 1.0})

    assert created.status_code == 201
    assert created.headers["Content-Type"].startswith("application/json")
    assert created.json()["name"] == payload


def test_malformed_json_is_rejected_without_a_server_error(auth_api: ApiClient) -> None:
    response = auth_api.post(
        "/api/items",
        data="{this is not json",
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json()["error"] == "body must be a JSON object"


def test_unsupported_method_returns_405(auth_api: ApiClient) -> None:
    response = auth_api.patch("/api/items")

    assert response.status_code == 405
    assert response.json()["error"] == "method not allowed"


def test_unauthenticated_request_never_reaches_the_handler(api: ApiClient) -> None:
    response = api.post("/api/items", json={"name": "unauthorised", "price": 1.0})

    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"
