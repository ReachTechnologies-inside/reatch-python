# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The HTTP core: retries, Idempotency-Key, headers, URL, body and query, responses, the client."""

from __future__ import annotations

import copy
import json
import sys
import time
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime

import httpx
import pytest

from reatch import _errors
from reatch._async import _core
from reatch._async._client import AsyncClient
from reatch._generated.operations import OPERATIONS
from reatch._response import RequestOptions, ResponseMeta
from reatch._version import __version__
from tests.http_server import Reply, SlowServer

KEY = "rch_test_0123456789abcdef"


class Handler:
    """A MockTransport handler: answers from a script and records every request."""

    def __init__(self, *script: httpx.Response | Exception) -> None:
        self.script = list(script)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        step = self.script.pop(0) if self.script else httpx.Response(200, json={})
        if isinstance(step, Exception):
            raise step
        return step


def api_error(
    status: int, error_type: str, code: str, headers: dict[str, str] | None = None
) -> httpx.Response:
    body = {"error": {"type": error_type, "code": code, "message": f"{code}."}}
    return httpx.Response(status, json=body, headers=headers)


def unavailable() -> httpx.Response:
    return api_error(503, "api_error", "service_unavailable")


def mock_client(
    handler: Handler,
    *,
    api_key: str | None = KEY,
    base_url: str | None = None,
    max_retries: int = 2,
) -> AsyncClient:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return AsyncClient(api_key, base_url=base_url, max_retries=max_retries, http_client=http)


