# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Which failures are retried, and after how long (docs/11 section 2.2).

retried   connection errors, per-attempt timeouts, 408, 409 `idempotency_request_in_progress` /
          `resource_locked`, 429 (below), 500, 502, 503, 504
429       only `rate_limited` and `send_rate_restricted`, and only when Retry-After is missing
          (backoff) or at most 60 s; over 60 s they are raised at once. Every other 429 (the quota
          codes, an unknown code) is raised at once.
delay     Retry-After when given and at most 60 s, else uniform(0, min(8 s, 0.5 s * 2**attempt))

Every method is safe to retry: GET, PATCH and DELETE are idempotent and every POST carries an
Idempotency-Key that stays the same across the attempts of one call. Whether retries remain
(`max_retries`) is the caller's check.
"""

from __future__ import annotations

import random as _random
import time
from collections.abc import Callable
from dataclasses import dataclass

from reatch._errors import (
    APIConnectionError,
    APITimeoutError,
    RateLimitError,
    ReatchError,
    parse_retry_after,
)

RETRY_AFTER_CEILING = 60.0
BACKOFF_BASE = 0.5
BACKOFF_CAP = 8.0

_RETRIED_STATUSES = frozenset({408, 429, 500, 502, 503, 504})
_RETRIED_CONFLICTS = frozenset({"idempotency_request_in_progress", "resource_locked"})
_RETRIED_RATE_LIMITS = frozenset({"rate_limited", "send_rate_restricted"})


@dataclass(frozen=True)
class RetryDecision:
    retry: bool
    delay: float
    """Seconds to wait before the next attempt."""


_NO = RetryDecision(retry=False, delay=0.0)


def backoff(attempt: int, random: Callable[[], float] = _random.random) -> float:
    """Full-jitter exponential backoff after attempt `attempt` (0 = the first attempt)."""
    return random() * min(BACKOFF_CAP, BACKOFF_BASE * 2.0 ** min(attempt, 32))


def decide(
    attempt: int,
    error: ReatchError,
    *,
    random: Callable[[], float] = _random.random,
    now: float | None = None,
) -> RetryDecision:
    """Decide whether the failed attempt `attempt` (0-based) is retried. No I/O, no sleeping."""
    if isinstance(error, APIConnectionError | APITimeoutError):
        return RetryDecision(retry=True, delay=backoff(attempt, random))

    status, code = error.status, error.code
    if status not in _RETRIED_STATUSES and not (status == 409 and code in _RETRIED_CONFLICTS):
        return _NO

    if isinstance(error, RateLimitError):
        retry_after = error.retry_after
    else:
        header = error.headers.get("retry-after") if error.headers is not None else None
        retry_after = parse_retry_after(header, time.time() if now is None else now)
    if status == 429:
        if code not in _RETRIED_RATE_LIMITS:
            return _NO
        if retry_after is not None and retry_after > RETRY_AFTER_CEILING:
            return _NO
    if retry_after is not None and retry_after <= RETRY_AFTER_CEILING:
        return RetryDecision(retry=True, delay=retry_after)
    return RetryDecision(retry=True, delay=backoff(attempt, random))
