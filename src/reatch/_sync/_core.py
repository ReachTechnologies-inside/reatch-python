# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""The HTTP core: one API call from its `OperationDef`, with retries (docs/11 section 2.2).

Builds the request once (key, URL, query or JSON body, headers), sends it through the transport
with a per-attempt timeout, maps error responses to typed errors and retries what `decide` allows,
with the same Idempotency-Key on every attempt of a POST. Nothing is sent anywhere but the
configured API.

The sync twin is derived from this file by scripts/unasync.py, so everything here must read and
work the same after that rewrite.
"""

from __future__ import annotations

import time
import json
import sys
import uuid
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, cast
from urllib.parse import quote

import httpx

from reatch._sync._transport import send_once
from reatch._config import check_max_retries, check_timeout, require_key
from reatch._convert import from_wire, to_wire
from reatch._errors import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    ReatchError,
    error_from_response,
)
from reatch._generated.operations import OperationDef
from reatch._generated.shapes import SHAPES
from reatch._response import RawResponse, RequestOptions, ResponseMeta
from reatch._retry import decide
from reatch._version import __version__

if TYPE_CHECKING:
    from reatch._sync._client import Client

_PYTHON_VERSION = ".".join(str(part) for part in sys.version_info[:3])
USER_AGENT = f"reatch-python/{__version__} python/{_PYTHON_VERSION}"


def _sleep(seconds: float) -> None:
    """Wait `seconds` between two attempts (tests replace this function)."""
    time.sleep(seconds)


def request(
    client: Client,
    op: OperationDef,
    path: tuple[str, ...],
    params: Mapping[str, object] | None,
    options: RequestOptions | None,
) -> tuple[object, ResponseMeta]:
    """Call `op` and return its converted result with the response metadata.

    The result is the JSON body in SDK form, the raw `bytes` of a file download, or `None` for an
    empty response. Raises `ConfigurationError` (no key, bad options) or `TypeError` (bad
    arguments, naive `datetime`) before anything is sent, and the typed error of the last attempt.
    """
    # This module is the client's own HTTP core: it reads the client's private state.
    config = client._config  # pyright: ignore[reportPrivateUsage]
    http = client._http  # pyright: ignore[reportPrivateUsage]
    api_key = require_key(config)
    opts: RequestOptions = options if options is not None else {}
    timeout = check_timeout(opts.get("timeout", config.timeout))
    max_retries = check_max_retries(opts.get("max_retries", config.max_retries))
    built = _build(http, config.base_url, api_key, op, path, params, opts.get("idempotency_key"))

    attempt = 0
    while True:
        failure: ReatchError
        try:
            raw = send_once(http, built, timeout)
        except (APIConnectionError, APITimeoutError) as exc:
            failure = exc
        else:
            if 200 <= raw.status < 300:
                return _result(op, raw), _meta(raw)
            failure = error_from_response(raw.status, raw.headers, raw.body)
        if attempt >= max_retries:
            raise failure
        decision = decide(attempt, failure)
        if not decision.retry:
            raise failure
        _sleep(decision.delay)
        attempt += 1


def _build(
    http: httpx.Client,
    base_url: str,
    api_key: str,
    op: OperationDef,
    path: tuple[str, ...],
    params: Mapping[str, object] | None,
    idempotency_key: str | None,
) -> httpx.Request:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "User-Agent": USER_AGENT,
        # A file download may be CSV or JSON; errors are JSON either way.
        "Accept": "*/*" if op.response == "bytes" else "application/json",
    }
    if op.method == "POST":
        # The caller's key verbatim, else one per logical call: the same on every attempt.
        headers["Idempotency-Key"] = (
            idempotency_key if idempotency_key is not None else str(uuid.uuid4())
        )
    shape = SHAPES[op.request_shape] if op.request_shape is not None else None
    wire = to_wire(params, shape) if params is not None else None
    query: httpx.QueryParams | None = None
    body: object = None
    if wire is not None and op.params_in == "query":
        query = httpx.QueryParams(tuple(_query(op, cast("Mapping[str, object]", wire))))
    elif wire is not None and op.params_in == "body":
        body = wire
    return http.build_request(
        op.method,
        base_url + _path(op, path),
        params=query,
        json=body,
        headers=headers,
    )


def _path(op: OperationDef, args: tuple[str, ...]) -> str:
    """`op.path` with each `{name}` replaced by its argument, percent-encoded as one segment."""
    if len(args) != len(op.path_params):
        raise TypeError(
            f"{op.python_name} takes {len(op.path_params)} path argument(s)"
            f" ({', '.join(op.path_params) or 'none'}), got {len(args)}."
        )
    result = op.path
    for name, value in zip(op.path_params, cast("tuple[object, ...]", args), strict=True):
        # '.' and '..' are dot segments a URL parser would resolve to another path.
        if not isinstance(value, str) or value in ("", ".", ".."):
            raise TypeError(
                f"{op.python_name}: {name} must be a non-empty string other than '.' and '..'."
            )
        result = result.replace("{" + name + "}", quote(value, safe=""))
    return result


def _query(op: OperationDef, params: Mapping[str, object]) -> list[tuple[str, str]]:
    """Query pairs: `None` omitted, a list repeated, a dict as `name[key]=value` (deepObject)."""
    pairs: list[tuple[str, str]] = []
    for name, value in params.items():
        if value is None:
            continue
        if isinstance(value, Mapping):
            for key, inner in cast("Mapping[str, object]", value).items():
                if inner is not None:
                    pairs.append((f"{name}[{key}]", _query_text(op, f"{name}[{key}]", inner)))
        elif isinstance(value, list | tuple):
            items = cast("Sequence[object]", value)
            pairs.extend((name, _query_text(op, name, item)) for item in items if item is not None)
        else:
            pairs.append((name, _query_text(op, name, value)))
    return pairs


def _query_text(op: OperationDef, name: str, value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str | int | float):
        return str(value)
    raise TypeError(
        f"{op.python_name}: the query parameter {name} must be a string, number or boolean"
        f" (or a list of them), got {type(value).__name__}."
    )


def _result(op: OperationDef, raw: RawResponse) -> object:
    if op.response == "bytes":
        return raw.body
    if op.response == "empty" or not raw.body:
        return None
    try:
        body: object = json.loads(raw.body)
    except ValueError:
        raise APIError(
            f"The API answered {raw.status} with a body that is not JSON.",
            status=raw.status,
            code="invalid_response",
            request_id=raw.headers.get("reatch-request-id"),
            headers=raw.headers,
        ) from None
    shape = SHAPES[op.response_shape] if op.response_shape is not None else None
    return from_wire(body, shape)


def _meta(raw: RawResponse) -> ResponseMeta:
    replayed = raw.headers.get("idempotent-replayed", "")
    return ResponseMeta(
        status=raw.status,
        request_id=raw.headers.get("reatch-request-id"),
        idempotent_replayed=replayed.strip().lower() == "true",
        headers=raw.headers,
    )
