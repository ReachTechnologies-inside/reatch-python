# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""AsyncClient behaviour with no sync counterpart: the event loop is never blocked, cancellation
stops a call without a retry, and a list call sends nothing until awaited or iterated.

Not under tests/_async: scripts/unasync.py does not derive this file.
"""

from __future__ import annotations

import asyncio
import time

import httpx
import pytest

from reatch import _errors
from reatch._async import _core, _pagination
from reatch._async._client import AsyncClient
from reatch._generated.operations import OPERATIONS

KEY = "rch_test_0123456789abcdef"


def client_with(handler: httpx.MockTransport) -> AsyncClient:
    return AsyncClient(KEY, http_client=httpx.AsyncClient(transport=handler))


def unavailable(retry_after: str) -> httpx.Response:
    body = {"error": {"type": "api_error", "code": "service_unavailable", "message": "Down."}}
    return httpx.Response(503, json=body, headers={"Retry-After": retry_after})


@pytest.mark.anyio
async def test_async_backoff_uses_asyncio_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocking_sleep(seconds: float) -> None:
        raise AssertionError("time.sleep called from the async client")

    monkeypatch.setattr(time, "sleep", blocking_sleep)
    script = [unavailable("1"), httpx.Response(200, json={"id": "em_1"})]
    client = client_with(httpx.MockTransport(lambda request: script.pop(0)))

    ticks = 0

    async def ticker() -> None:
        nonlocal ticks
        while True:
            await asyncio.sleep(0.05)
            ticks += 1

    task = asyncio.create_task(ticker())
    try:
        data, _ = await _core.request(client, OPERATIONS["emails.get"], ("em_1",), None, None)
    finally:
        task.cancel()
    assert data == {"id": "em_1"}
    assert ticks >= 10  # the loop kept running during the 1 s Retry-After wait


@pytest.mark.anyio
async def test_cancel_aborts_without_retry() -> None:
    calls: list[httpx.Request] = []
    entered = asyncio.Event()

    async def hang(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        entered.set()
        await asyncio.Event().wait()
        raise AssertionError("unreachable")

    client = client_with(httpx.MockTransport(hang))
    task = asyncio.create_task(
        _core.request(client, OPERATIONS["emails.get"], ("em_1",), None, None)
    )
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert len(calls) == 1


@pytest.mark.anyio
async def test_cancel_during_backoff_aborts_without_retry() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return unavailable("30")

    client = client_with(httpx.MockTransport(handler))
    task = asyncio.create_task(
        _core.request(client, OPERATIONS["emails.get"], ("em_1",), None, None)
    )
    while not calls:
        await asyncio.sleep(0)
    await asyncio.sleep(0.05)  # now waiting out Retry-After
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert len(calls) == 1


@pytest.mark.anyio
async def test_own_timeout_is_api_timeout_error() -> None:
    """The SDK's own deadline is an APITimeoutError, never a CancelledError."""
    calls: list[httpx.Request] = []

    async def hang(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        await asyncio.Event().wait()
        raise AssertionError("unreachable")

    client = AsyncClient(
        KEY,
        timeout=0.05,
        max_retries=0,
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(hang)),
    )
    with pytest.raises(_errors.APITimeoutError):
        await _core.request(client, OPERATIONS["emails.get"], ("em_1",), None, None)
    assert len(calls) == 1
    current = asyncio.current_task()
    assert current is not None
    assert current.cancelling() == 0  # no cancellation leaked to the caller's task


@pytest.mark.anyio
async def test_pager_is_lazy() -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"object": "list", "data": [], "has_more": False})

    pager: _pagination.AsyncPager[dict[str, object]] = _pagination.paginate(
        client_with(httpx.MockTransport(handler)), OPERATIONS["emails.list"], (), None, None
    )
    await asyncio.sleep(0)
    assert calls == []
    page = await pager
    assert page.data == []
    assert len(calls) == 1
