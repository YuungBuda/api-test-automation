"""CRUD behaviour and input validation for the items resource."""

from __future__ import annotations

import pytest

from tests.api_client import ApiClient

VALID_PAYLOAD = {"name": "Sauce Labs Backpack", "price": 29.99}


def test_create_returns_201_and_the_stored_resource(auth_api: ApiClient) -> None:
    response = auth_api.post("/api/items", json=VALID_PAYLOAD)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == VALID_PAYLOAD["name"]
    assert body["price"] == VALID_PAYLOAD["price"]


def test_created_resource_can_be_retrieved_by_id(auth_api: ApiClient) -> None:
    created = auth_api.post("/api/items", json=VALID_PAYLOAD).json()

    response = auth_api.get(f"/api/items/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_listing_includes_created_resources(auth_api: ApiClient) -> None:
    created = auth_api.post("/api/items", json={"name": "Bike Light", "price": 9.99}).json()

    response = auth_api.get("/api/items")

    assert response.status_code == 200
    body = response.json()
    assert created in body["items"]
    assert body["count"] == len(body["items"])


def test_name_is_trimmed_before_storage(auth_api: ApiClient) -> None:
    response = auth_api.post("/api/items", json={"name": "   Onesie   ", "price": 7.99})

    assert response.status_code == 201
    assert response.json()["name"] == "Onesie"


def test_delete_removes_the_resource(auth_api: ApiClient) -> None:
    created = auth_api.post("/api/items", json={"name": "Fleece Jacket", "price": 49.99}).json()

    delete_response = auth_api.delete(f"/api/items/{created['id']}")
    get_response = auth_api.get(f"/api/items/{created['id']}")

    assert delete_response.status_code == 204
    assert get_response.status_code == 404


def test_delete_of_a_missing_resource_returns_404(auth_api: ApiClient) -> None:
    response = auth_api.delete("/api/items/987654")

    assert response.status_code == 404
    assert response.json()["error"] == "not found"


def test_get_of_a_missing_resource_returns_404(auth_api: ApiClient) -> None:
    response = auth_api.get("/api/items/987654")

    assert response.status_code == 404
    assert response.json()["error"] == "not found"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": "", "price": 10},
        {"name": "   ", "price": 10},
        {"name": "Item"},
        {"price": 10},
        {"name": "Item", "price": -1},
        {"name": "Item", "price": "10"},
        {"name": "Item", "price": None},
        {"name": "Item", "price": True},
        {"name": 123, "price": 10},
        {"name": ["Item"], "price": 10},
    ],
)
def test_invalid_payloads_are_rejected_with_400(auth_api: ApiClient, payload: dict) -> None:
    response = auth_api.post("/api/items", json=payload)

    assert response.status_code == 400
    assert "error" in response.json()


def test_zero_price_is_accepted(auth_api: ApiClient) -> None:
    response = auth_api.post("/api/items", json={"name": "Free sample", "price": 0})

    assert response.status_code == 201
    assert response.json()["price"] == 0.0
