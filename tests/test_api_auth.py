import asyncio
from types import SimpleNamespace

from fastapi import Request
from fastapi.responses import Response
from pydantic import SecretStr

from app import main


def make_request(path, authorization=""):
    headers = [(b"authorization", authorization.encode())] if authorization else []
    scope = {"type": "http", "method": "GET", "path": path, "headers": headers}
    return Request(scope)


def test_protected_api_rejects_missing_or_wrong_key(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(local_ai_api_key=SecretStr("test-secret")),
    )

    async def call_next(_request):
        return Response("ok")

    missing = asyncio.run(main.require_local_api_key(make_request("/v1/models"), call_next))
    incorrect = asyncio.run(
        main.require_local_api_key(make_request("/v1/models", "Bearer wrong"), call_next)
    )

    assert missing.status_code == 401
    assert incorrect.status_code == 401


def test_protected_api_accepts_configured_bearer_key(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(local_ai_api_key=SecretStr("test-secret")),
    )

    async def call_next(_request):
        return Response("ok")

    response = asyncio.run(
        main.require_local_api_key(
            make_request("/v1/models", "Bearer test-secret"),
            call_next,
        )
    )

    assert response.status_code == 200


def test_protected_api_requires_key_configuration(monkeypatch):
    monkeypatch.setattr(
        main,
        "get_settings",
        lambda: SimpleNamespace(local_ai_api_key=None),
    )

    async def call_next(_request):
        return Response("should not run")

    response = asyncio.run(main.require_local_api_key(make_request("/v1/models"), call_next))

    assert response.status_code == 503
