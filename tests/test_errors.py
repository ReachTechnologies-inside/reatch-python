# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
from __future__ import annotations

import copy
import json
import math
import pickle

import httpx
import pytest

from reatch import _errors as e


def body(**error: object) -> bytes:
    return json.dumps({"error": error}).encode()


def build(
    status: int, headers: dict[str, str] | None = None, raw: bytes = b"", now: float = 1000.0
) -> e.ReatchError:
    return e.error_from_response(status, httpx.Headers(headers or {}), raw, now=now)


@pytest.mark.parametrize(
    ("type_", "cls", "status"),
    [
        ("invalid_request_error", e.InvalidRequestError, 400),
        ("authentication_error", e.AuthenticationError, 401),
        ("permission_error", e.PermissionDeniedError, 403),
        ("not_found_error", e.NotFoundError, 404),
        ("conflict_error", e.ConflictError, 409),
        ("rate_limit_error", e.RateLimitError, 429),
        ("api_error", e.APIError, 500),
    ],
)
def test_type_maps_to_class(type_: str, cls: type[e.ReatchError], status: int) -> None:
    err = build(status, raw=body(type=type_, code="x", message="m"))
    assert type(err) is cls
    assert isinstance(err, e.ReatchError)
    assert (err.status, err.type, err.code, err.message) == (status, type_, "x", "m")
    assert str(err) == "m"


def test_unknown_type_is_base_error() -> None:
    err = build(418, raw=body(type="teapot_error", code="c", message="m"))
    assert type(err) is e.ReatchError
    assert err.type == "teapot_error"


def test_fields_and_request_id() -> None:
    err = build(
        400,
        {"Reatch-Request-Id": "req_h"},
        body(
            type="invalid_request_error",
            code="parameter_invalid",
            message="bad",
            param="to",
            details=[{"field": "to"}],
            docs_url="https://docs.example/x",
        ),
    )
    assert err.param == "to"
    assert err.details == [{"field": "to"}]
    assert err.docs_url == "https://docs.example/x"
    assert err.request_id == "req_h"
    assert err.headers is not None
    assert (
        build(
            400,
            {"Reatch-Request-Id": "req_h"},
            body(type="invalid_request_error", message="m", request_id="req_b"),
        ).request_id
        == "req_b"
    )


def test_send_rate_restricted() -> None:
    err = build(
        429,
        {"Retry-After": "12"},
        body(
            type="rate_limit_error",
            code="send_rate_restricted",
            message="m",
            details={"tier": "new", "window": "hour", "limit": 50},
        ),
    )
    assert isinstance(err, e.SendRateRestrictedError)
    assert isinstance(err, e.RateLimitError)
    assert (err.tier, err.window, err.limit, err.retry_after) == ("new", "hour", 50, 12.0)


def test_send_rate_restricted_odd_details() -> None:
    err = build(
        429,
        raw=body(type="rate_limit_error", code="send_rate_restricted", message="m", details=[1]),
    )
    assert isinstance(err, e.SendRateRestrictedError)
    assert (err.tier, err.window, err.limit) == (None, None, None)


@pytest.mark.parametrize(
    ("code", "period"), [("daily_quota_exceeded", "daily"), ("monthly_quota_exceeded", "monthly")]
)
def test_quota(code: str, period: str) -> None:
    err = build(429, {"Retry-After": "30"}, body(type="rate_limit_error", code=code, message="m"))
    assert isinstance(err, e.QuotaExceededError)
    assert isinstance(err, e.RateLimitError)
    assert err.period == period
    assert err.retry_after is None


def test_rate_limited_retry_after() -> None:
    err = build(
        429, {"Retry-After": "61"}, body(type="rate_limit_error", code="rate_limited", message="m")
    )
    assert type(err) is e.RateLimitError
    assert err.retry_after == 61.0


def test_non_json_body() -> None:
    err = build(
        502,
        {"Content-Type": "text/html; charset=utf-8", "Reatch-Request-Id": "r"},
        b"<html>bad gateway</html>",
    )
    assert type(err) is e.APIError
    assert (err.status, err.code, err.request_id) == (502, "invalid_response", "r")
    assert "text/html" in err.message


@pytest.mark.parametrize(
    "raw", [b"", b"[]", b'{"error": "x"}', b'{"error": {"code": "c"}}', b"\xff"]
)
def test_not_a_reatch_error_body(raw: bytes) -> None:
    err = build(500, raw=raw)
    assert type(err) is e.APIError
    assert err.code == "invalid_response"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, None),
        ("0", 0.0),
        ("120", 120.0),
        (" 7 ", 7.0),
        ("-3", None),
        ("1.5", None),
        ("", None),
        ("soon", None),
        ("Wed, 21 Oct 2015 07:28:00 GMT", 0.0),  # past: never negative
    ],
)
def test_parse_retry_after(value: str | None, expected: float | None) -> None:
    assert e.parse_retry_after(value, 1_900_000_000.0) == expected


