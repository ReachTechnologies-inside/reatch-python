# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""One HTTP attempt for the asyncio client (hand-written; `reatch._sync._transport` is its twin).

The whole attempt, response headers and body, runs under `asyncio.timeout`. When that deadline
fires, `asyncio.timeout` turns its own cancellation into `TimeoutError` (it counts the
cancellations it requested, `Task.uncancel`); a cancellation from outside the call is not its own
and propagates unchanged as `CancelledError`, which nothing here catches.
"""

from __future__ import annotations

import asyncio

import httpx

from reatch._errors import APIConnectionError, APITimeoutError
from reatch._response import RawResponse


async def send_once(http: httpx.AsyncClient, request: httpx.Request, timeout: float) -> RawResponse:
    """Send `request` once and read its body in full within `timeout` seconds."""
    # httpx's own timeouts (connect, read, write, pool) never fire before the attempt deadline,
    # whatever the caller's httpx client sets.
    request.extensions["timeout"] = httpx.Timeout(timeout).as_dict()
    try:
        async with asyncio.timeout(timeout):
            response = await http.send(request, stream=True)
            try:
                body = await response.aread()
            finally:
                await response.aclose()
    except (TimeoutError, httpx.TimeoutException) as exc:
        raise APITimeoutError(timeout) from exc
    except httpx.RequestError as exc:
        raise APIConnectionError() from exc
    return RawResponse(status=response.status_code, headers=response.headers, body=body)
