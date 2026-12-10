# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""One HTTP attempt for the sync client (hand-written; twin of `reatch._async._transport`).

httpx bounds each blocking step (connect, write, every read) by `timeout`; the attempt deadline
(`time.monotonic()`) is checked once the headers are in and after every body chunk, so a body
that trickles in byte by byte still fails the attempt. A single stalled read is cut by httpx's
read timeout, so an attempt ends at most one `timeout` after its deadline.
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
