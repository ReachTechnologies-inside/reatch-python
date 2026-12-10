# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""One HTTP attempt for the sync client (hand-written; twin of `reatch._async._transport`).

A blocking call cannot be cut from outside, so the bound is softer than the async twin's single
`asyncio.timeout`. httpx bounds each blocking step (pool wait, connect, every write, every read)
by `timeout`; the attempt deadline (`time.monotonic()`) is checked once the headers are in and
after every body chunk, so a body that trickles in byte by byte still fails the attempt, at most
one `timeout` after the deadline (a stalled read is cut by httpx's read timeout). Before the
headers are in there is no overall bound: pool wait, connect, the writes and the header reads can
each take up to `timeout`, and a server that sends its headers byte by byte can hold the attempt
longer still.
"""

from __future__ import annotations

import time

import httpx

from reatch._errors import APIConnectionError, APITimeoutError
from reatch._response import RawResponse


def send_once(http: httpx.Client, request: httpx.Request, timeout: float) -> RawResponse:
    """Send `request` once and read its body in full within `timeout` seconds."""
    deadline = time.monotonic() + timeout
    request.extensions["timeout"] = httpx.Timeout(timeout).as_dict()
    try:
        response = http.send(request, stream=True)
        try:
            _check_deadline(deadline, timeout)
            chunks: list[bytes] = []
            for chunk in response.iter_bytes():
                chunks.append(chunk)
                _check_deadline(deadline, timeout)
        finally:
            response.close()
    except httpx.TimeoutException as exc:
        raise APITimeoutError(timeout) from exc
    except httpx.RequestError as exc:
        raise APIConnectionError() from exc
    return RawResponse(status=response.status_code, headers=response.headers, body=b"".join(chunks))


def _check_deadline(deadline: float, timeout: float) -> None:
    if time.monotonic() > deadline:
        raise APITimeoutError(timeout)
