# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
from __future__ import annotations

import math

import httpx
import pytest

from reatch import _errors as e
from reatch._retry import (
    BACKOFF_BASE,
    BACKOFF_CAP,
    RETRY_AFTER_CEILING,
    RetryDecision,
    decide,
)

NOW = 1_445_412_450.0


def err(status: int, code: str | None = None, retry_after: str | None = None) -> e.ReatchError:
    headers = httpx.Headers({"Retry-After": retry_after} if retry_after is not None else {})
    type_ = {
        400: "invalid_request_error",
        409: "conflict_error",
        429: "rate_limit_error",
    }.get(status, "api_error")
    return e.error_from_response(
        status,
        headers,
        b'{"error": {"type": "%s", "code": %s, "message": "m"}}'
        % (type_.encode(), b"null" if code is None else b'"%s"' % code.encode()),
        now=NOW,
    )


def test_constants() -> None:
    assert (RETRY_AFTER_CEILING, BACKOFF_BASE, BACKOFF_CAP) == (60.0, 0.5, 8.0)


@pytest.mark.parametrize("error", [e.APIConnectionError(), e.APITimeoutError(30.0)])
def test_connection_and_timeout_retry_with_backoff(error: e.ReatchError) -> None:
    d = decide(1, error, random=lambda: 0.5)
    assert d == RetryDecision(retry=True, delay=0.5)  # 0.5 * min(8, 0.5 * 2**1)


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (408, None),
        (409, "idempotency_request_in_progress"),
        (409, "resource_locked"),
        (429, "rate_limited"),
        (429, "send_rate_restricted"),
        (500, None),
        (502, None),
        (503, None),
        (504, None),
    ],
)
def test_retried_rows_backoff_without_retry_after(status: int, code: str | None) -> None:
    for attempt in range(8):
        d = decide(attempt, err(status, code), random=lambda: 1.0)
        assert d.retry
        assert d.delay == min(8.0, 0.5 * 2**attempt)
        assert decide(attempt, err(status, code), random=lambda: 0.0).delay == 0.0


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (400, "parameter_invalid"),
        (401, None),
        (403, None),
        (404, None),
        (409, "idempotency_key_reused"),
        (409, None),
        (422, None),
        (501, None),
        (505, None),
        (429, "daily_quota_exceeded"),
        (429, "monthly_quota_exceeded"),
        (429, "something_new"),
        (429, None),
    ],
)
def test_not_retried(status: int, code: str | None) -> None:
    assert decide(0, err(status, code), random=lambda: 0.5) == RetryDecision(False, 0.0)


def test_quota_never_retried_even_with_retry_after() -> None:
    assert not decide(0, err(429, "daily_quota_exceeded", "1")).retry


def test_backoff_range() -> None:
    for attempt in (0, 1, 4, 10, 5000):
        for _ in range(50):
            d = decide(attempt, err(503))
            assert 0.0 <= d.delay <= min(8.0, 0.5 * 2 ** min(attempt, 40))


def test_retry_after_60_retries_with_delay_60() -> None:
    d = decide(0, err(429, "rate_limited", "60"))
    assert d == RetryDecision(True, 60.0)


def test_retry_after_61_not_retried_error_carries_it() -> None:
    error = err(429, "rate_limited", "61")
    assert decide(0, error) == RetryDecision(False, 0.0)
    assert isinstance(error, e.RateLimitError)
    assert error.retry_after == 61
    s = err(429, "send_rate_restricted", "3600")
    assert not decide(0, s).retry
    assert isinstance(s, e.RateLimitError)
    assert s.retry_after == 3600


def test_retry_after_http_date() -> None:
    error = err(429, "rate_limited", "Wed, 21 Oct 2015 07:28:00 GMT")  # 30 s after NOW
    assert decide(0, error) == RetryDecision(True, 30.0)


def test_retry_after_zero() -> None:
    assert decide(3, err(429, "rate_limited", "0")) == RetryDecision(True, 0.0)


def test_retry_after_on_5xx_and_408_and_409() -> None:
    assert decide(0, err(503, None, "7"), now=NOW) == RetryDecision(True, 7.0)
    assert decide(0, err(408, None, "2"), now=NOW) == RetryDecision(True, 2.0)
    assert decide(0, err(409, "resource_locked", "1"), now=NOW) == RetryDecision(True, 1.0)
    # Over the ceiling on a non-429: back off instead of waiting
    d = decide(0, err(503, None, "600"), random=lambda: 1.0, now=NOW)
    assert d == RetryDecision(True, 0.5)


def test_malformed_retry_after_falls_back_to_backoff() -> None:
    assert decide(0, err(429, "rate_limited", "soon"), random=lambda: 1.0).delay == 0.5


def test_non_json_5xx_retried() -> None:
    error = e.error_from_response(502, httpx.Headers(), b"<html>")
    assert decide(0, error, random=lambda: 1.0) == RetryDecision(True, 0.5)


def test_oversized_retry_after_not_waited_for() -> None:
    """A Retry-After too long to convert is over the 60 s ceiling: no wait."""
    huge = "9" * 5000
    error = err(429, "rate_limited", huge)
    assert decide(0, error) == RetryDecision(False, 0.0)
    assert isinstance(error, e.RateLimitError)
    assert error.retry_after == math.inf
    d = decide(0, err(503, None, huge), random=lambda: 1.0, now=NOW)
    assert d == RetryDecision(True, 0.5)
