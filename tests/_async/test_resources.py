# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Every resource method: the operation it calls (HTTP method, path, body or query) and its
`with_response` twin; the batch body; the webhook namespace on the client."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from functools import reduce
from typing import Any

import httpx
import pytest

from reatch._async._client import AsyncClient
from reatch._generated.operations import OPERATIONS, OperationDef
from reatch._generated.types import BatchSendParams
from reatch._response import ResponseMeta
from reatch._webhooks import known_event

KEY = "rch_test_0123456789abcdef"
PAGE: dict[str, object] = {
    "object": "list",
    "data": [],
    "has_more": False,
    "next_cursor": None,
    "prev_cursor": None,
}


class Recorder:
    """A MockTransport handler: records the request, answers what the operation returns."""

    def __init__(self, op: OperationDef | None = None) -> None:
        self.op = op
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        headers = {"Reatch-Request-Id": "req_1"}
        if self.op is not None and self.op.response == "bytes":
            return httpx.Response(200, content=b"id,email\n", headers=headers)
        if self.op is not None and self.op.paged:
            return httpx.Response(200, json=PAGE, headers=headers)
        return httpx.Response(200, json={"id": "x_1"}, headers=headers)


def client_for(handler: Recorder) -> AsyncClient:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return AsyncClient(KEY, http_client=http)


def resolve_twin(client: AsyncClient, name: str) -> Any:
    """The twin of `emails.attachments.get`: `client.emails.with_response.attachments.get`."""
    parts = name.split(".")
    twin = getattr(client, parts[0]).with_response
    for part in parts[1:-1]:
        twin = getattr(twin, part)
    return getattr(twin, parts[-1])


def arguments(op: OperationDef) -> tuple[tuple[str, ...], dict[str, object] | None]:
    path = tuple(f"{name}_value" for name in op.path_params)
    if op.params_in == "body":
        return path, {"marker": "body", "nested": {"a": 1}}
    if op.params_in == "query":
        return path, {"limit": 7}
    return path, None


@pytest.mark.parametrize("twin", [False, True], ids=["main", "with_response"])
@pytest.mark.parametrize("name", sorted(OPERATIONS))
@pytest.mark.anyio
async def test_one_call_per_method(name: str, twin: bool) -> None:
    op = OPERATIONS[name]
    handler = Recorder(op)
    client = client_for(handler)
    path_args, params = arguments(op)
    method: Any = resolve_twin(client, name) if twin else reduce(getattr, name.split("."), client)

    result: Any = await method(*path_args, *([params] if params is not None else []))

    if twin:
        value, meta = result
        assert isinstance(meta, ResponseMeta)
        assert meta.status == 200
        assert meta.request_id == "req_1"
    else:
        value = result
    (request,) = handler.requests
    assert request.method == op.method
    expected_path = op.path
    for param, argument in zip(op.path_params, path_args, strict=True):
        expected_path = expected_path.replace("{" + param + "}", argument)
    assert request.url.path == "/v1" + expected_path
    if op.params_in == "body":
        assert json.loads(request.content) == params
    elif op.params_in == "query":
        assert request.url.params["limit"] == "7"
        assert request.content == b""
    else:
        assert request.content == b""
        assert not request.url.query
    if op.response == "bytes":
        assert value == b"id,email\n"
    elif op.paged:
        assert value.data == []  # the first page
    else:
        assert value == {"id": "x_1"}


@pytest.mark.anyio
async def test_batch_send_one_object() -> None:
    handler = Recorder()
    client = client_for(handler)
    body: BatchSendParams = {
        "emails": [
            {"from": "a@acme.eu", "to": "b@example.de", "subject": "1", "html": "<p>1</p>"},
            {"from": "a@acme.eu", "to": "c@example.de", "subject": "2", "html": "<p>2</p>"},
        ],
        "validation": "strict",
    }

    await client.batch.send(body)

    (request,) = handler.requests
    assert request.url.path == "/v1/emails/batch"
    assert json.loads(request.content) == body


@pytest.mark.anyio
async def test_paged_methods_accept_params_and_options() -> None:
    handler = Recorder(OPERATIONS["webhooks.deliveries.attempts.list"])
    client = client_for(handler)

    await client.webhooks.deliveries.attempts.list(
        "wh_1", "dl_1", {"limit": 3}, options={"timeout": 5.0}
    )

    (request,) = handler.requests
    assert request.url.path == "/v1/webhooks/wh_1/deliveries/dl_1/attempts"
    assert request.url.params["limit"] == "3"


@pytest.mark.anyio
async def test_delivery_payload_of_an_unknown_event_type_is_kept() -> None:
    """Stored payloads can be of an event type newer than this SDK: converted, never refused."""
    delivery = {
        "object": "webhook_delivery",
        "id": "dl_1",
        "event_id": "evt_9",
        "event_type": "future.thing",
        "status": "succeeded",
        "attempt_count": 1,
        "next_attempt_at": None,
        "created_at": "2026-12-09T10:00:00.000Z",
        "payload": {
            "id": "evt_9",
            "type": "future.thing",
            "created_at": "2026-12-09T09:59:58.412Z",
            "data": {"extra_field": [1, 2], "tags": {"createdAt": "2026-01-01T00:00:00Z"}},
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=delivery)

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = AsyncClient(KEY, http_client=http)

    got = await client.webhooks.deliveries.get("wh_1", "dl_1")

    payload: Any = got["payload"]
    assert payload["type"] == "future.thing"
    assert payload["data"]["extra_field"] == [1, 2]
    assert payload["data"]["tags"] == {"createdAt": "2026-01-01T00:00:00Z"}
    assert payload["created_at"] == datetime(2026, 12, 9, 9, 59, 58, 412000, tzinfo=UTC)
    assert known_event(payload) is None


@pytest.mark.anyio
async def test_path_arguments_are_percent_encoded() -> None:
    handler = Recorder()
    client = client_for(handler)

    await client.emails.get("a/b c")

    assert handler.requests[0].url.raw_path == b"/v1/emails/a%2Fb%20c"


@pytest.mark.anyio
async def test_namespaces_on_the_client() -> None:
    client = client_for(Recorder())

    for name in ("api_keys", "batch", "domains", "emails", "privacy", "suppressions", "usage"):
        assert hasattr(client, name)
        assert hasattr(getattr(client, name), "with_response")
    assert callable(client.webhooks.verify)