async def call(
    client: AsyncClient,
    name: str,
    path: tuple[str, ...] = (),
    params: Mapping[str, object] | None = None,
    options: RequestOptions | None = None,
) -> tuple[object, ResponseMeta]:
    return await _core.request(client, OPERATIONS[name], path, params, options)


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Replaces the wait between attempts; records the delays."""
    delays: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        delays.append(seconds)

    monkeypatch.setattr(_core, "_sleep", fake_sleep)
    return delays


SEND = {
    "from": "Lena <lena@acme.eu>",
    "to": "jonas@example.de",
    "subject": "Hi",
    "html": "<p>Hi</p>",
}


# Idempotency-Key ------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_same_idempotency_key_on_retries(sleeps: list[float]) -> None:
    handler = Handler(unavailable(), unavailable(), httpx.Response(201, json={"id": "em_1"}))
    client = mock_client(handler)
    await call(client, "emails.send", params=SEND)
    keys = [request.headers["Idempotency-Key"] for request in handler.requests]
    assert len(keys) == 3
    assert len(set(keys)) == 1
    assert uuid.UUID(keys[0]).version == 4

    await call(client, "emails.send", params=SEND)
    assert handler.requests[3].headers["Idempotency-Key"] != keys[0]  # a new logical call


@pytest.mark.anyio
async def test_caller_key_verbatim(sleeps: list[float]) -> None:
    handler = Handler(unavailable(), httpx.Response(201, json={"id": "em_1"}))
    client = mock_client(handler)
    await call(client, "emails.send", params=SEND, options={"idempotency_key": "invoice-1042"})
    assert [r.headers["Idempotency-Key"] for r in handler.requests] == ["invoice-1042"] * 2


@pytest.mark.anyio
async def test_no_key_on_get_patch_delete() -> None:
    handler = Handler()
    client = mock_client(handler)
    await call(client, "emails.get", ("em_1",))
    await call(client, "emails.update", ("em_1",), {"scheduled_at": "2026-12-24T09:00:00Z"})
    await call(client, "api_keys.delete", ("key_1",))
    assert [r.method for r in handler.requests] == ["GET", "PATCH", "DELETE"]
    assert all("Idempotency-Key" not in r.headers for r in handler.requests)


@pytest.mark.anyio
async def test_key_on_post_without_body() -> None:
    handler = Handler()
    await call(mock_client(handler), "emails.cancel", ("em_1",))
    assert handler.requests[0].method == "POST"
    assert handler.requests[0].content == b""
    assert uuid.UUID(handler.requests[0].headers["Idempotency-Key"]).version == 4


# Retries ----------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_retry_then_success(sleeps: list[float]) -> None:
    handler = Handler(unavailable(), httpx.Response(201, json={"id": "em_1"}))
    data, meta = await call(mock_client(handler), "emails.send", params=SEND)
    assert data == {"id": "em_1"}
    assert meta.status == 201
    assert len(handler.requests) == 2
    assert len(sleeps) == 1
    assert 0.0 <= sleeps[0] <= 0.5  # backoff after attempt 0: uniform(0, 0.5)


@pytest.mark.anyio
async def test_retry_after_used(sleeps: list[float]) -> None:
    limited = api_error(429, "rate_limit_error", "rate_limited", {"Retry-After": "1"})
    handler = Handler(limited, httpx.Response(200, json={"id": "em_1"}))
    await call(mock_client(handler), "emails.get", ("em_1",))
    assert sleeps == [1.0]


@pytest.mark.anyio
async def test_retry_after_over_60s_raised_at_once(sleeps: list[float]) -> None:
    limited = api_error(429, "rate_limit_error", "rate_limited", {"Retry-After": "61"})
    handler = Handler(limited)
    with pytest.raises(_errors.RateLimitError) as caught:
        await call(mock_client(handler), "emails.get", ("em_1",))
    assert caught.value.retry_after == 61.0
    assert len(handler.requests) == 1
    assert sleeps == []


@pytest.mark.anyio
async def test_max_retries_zero(sleeps: list[float]) -> None:
    handler = Handler(unavailable())
    with pytest.raises(_errors.APIError) as caught:
        await call(mock_client(handler, max_retries=0), "emails.get", ("em_1",))
    assert caught.value.status == 503
    assert len(handler.requests) == 1

    handler = Handler(unavailable())
    with pytest.raises(_errors.APIError):
        await call(mock_client(handler), "emails.get", ("em_1",), options={"max_retries": 0})
    assert len(handler.requests) == 1
    assert sleeps == []


@pytest.mark.anyio
async def test_retries_exhausted_raise_last_error(sleeps: list[float]) -> None:
    handler = Handler(unavailable(), unavailable(), unavailable(), unavailable())
    with pytest.raises(_errors.APIError):
        await call(mock_client(handler), "emails.get", ("em_1",))
    assert len(handler.requests) == 3  # the first attempt and max_retries=2 retries
    assert len(sleeps) == 2


@pytest.mark.anyio
async def test_not_retried_error_raised_at_once(sleeps: list[float]) -> None:
    handler = Handler(api_error(404, "not_found_error", "email_not_found"))
    with pytest.raises(_errors.NotFoundError):
        await call(mock_client(handler), "emails.get", ("em_1",))
    assert len(handler.requests) == 1
    assert sleeps == []


@pytest.mark.anyio
async def test_per_attempt_timeout_then_retry(slow_server: SlowServer, sleeps: list[float]) -> None:
    slow_server.replies = [Reply(delay=2.0), Reply(status=201, body=b'{"id": "em_1"}')]
    http = httpx.AsyncClient(trust_env=False)
    client = AsyncClient(KEY, base_url=slow_server.url, timeout=0.2, http_client=http)
    started = time.monotonic()
    data, _ = await call(client, "emails.send", params=SEND)
    assert data == {"id": "em_1"}
    assert time.monotonic() - started < 1.5
    assert len(slow_server.request_lines) == 2
    assert len(sleeps) == 1


@pytest.mark.anyio
async def test_timeout_of_last_attempt_raised(slow_server: SlowServer) -> None:
    slow_server.replies = [Reply(delay=2.0)]
    http = httpx.AsyncClient(trust_env=False)
    client = AsyncClient(KEY, base_url=slow_server.url, max_retries=0, http_client=http)
    with pytest.raises(_errors.APITimeoutError) as caught:
        await call(client, "emails.get", ("em_1",), options={"timeout": 0.2})
    assert str(caught.value) == "Request timed out after 0.2 seconds."


@pytest.mark.anyio
async def test_connection_error_retried(sleeps: list[float]) -> None:
    handler = Handler(httpx.ConnectError("refused"), httpx.Response(200, json={"id": "em_1"}))
    data, _ = await call(mock_client(handler), "emails.get", ("em_1",))
    assert data == {"id": "em_1"}
    assert len(handler.requests) == 2

    refused = httpx.ConnectError("refused")
    handler = Handler(refused, refused, refused)
    with pytest.raises(_errors.APIConnectionError) as caught:
        await call(mock_client(handler), "emails.get", ("em_1",))
    assert caught.value.__cause__ is refused
    assert len(handler.requests) == 3


# Before any request -----------------------------------------------------------------------------


@pytest.mark.anyio
async def test_no_request_without_key() -> None:
    handler = Handler()
    client = mock_client(handler, api_key=None)
    with pytest.raises(_errors.ConfigurationError, match="REATCH_API_KEY"):
        await call(client, "emails.get", ("em_1",))
    assert handler.requests == []


@pytest.mark.anyio
async def test_no_request_on_naive_datetime() -> None:
    handler = Handler()
    params: dict[str, object] = {**SEND, "scheduled_at": datetime(2026, 12, 24, 9, 0)}
    before = copy.deepcopy(params)
    with pytest.raises(TypeError, match="naive datetime"):
        await call(mock_client(handler), "emails.send", params=params)
    assert handler.requests == []
    assert params == before


@pytest.mark.anyio
async def test_bad_options_rejected_before_request() -> None:
    handler = Handler()
    client = mock_client(handler)
    with pytest.raises(_errors.ConfigurationError, match="timeout"):
        await call(client, "emails.get", ("em_1",), options={"timeout": 0})
    with pytest.raises(_errors.ConfigurationError, match="max_retries"):
        await call(client, "emails.get", ("em_1",), options={"max_retries": -1})
    assert handler.requests == []


@pytest.mark.anyio
@pytest.mark.parametrize("bad", ["", ".", ".."])
async def test_bad_path_argument_rejected(bad: str) -> None:
    handler = Handler()
    with pytest.raises(TypeError, match="id"):
        await call(mock_client(handler), "emails.get", (bad,))
    assert handler.requests == []


# Request shape ----------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_user_agent() -> None:
    handler = Handler()
    await call(mock_client(handler), "emails.get", ("em_1",))
    python = "{}.{}.{}".format(*sys.version_info[:3])
    assert (
        handler.requests[0].headers["User-Agent"] == f"reatch-python/{__version__} python/{python}"
    )
    assert handler.requests[0].headers["Authorization"] == f"Bearer {KEY}"
    assert handler.requests[0].headers["Accept"] == "application/json"


@pytest.mark.anyio
async def test_url_prefix_and_v1() -> None:
    handler = Handler()
    await call(mock_client(handler), "emails.attachments.get", ("em_1", "att_1"))
    proxied = mock_client(handler, base_url="https://proxy.internal/reatch/")
    await call(proxied, "emails.get", ("a/b c?d",))
    urls = [str(r.url) for r in handler.requests]
    assert urls == [
        "https://api.reatch.eu/v1/emails/em_1/attachments/att_1",
        "https://proxy.internal/reatch/v1/emails/a%2Fb%20c%3Fd",
    ]


@pytest.mark.anyio
async def test_json_body_converted() -> None:
    handler = Handler(httpx.Response(201, json={"id": "em_1"}))
    params: dict[str, object] = {
        **SEND,
        "scheduled_at": datetime(2026, 12, 24, 9, 0, tzinfo=UTC),
        "tags": {"userId": "1"},
    }
    before = copy.deepcopy(params)
    await call(mock_client(handler), "emails.send", params=params)
    request = handler.requests[0]
    assert request.headers["Content-Type"] == "application/json"
    assert json.loads(request.content) == {
        **SEND,
        "scheduled_at": "2026-12-24T09:00:00.000Z",
        "tags": {"userId": "1"},
    }
    assert params == before


@pytest.mark.anyio
async def test_query_encoded() -> None:
    handler = Handler(httpx.Response(200, json={"object": "list", "data": [], "has_more": False}))
    params: dict[str, object] = {
        "limit": 10,
        "created_after": datetime(2026, 12, 1, tzinfo=UTC),
        "tag": {"plan": "pro", "user id": "7"},
        "status": None,
    }
    await call(mock_client(handler), "emails.list", params=params)
    query = handler.requests[0].url.params
    assert sorted(query.multi_items()) == [
        ("created_after", "2026-12-01T00:00:00.000Z"),
        ("limit", "10"),
        ("tag[plan]", "pro"),
        ("tag[user id]", "7"),
    ]
    assert handler.requests[0].content == b""


@pytest.mark.anyio
async def test_query_booleans_and_lists() -> None:
    handler = Handler()
    await call(mock_client(handler), "webhooks.list", params={"flag": True, "ids": ["a", "b"]})
    assert handler.requests[0].url.params.multi_items() == [
        ("flag", "true"),
        ("ids", "a"),
        ("ids", "b"),
    ]


@pytest.mark.anyio
async def test_query_object_value_rejected() -> None:
    handler = Handler()
    with pytest.raises(TypeError, match="limit"):
        await call(mock_client(handler), "webhooks.list", params={"limit": object()})
    assert handler.requests == []


# Responses --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_response_converted() -> None:
    email = {"id": "em_1", "created_at": "2026-12-10T10:00:00Z", "tags": {"at": "2026-12-10"}}
    handler = Handler(httpx.Response(200, json=email))
    data, _ = await call(mock_client(handler), "emails.get", ("em_1",))
    assert data == {
        "id": "em_1",
        "created_at": datetime(2026, 12, 10, 10, tzinfo=UTC),
        "tags": {"at": "2026-12-10"},
    }


@pytest.mark.anyio
async def test_bytes_response() -> None:
    handler = Handler(
        httpx.Response(200, content=b"a,b\n1,2\n", headers={"Content-Type": "text/csv"})
    )
    data, meta = await call(mock_client(handler), "privacy.exports.download", ("exp_1",))
    assert data == b"a,b\n1,2\n"
    assert meta.status == 200
    assert handler.requests[0].headers["Accept"] == "*/*"


@pytest.mark.anyio
async def test_empty_success_body_is_none() -> None:
    handler = Handler(httpx.Response(204))
    data, meta = await call(mock_client(handler), "suppressions.delete", ("sup_1",))
    assert data is None
    assert meta.status == 204


@pytest.mark.anyio
async def test_non_json_success_body(sleeps: list[float]) -> None:
    handler = Handler(
        httpx.Response(200, content=b"<html>", headers={"Reatch-Request-Id": "req_9"})
    )
    with pytest.raises(_errors.APIError) as caught:
        await call(mock_client(handler), "emails.get", ("em_1",))
    assert caught.value.code == "invalid_response"
    assert caught.value.request_id == "req_9"
    assert len(handler.requests) == 1


@pytest.mark.anyio
async def test_meta_fields() -> None:
    headers = {"Reatch-Request-Id": "req_123", "Idempotent-Replayed": "true", "X-Other": "1"}
    handler = Handler(
        httpx.Response(201, json={"id": "em_1"}, headers=headers), httpx.Response(200, json={})
    )
    client = mock_client(handler)
    _, meta = await call(client, "emails.send", params=SEND)
    assert meta.status == 201
    assert meta.request_id == "req_123"
    assert meta.idempotent_replayed is True
    assert isinstance(meta.headers, httpx.Headers)
    assert meta.headers["x-other"] == "1"

    _, meta = await call(client, "emails.get", ("em_1",))
    assert (meta.request_id, meta.idempotent_replayed) == (None, False)


# The client -------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_default_http_client_trusts_env(
    slow_server: SlowServer, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("NO_PROXY", "no_proxy", "ALL_PROXY", "all_proxy", "http_proxy"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HTTP_PROXY", slow_server.url)
    async with AsyncClient(KEY, base_url="http://api.example.test") as client:
        await call(client, "emails.get", ("em_1",))
    assert slow_server.request_lines == ["GET http://api.example.test/v1/emails/em_1 HTTP/1.1"]


@pytest.mark.anyio
async def test_user_http_client_not_closed() -> None:
    handler = Handler()
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    async with AsyncClient(KEY, http_client=http) as client:
        await call(client, "emails.get", ("em_1",))
    assert not http.is_closed

    other = AsyncClient(KEY, http_client=http)
    await other.aclose()
    assert not http.is_closed
    await call(other, "emails.get", ("em_1",))
    assert len(handler.requests) == 2
    await http.aclose()


@pytest.mark.anyio
async def test_own_http_client_closed() -> None:
    client = AsyncClient(KEY)
    await client.aclose()
    with pytest.raises(RuntimeError, match="closed"):
        await call(client, "emails.get", ("em_1",))


def test_mode_and_repr() -> None:
    assert AsyncClient("rch_live_secret").mode == "live"
    assert AsyncClient("rch_test_secret").mode == "test"
    assert AsyncClient().mode is None
    client = AsyncClient("rch_test_secret", base_url="https://proxy.internal")
    assert "secret" not in repr(client)
    assert "secret" not in str(client)
    assert "https://proxy.internal/v1" in repr(client)
