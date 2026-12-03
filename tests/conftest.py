"""Shared fixtures.

The API is started once per session on a free port and driven over real HTTP,
so the suite exercises the same stack a browser or another service would.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator

import pytest
import requests
from werkzeug.serving import make_server

from app.main import VALID_USER, create_app
from tests.api_client import ApiClient


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class _ServerThread(threading.Thread):
    def __init__(self, port: int) -> None:
        super().__init__(daemon=True)
        self._server = make_server("127.0.0.1", port, create_app(), threaded=True)

    def run(self) -> None:  # pragma: no cover - thread entry point
        self._server.serve_forever()

    def stop(self) -> None:
        self._server.shutdown()


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    port = _free_port()
    server = _ServerThread(port)
    server.start()
    url = f"http://127.0.0.1:{port}"

    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            if requests.get(f"{url}/health", timeout=0.5).status_code == 200:
                break
        except requests.RequestException:
            time.sleep(0.1)
    else:  # pragma: no cover - only on a broken environment
        raise RuntimeError("API did not become ready in time")

    yield url
    server.stop()


@pytest.fixture
def api(base_url: str) -> Iterator[ApiClient]:
    """Unauthenticated client."""
    client = ApiClient(base_url)
    yield client
    client.close()


@pytest.fixture
def auth_api(base_url: str) -> Iterator[ApiClient]:
    """Client that already holds a valid bearer token."""
    client = ApiClient(base_url)
    response = client.login(**VALID_USER)
    assert response.status_code == 200, "login fixture failed"
    yield client
    client.close()
