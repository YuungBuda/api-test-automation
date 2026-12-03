"""Minimal REST API used as the target for the automated test suite.

The service is deliberately small but exercises the behaviours a QA engineer
actually has to verify: authentication, input validation, CRUD semantics,
error handling and response hardening.
"""

from __future__ import annotations

import secrets
from typing import Any

from flask import Flask, jsonify, request

API_TOKEN = "test-token-123"
VALID_USER = {"username": "qa.user", "password": "Sup3rS3cret!"}

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


def create_app() -> Flask:
    """Application factory: each call returns an isolated in-memory instance."""
    app = Flask(__name__)

    items: dict[int, dict[str, Any]] = {}
    state = {"next_id": 1}

    @app.after_request
    def add_security_headers(response):
        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
        return response

    def token_from_request() -> str | None:
        header = request.headers.get("Authorization", "")
        if header.startswith("Bearer "):
            return header[len("Bearer ") :].strip()
        return None

    def is_authenticated() -> bool:
        token = token_from_request()
        return bool(token) and secrets.compare_digest(token, API_TOKEN)

    def unauthorized():
        return jsonify({"error": "unauthorized"}), 401

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/api/login")
    def login():
        payload = request.get_json(silent=True) or {}
        if not isinstance(payload, dict):
            payload = {}
        username = payload.get("username")
        password = payload.get("password")
        if (
            isinstance(username, str)
            and isinstance(password, str)
            and secrets.compare_digest(username, VALID_USER["username"])
            and secrets.compare_digest(password, VALID_USER["password"])
        ):
            return jsonify({"token": API_TOKEN})
        return jsonify({"error": "invalid credentials"}), 401

    @app.get("/api/items")
    def list_items():
        if not is_authenticated():
            return unauthorized()
        return jsonify({"items": list(items.values()), "count": len(items)})

    @app.post("/api/items")
    def create_item():
        if not is_authenticated():
            return unauthorized()

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "body must be a JSON object"}), 400

        name = payload.get("name")
        price = payload.get("price")

        if not isinstance(name, str) or not name.strip():
            return jsonify({"error": "name is required"}), 400
        if isinstance(price, bool) or not isinstance(price, (int, float)) or price < 0:
            return jsonify({"error": "price must be a non-negative number"}), 400

        item = {"id": state["next_id"], "name": name.strip(), "price": float(price)}
        items[item["id"]] = item
        state["next_id"] += 1
        return jsonify(item), 201

    @app.get("/api/items/<int:item_id>")
    def get_item(item_id: int):
        if not is_authenticated():
            return unauthorized()
        item = items.get(item_id)
        if item is None:
            return jsonify({"error": "not found"}), 404
        return jsonify(item)

    @app.delete("/api/items/<int:item_id>")
    def delete_item(item_id: int):
        if not is_authenticated():
            return unauthorized()
        if items.pop(item_id, None) is None:
            return jsonify({"error": "not found"}), 404
        return "", 204

    @app.errorhandler(404)
    def handle_not_found(_error):
        return jsonify({"error": "resource not found"}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        return jsonify({"error": "method not allowed"}), 405

    @app.errorhandler(500)
    def handle_server_error(_error):
        return jsonify({"error": "internal server error"}), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
