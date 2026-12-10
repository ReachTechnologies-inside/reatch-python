# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Typed errors (docs/11 section 2.5): one class per API error `type`, two subclasses of
`RateLimitError` by `code`, and the client-side classes. Customer code branches on `code`.

No error carries the API key: `str()` and `repr()` show the message only.
"""

from __future__ import annotations

import json
import math
import re
import time
from email.utils import parsedate_to_datetime
from typing import Any, Literal, cast

import httpx

_DELAY_SECONDS = re.compile(r"[0-9]+", re.ASCII)
# More significant digits than this (about 31 million years) is read as infinity: bounded before
# int(), which refuses over 4300 digits, and float(), which overflows past 308.
_MAX_DELAY_DIGITS = 15


class ReatchError(Exception):
    """The base class of every error the SDK raises.

    An error `type` this SDK does not know is a plain `ReatchError`.
    """

    status: int | None
    """The HTTP status, or `None` when no response was received."""
    type: str | None
    """The API error `type` (`invalid_request_error`, ...)."""
    code: str | None
    """The API error `code` (`parameter_invalid`, `rate_limited`, ...): branch on this."""
    message: str
    param: str | None
    """The request field the error is about, when there is one."""
    details: Any
    """Extra detail from the API: a list of field errors, or an object (rate-limit tiers)."""
    request_id: str | None
    docs_url: str | None
    headers: httpx.Headers | None
    """The response headers, including the rate-limit and quota headers."""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        type: str | None = None,
        code: str | None = None,
        param: str | None = None,
        details: Any = None,
        request_id: str | None = None,
        docs_url: str | None = None,
        headers: httpx.Headers | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status = status
        self.type = type
        self.code = code
        self.param = param
        self.details = details
        self.request_id = request_id
        self.docs_url = docs_url
        self.headers = headers


class InvalidRequestError(ReatchError):
    """`invalid_request_error`: the request was refused as sent (400, 413, 415, 422, ...)."""


class AuthenticationError(ReatchError):
    """`authentication_error`: the API key is missing, invalid or revoked."""


class PermissionDeniedError(ReatchError):
    """`permission_error`: the key may not do this."""


class NotFoundError(ReatchError):
    """`not_found_error`."""


class ConflictError(ReatchError):
    """`conflict_error`."""


class RateLimitError(ReatchError):
    """`rate_limit_error`. `retry_after` is the `Retry-After` header in seconds, or `None`.

    A header too long to convert gives `math.inf`.
    """

    retry_after: float | None

    def __init__(
        self,
        message: str,
        *,
        retry_after: float | None = None,
        status: int | None = None,
        type: str | None = None,
        code: str | None = None,
        param: str | None = None,
        details: Any = None,
        request_id: str | None = None,
        docs_url: str | None = None,
        headers: httpx.Headers | None = None,
    ) -> None:
        super().__init__(
            message,
            status=status,
            type=type,
            code=code,
            param=param,
            details=details,
            request_id=request_id,
            docs_url=docs_url,
            headers=headers,
        )
        self.retry_after = retry_after


class SendRateRestrictedError(RateLimitError):
    """`rate_limit_error` with code `send_rate_restricted`: the sending cap of the trust tier."""

    tier: str | None
    window: str | None
    limit: int | None

    def __init__(self, message: str, **fields: Any) -> None:
        super().__init__(message, **fields)
        details = _as_dict(self.details) or {}
        tier, window, limit = details.get("tier"), details.get("window"), details.get("limit")
        self.tier = tier if isinstance(tier, str) else None
        self.window = window if isinstance(window, str) else None
        self.limit = limit if isinstance(limit, int) and not isinstance(limit, bool) else None


class QuotaExceededError(RateLimitError):
    """`rate_limit_error` with code `daily_quota_exceeded` or `monthly_quota_exceeded`.

    Never retried: waiting does not help before the quota resets or the plan changes, so
    `retry_after` is always `None`.
    """

    period: Literal["daily", "monthly"]

    def __init__(self, message: str, **fields: Any) -> None:
        fields["retry_after"] = None
        super().__init__(message, **fields)
        self.period = "daily" if self.code == "daily_quota_exceeded" else "monthly"


class APIError(ReatchError):
    """`api_error`, and any response that is not a re@ch error (code `invalid_response`)."""


class APIConnectionError(ReatchError):
    """The request could not be sent or its response could not be read (DNS, refused, reset)."""

    def __init__(
        self,
        message: str = "Connection error: the request did not complete.",
        *,
        cause: BaseException | None = None,
    ) -> None:
        super().__init__(message)
        if cause is not None:
            self.__cause__ = cause


class APITimeoutError(ReatchError):
    """The last attempt took longer than the per-attempt timeout.

    Built from the timeout in seconds, or from a ready message: `pickle`, `copy` and task queues
    rebuild an error as `cls(*error.args)`, which passes the message.
    """

    def __init__(self, timeout: float | str, *, cause: BaseException | None = None) -> None:
        super().__init__(
            timeout if isinstance(timeout, str) else f"Request timed out after {timeout:g} seconds."
        )
        if cause is not None:
            self.__cause__ = cause


class WebhookVerificationError(ReatchError):
    """A webhook signature, timestamp or header is invalid."""


class ConfigurationError(ReatchError):
    """The client is configured wrongly (no API key, a base URL that is not an http(s) URL)."""


QUOTA_CODES = frozenset({"daily_quota_exceeded", "monthly_quota_exceeded"})

_CLASS_BY_TYPE: dict[str, type[ReatchError]] = {
    "invalid_request_error": InvalidRequestError,
    "authentication_error": AuthenticationError,
    "permission_error": PermissionDeniedError,
    "not_found_error": NotFoundError,
    "conflict_error": ConflictError,
    "api_error": APIError,
}


def parse_retry_after(value: str | None, now: float) -> float | None:
    """Parse a `Retry-After` header: delay-seconds or an HTTP date (RFC 9110 section 10.2.3).

    `now` is the current time in epoch seconds. Returns seconds (an HTTP date is rounded up to
    whole seconds from `now`), never negative, or `None` when missing or malformed. Delay-seconds
    too long to convert are `math.inf`: over every ceiling, so never waited for.
    """
    if value is None:
        return None
    text = value.strip()
    if _DELAY_SECONDS.fullmatch(text):
        digits = text.lstrip("0")
        return math.inf if len(digits) > _MAX_DELAY_DIGITS else float(int(digits or "0"))
    if not re.search(r"[a-z]", text, re.IGNORECASE):
        return None  # "-3", "1.5": neither delay-seconds nor a date
    try:
        when = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None  # OverflowError: a year or an hour too large for a datetime
    if when.tzinfo is None:
        return None
    return float(max(0, math.ceil(when.timestamp() - now)))


def _as_dict(value: object) -> dict[str, object] | None:
    return cast("dict[str, object]", value) if isinstance(value, dict) else None


def _str_or_none(value: object) -> str | None:
    return value if isinstance(value, str) else None


def error_from_response(
    status: int, headers: httpx.Headers, body: bytes, *, now: float | None = None
) -> ReatchError:
    """Build the error for a non-2xx response from its status, headers and body."""
    try:
        parsed: object = json.loads(body)
    except ValueError:
        parsed = None
    body_dict = _as_dict(parsed)
    error = _as_dict(body_dict.get("error")) if body_dict is not None else None
    header_request_id = headers.get("reatch-request-id")
    if error is None or not isinstance(error.get("type"), str):
        content_type = (headers.get("content-type") or "").split(";")[
            0
        ].strip() or "no content type"
        return APIError(
            f"The API answered {status} with a body that is not a re@ch error ({content_type}).",
            status=status,
            code="invalid_response",
            request_id=header_request_id,
            headers=headers,
        )

    error_type = cast(str, error["type"])
    code = _str_or_none(error.get("code"))
    message = _str_or_none(error.get("message")) or f"The API answered {status} ({error_type})."
    fields: dict[str, Any] = {
        "status": status,
        "type": error_type,
        "code": code,
        "param": _str_or_none(error.get("param")),
        "details": error.get("details"),
        "request_id": _str_or_none(error.get("request_id")) or header_request_id,
        "docs_url": _str_or_none(error.get("docs_url")),
        "headers": headers,
    }
    if error_type == "rate_limit_error":
        if code in QUOTA_CODES:
            return QuotaExceededError(message, **fields)
        retry_after = parse_retry_after(
            headers.get("retry-after"), time.time() if now is None else now
        )
        if code == "send_rate_restricted":
            return SendRateRestrictedError(message, retry_after=retry_after, **fields)
        return RateLimitError(message, retry_after=retry_after, **fields)
    return _CLASS_BY_TYPE.get(error_type, ReatchError)(message, **fields)
