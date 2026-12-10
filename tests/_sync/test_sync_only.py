# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Client behaviour with no async counterpart: the per-attempt deadline while a body trickles in,
the blocking wait between attempts, and a list call that sends its first request at once.

Hand-written: scripts/unasync.py never writes or deletes this file.
"""

from __future__ import annotations

import time

import httpx
import pytest

from reatch import _errors
from reatch._generated.operations import OPERATIONS
from reatch._sync import _core, _pagination
from reatch._sync._client import Client
from tests.http_server import Reply, SlowServer

KEY = "rch_test_0123456789abcdef"


def test_trickling_body_times_out(slow_server: SlowServer) -> None:
    # Every byte arrives well within httpx's read timeout; the whole body would take 2.4 s.
    slow_server.replies = [Reply(body=b'{"id": "em_1"}' + b" " * 10, trickle=0.1)]
    client = Client(
        KEY,
        base_url=slow_server.url,
        timeout=0.5,
        max_retries=0,
        http_client=httpx.Client(trust_env=False),
    )
    started = time.monotonic()
    with pytest.raises(_errors.APITimeoutError):
        _core.request(client, OPERATIONS["emails.get"], ("em_1",), None, None)
    assert time.monotonic() - started < 1.2


def test_trickling_body_within_deadline(slow_server: SlowServer) -> None:
    slow_server.replies = [Reply(body=b'{"id": "em_1"}', trickle=0.01)]
    client = Client(
        KEY, base_url=slow_server.url, timeout=2.0, http_client=httpx.Client(trust_env=False)
    )
    data, _ = _core.request(client, OPERATIONS["emails.get"], ("em_1",), None, None)
    assert data == {"id": "em_1"}


def test_backoff_uses_time_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []
    monkeypatch.setattr(time, "sleep", waits.append)
    body = {"error": {"type": "api_error", "code": "service_unavailable", "message": "Down."}}
    script = [
        httpx.Response(503, json=body, headers={"Retry-After": "2"}),
        httpx.Response(200, json={"id": "em_1"}),
    ]
    http = httpx.Client(transport=httpx.MockTransport(lambda request: script.pop(0)))
    data, _ = _core.request(
        Client(KEY, http_client=http), OPERATIONS["emails.get"], ("em_1",), None, None
    )
    assert data == {"id": "em_1"}
    assert waits == [2.0]


def test_paginate_requests_first_page_at_once() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200, json={"object": "list", "data": [{"id": "em_1"}], "has_more": False}
        )

    client = Client(KEY, http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    page: _pagination.Page[dict[str, object]] = _pagination.paginate(
        client, OPERATIONS["emails.list"], (), None, None
    )
    assert len(calls) == 1
    assert page.data == [{"id": "em_1"}]
    assert [item["id"] for item in page] == ["em_1"]
    assert page.next_page() is None
    assert len(calls) == 1