def test_parse_retry_after_http_date() -> None:
    now = 1_445_412_450.0  # 2015-10-21T07:27:30Z
    assert e.parse_retry_after("Wed, 21 Oct 2015 07:28:00 GMT", now) == 30.0
    assert e.parse_retry_after("Wed, 21 Oct 2015 07:28:00 GMT", now - 0.5) == 31.0


def test_client_side_errors() -> None:
    cause = OSError("refused")
    conn = e.APIConnectionError(cause=cause)
    assert conn.__cause__ is cause
    assert conn.status is None
    assert "30" in str(e.APITimeoutError(30.0))
    for cls in (e.WebhookVerificationError, e.ConfigurationError):
        assert issubclass(cls, e.ReatchError)
    assert issubclass(e.APIConnectionError, e.ReatchError)
    assert issubclass(e.APITimeoutError, e.ReatchError)


def test_key_not_in_repr() -> None:
    key = "rch_live_SECRETSECRET123"
    err = build(
        401,
        {"Authorization": "Bearer " + key},
        body(type="authentication_error", code="invalid_api_key", message="Invalid key."),
    )
    assert key not in str(err)
    assert key not in repr(err)


def _api_error(cls: type[e.ReatchError], **extra: object) -> e.ReatchError:
    return cls(
        "m",
        status=429,
        type="rate_limit_error",
        code="send_rate_restricted" if cls is e.SendRateRestrictedError else "rate_limited",
        param="to",
        details={"tier": "new", "window": "hour", "limit": 50},
        request_id="req_1",
        docs_url="https://docs.example/x",
        headers=httpx.Headers({"Retry-After": "12"}),
        **extra,
    )


ROUND_TRIPS: list[e.ReatchError] = [
    *(
        _api_error(cls)
        for cls in (
            e.ReatchError,
            e.InvalidRequestError,
            e.AuthenticationError,
            e.PermissionDeniedError,
            e.NotFoundError,
            e.ConflictError,
            e.APIError,
            e.WebhookVerificationError,
            e.ConfigurationError,
        )
    ),
    _api_error(e.RateLimitError, retry_after=12.0),
    _api_error(e.SendRateRestrictedError, retry_after=12.0),
    e.QuotaExceededError("m", status=429, code="daily_quota_exceeded", headers=httpx.Headers()),
    e.APIConnectionError(cause=OSError("refused")),
    e.APIConnectionError("Reset."),
    e.APITimeoutError(2.5, cause=TimeoutError()),
]


def _state(error: e.ReatchError) -> tuple[object, ...]:
    attributes = {
        name: (list(value.multi_items()) if isinstance(value, httpx.Headers) else value)
        for name, value in vars(error).items()
        if not name.startswith("__")
    }
    return (type(error), error.args, str(error), attributes)


@pytest.mark.parametrize("error", ROUND_TRIPS, ids=lambda error: type(error).__name__)
def test_errors_round_trip(error: e.ReatchError) -> None:
    """pickle (process pools, task queues) and copy rebuild every error with its attributes."""
    for copied in (pickle.loads(pickle.dumps(error)), copy.copy(error), copy.deepcopy(error)):
        assert _state(copied) == _state(error)
    if isinstance(error, e.SendRateRestrictedError):
        assert (error.tier, error.window, error.limit) == ("new", "hour", 50)


@pytest.mark.parametrize("error", ROUND_TRIPS, ids=lambda error: type(error).__name__)
def test_errors_rebuilt_from_args(error: e.ReatchError) -> None:
    """A JSON result backend rebuilds an exception as `cls(*args)`: same class and message."""
    rebuilt = type(error)(*error.args)
    assert type(rebuilt) is type(error)
    assert (rebuilt.message, str(rebuilt), rebuilt.args) == (error.message, str(error), error.args)


@pytest.mark.parametrize("digits", [16, 400, 5000, 100_000])
def test_parse_retry_after_oversized_is_infinite(digits: int) -> None:
    """More digits than any real wait: over every ceiling, never an OverflowError/ValueError."""
    assert e.parse_retry_after("9" * digits, 0.0) == math.inf
    assert e.parse_retry_after("0" * 5000 + "7", 0.0) == 7.0


@pytest.mark.parametrize(
    "value",
    [
        "Wed, 21 Oct 99999999999999999999 07:28:00 GMT",
        "Wed, 21 Oct 2015 99999999999999999999:28:00 GMT",
    ],
)
def test_parse_retry_after_out_of_range_date_is_malformed(value: str) -> None:
    assert e.parse_retry_after(value, 0.0) is None


def test_oversized_retry_after_on_rate_limit_error() -> None:
    err = build(
        429,
        {"Retry-After": "9" * 5000},
        body(type="rate_limit_error", code="rate_limited", message="m"),
    )
    assert type(err) is e.RateLimitError
    assert err.retry_after == math.inf
