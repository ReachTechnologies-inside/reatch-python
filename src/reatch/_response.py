# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Per-call request options, response metadata, and the raw response of one attempt."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict

import httpx


class RequestOptions(TypedDict, total=False):
    """Options for one call: `idempotency_key`, per-attempt `timeout` (seconds), `max_retries`."""

    idempotency_key: str
    timeout: float
    max_retries: int


@dataclass(frozen=True)
class ResponseMeta:
    """What came back besides the body."""

    status: int
    request_id: str | None
    idempotent_replayed: bool
    headers: httpx.Headers


@dataclass(frozen=True)
class RawResponse:
    """One HTTP response read in full, as a transport returns it (internal)."""

    status: int
    headers: httpx.Headers
    body: bytes
