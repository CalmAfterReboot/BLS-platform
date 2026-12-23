"""Adversarial tests for the gateway's API-key middleware.

The app is built the way the container builds it: from ``BLS_API_KEYS`` at
import time. Requests go to a path that no route serves, so a request that gets
past authentication returns 404 and one that does not returns 401 or 403.
"""

import importlib

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

UNROUTED = "/v1/unrouted"


def build_client(monkeypatch: pytest.MonkeyPatch, api_keys: str | None) -> TestClient:
    if api_keys is None:
        monkeypatch.delenv("BLS_API_KEYS", raising=False)
    else:
        monkeypatch.setenv("BLS_API_KEYS", api_keys)
    auth = importlib.reload(importlib.import_module("middleware.auth"))

    app = FastAPI()
    app.add_middleware(auth.APIKeyMiddleware)

    @app.get("/healthz")
    async def health():
        return {"status": "ok"}

    return TestClient(app)


def status(client: TestClient, authorization: bytes | None) -> int:
    headers = {} if authorization is None else {"Authorization": authorization}
    return client.get(UNROUTED, headers=headers).status_code


@pytest.mark.parametrize("api_keys", [None, "", " ", ",", " , ,"])
def test_refuses_to_start_without_a_key(monkeypatch, api_keys):
    with pytest.raises(RuntimeError, match="BLS_API_KEYS"):
        with build_client(monkeypatch, api_keys) as client:
            client.get("/healthz")


@pytest.mark.parametrize("api_keys", ["alpha,", ",alpha", "alpha,,beta", "alpha, "])
@pytest.mark.parametrize("header", [b"Bearer ", b"Bearer   ", b"Bearer \xa0", b"Bearer \x85"])
def test_blank_token_is_rejected_when_the_key_list_has_blanks(monkeypatch, api_keys, header):
    assert status(build_client(monkeypatch, api_keys), header) in (401, 403)


@pytest.mark.parametrize("token", [b"alpha", b"beta"])
def test_every_configured_key_is_accepted(monkeypatch, token):
    client = build_client(monkeypatch, "alpha, beta\n")
    assert status(client, b"Bearer " + token) == 404


@pytest.mark.parametrize(
    "token", [b"alph", b"alphaa", b"ALPHA", b"alpha,beta", b",", b"alph\xe9", b"\xff"]
)
def test_wrong_token_is_rejected(monkeypatch, token):
    assert status(build_client(monkeypatch, "alpha,beta"), b"Bearer " + token) == 403


@pytest.mark.parametrize("header", [None, b"", b"alpha", b"Basic alpha"])
def test_missing_bearer_scheme_is_rejected(monkeypatch, header):
    assert status(build_client(monkeypatch, "alpha"), header) == 401


def test_health_check_needs_no_key(monkeypatch):
    assert build_client(monkeypatch, "alpha").get("/healthz").status_code == 200


def test_metrics_need_no_key(monkeypatch):
    # No route serves it in this app, so 404 means it got past authentication.
    assert build_client(monkeypatch, "alpha").get("/metrics").status_code == 404


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_description_needs_a_key(monkeypatch, path):
    client = build_client(monkeypatch, "alpha")
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer alpha"}).status_code == 200
