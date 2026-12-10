# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Conformance harness (reatch-sdk-conformance README, "Harness contract").

Reads one scenario on stdin, performs its call through the SDK's public API, and prints one JSON
outcome line. `REATCH_HARNESS_CLIENT=sync|async` (default `sync`) picks `reatch.Client` or
`reatch.AsyncClient`:

    REATCH_HARNESS_CLIENT=async python conformance/harness.py < input.json

Scenario params are in wire form, which is the SDK's form too: only the path parameters are split
off (positional, in path order, named by `reatch._generated.operations.OPERATIONS`) and the values
at `datePaths` become aware `datetime`s. The result goes back to wire form: `datetime` as RFC 3339,
`bytes` as UTF-8 text, a page as its public attributes. Error classes are reported under their
canonical names (`APIError` -> `ApiError`, ...). The only private hook besides `OPERATIONS` is the
webhook verifier's clock, `reatch._webhooks._now`.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, cast

import httpx

import reatch
import reatch._webhooks
from reatch._generated.operations import OPERATIONS

ARG_API_KEY = "rch_test_conformance_argument"
DEFAULT_HOST = "api.reatch.eu"
CANONICAL_CLASS = {
    "APIError": "ApiError",
    "APIConnectionError": "ConnectionError",
    "APITimeoutError": "TimeoutError",
}

Obj = dict[str, Any]

# ---------------------------------------------------------------------------------------------
# Paths (`emails.*.tags`: `*` matches any array index or object key)
# ---------------------------------------------------------------------------------------------


def _matches(patterns: Sequence[str] | None, path: Sequence[str]) -> bool:
    for pattern in patterns or ():
        parts = pattern.split(".")
        if len(parts) == len(path) and all(p in ("*", s) for p, s in zip(parts, path, strict=True)):
            return True
    return False


def _with_dates(value: object, path: list[str], date_paths: Sequence[str] | None) -> object:
    """`value` with each string at a `datePaths` path as an aware `datetime`."""
    if isinstance(value, str) and _matches(date_paths, path):
        return datetime.fromisoformat(value)
    if isinstance(value, list):
        items = cast("list[object]", value)
        return [_with_dates(item, [*path, str(i)], date_paths) for i, item in enumerate(items)]
    if isinstance(value, dict):
        entries = cast("dict[str, object]", value)
        return {k: _with_dates(v, [*path, k], date_paths) for k, v in entries.items()}
    return value


# ---------------------------------------------------------------------------------------------
# Results back to wire form
# ---------------------------------------------------------------------------------------------


def _wire(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
    if isinstance(value, bytes | bytearray):
        return bytes(value).decode("utf-8")
    if isinstance(value, reatch.Page | reatch.AsyncPage):
        # A page as received: its public attributes (data, has_more, next_cursor, ...).
        public = {k: v for k, v in vars(value).items() if not k.startswith("_")}
        return _wire(public)
    if isinstance(value, Mapping):
        entries = cast("Mapping[str, Any]", value)
        return {k: _wire(v) for k, v in entries.items()}
    if isinstance(value, list | tuple):
        return [_wire(item) for item in cast("Iterable[Any]", value)]
    return value


def _meta(meta: reatch.ResponseMeta) -> Obj:
    return {
        "status": meta.status,
        "request_id": meta.request_id,
        "idempotent_replayed": meta.idempotent_replayed,
    }


def _error(exc: BaseException) -> Obj:
    name = type(exc).__name__
    cls = CANONICAL_CLASS.get(name, name) if isinstance(exc, reatch.ReatchError) else name

    def field(attr: str) -> Any:
        return _wire(getattr(exc, attr, None))

    error: Obj = {
        "class": cls,
        "status": field("status"),
        "type": field("type"),
        "code": field("code"),
        "message": getattr(exc, "message", None) or str(exc),
        "param": field("param"),
        "details": field("details"),
        "request_id": field("request_id"),
        "retry_after": field("retry_after"),
    }
    if isinstance(exc, reatch.SendRateRestrictedError):
        error.update(tier=field("tier"), window=field("window"), limit=field("limit"))
    if isinstance(exc, reatch.QuotaExceededError):
        error["period"] = field("period")
    return {"ok": False, "error": error}


# ---------------------------------------------------------------------------------------------
# The client: requests to the default API go to the mock instead, path kept
# ---------------------------------------------------------------------------------------------


def _to_mock(request: httpx.Request, mock: httpx.URL) -> None:
    """Point `request` at the mock when it is addressed to `https://api.reatch.eu`; else as is."""
    url = request.url
    if url.scheme == "https" and url.host == DEFAULT_HOST and url.port in (None, 443):
        request.url = url.copy_with(scheme=mock.scheme, host=mock.host, port=mock.port)
        request.headers["Host"] = mock.netloc.decode("ascii")


class _MockTransport(httpx.BaseTransport):
    def __init__(self, mock_url: str) -> None:
        self._mock = httpx.URL(mock_url)
        self._inner = httpx.HTTPTransport()

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        _to_mock(request, self._mock)
        return self._inner.handle_request(request)

    def close(self) -> None:
        self._inner.close()


class _AsyncMockTransport(httpx.AsyncBaseTransport):
    def __init__(self, mock_url: str) -> None:
        self._mock = httpx.URL(mock_url)
        self._inner = httpx.AsyncHTTPTransport()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        _to_mock(request, self._mock)
        return await self._inner.handle_async_request(request)

    async def aclose(self) -> None:
        await self._inner.aclose()


def _client_options(config: Obj) -> Obj:
    options: Obj = {}
    if config["baseUrl"]["via"] == "option":
        options["base_url"] = config["baseUrl"]["value"]
    if "maxRetries" in config:
        options["max_retries"] = config["maxRetries"]
    if "timeoutMs" in config:
        options["timeout"] = config["timeoutMs"] / 1000
    return options


def _api_key(config: Obj) -> str | None:
    return ARG_API_KEY if config["apiKey"] == "arg" else None


# ---------------------------------------------------------------------------------------------
# The call
# ---------------------------------------------------------------------------------------------


def _python_name(method: str) -> str:
    """`webhooks.rotateSecret` -> `webhooks.rotate_secret`."""
    return ".".join(re.sub(r"(?<!^)(?=[A-Z])", "_", part).lower() for part in method.split("."))


class _Call:
    """The SDK call of a scenario: where it is, its arguments and options."""

    def __init__(self, call: Obj) -> None:
        self.call = call
        self.name = _python_name(call["method"])
        names = self.name.split(".")
        self.parent, self.leaf = names[:-1], names[-1]
        params: Obj = call.get("params") or {}
        self.params = params

    def args(self) -> list[Any]:
        op = OPERATIONS[self.name]
        args: list[Any] = [self.params.get(name) for name in op.path_params]
        if op.params_in != "none":
            rest = {k: v for k, v in self.params.items() if k not in op.path_params}
            args.append(_with_dates(rest, [], self.call.get("datePaths")))
        return args

    def options(self) -> Obj:
        given: Obj | None = self.call.get("options")
        if given is None:
            return {}
        options: Obj = {}
        if "idempotencyKey" in given:
            options["idempotency_key"] = given["idempotencyKey"]
        if "timeoutMs" in given:
            options["timeout"] = given["timeoutMs"] / 1000
        if "maxRetries" in given:
            options["max_retries"] = given["maxRetries"]
        return {"options": options}

    def method(self, client: reatch.Client | reatch.AsyncClient) -> Callable[..., Any]:
        """The `with_response` twin of the method (`client.emails.with_response.send`)."""
        resource: Any = client
        for part in self.parent:
            resource = getattr(resource, part)
        return cast("Callable[..., Any]", getattr(resource.with_response, self.leaf))

    def max_items(self) -> int | None:
        iterate: Obj | None = self.call.get("iterate")
        return None if iterate is None else int(iterate["maxItems"])


def _verify(client: reatch.Client | reatch.AsyncClient, params: Obj) -> Obj:
    now = float(params["now"])
    reatch._webhooks._now = lambda: now  # the verifier's clock  # pyright: ignore[reportPrivateUsage]
    payload: str | bytes = params["payload"]
    if params["payloadForm"] == "bytes":
        payload = params["payload"].encode("utf-8")
    headers: Mapping[str, str] = dict(params["headers"])
    if params["headersForm"] == "headers":
        headers = httpx.Headers(params["headers"])
    event = client.webhooks.verify(payload=payload, headers=headers, secret=params["secret"])
    return {"ok": True, "value": _wire(event)}


def _perform_sync(scenario: Obj, mock_url: str) -> Obj:
    config, call = scenario["config"], _Call(scenario["call"])
    http = None
    if config["baseUrl"]["via"] == "default":
        http = httpx.Client(transport=_MockTransport(mock_url))
    try:
        with reatch.Client(_api_key(config), http_client=http, **_client_options(config)) as client:
            if call.name == "webhooks.verify":
                return _verify(client, call.params)
            method = call.method(client)
            max_items = call.max_items()
            if max_items is not None:
                page: reatch.Page[Any]
                page, _ = method(*call.args(), **call.options())
                items: list[Any] = []
                for item in page:
                    items.append(item)
                    if len(items) >= max_items:
                        break
                return {"ok": True, "value": _wire(items)}
            data, meta = method(*call.args(), **call.options())
            return {"ok": True, "value": _wire(data), "meta": _meta(meta)}
    finally:
        if http is not None:
            http.close()


async def _perform_async(scenario: Obj, mock_url: str) -> Obj:
    config, call = scenario["config"], _Call(scenario["call"])
    http = None
    if config["baseUrl"]["via"] == "default":
        http = httpx.AsyncClient(transport=_AsyncMockTransport(mock_url))
    try:
        async with reatch.AsyncClient(
            _api_key(config), http_client=http, **_client_options(config)
        ) as client:
            if call.name == "webhooks.verify":
                return _verify(client, call.params)
            method = call.method(client)
            max_items = call.max_items()
            result: Awaitable[Any] = method(*call.args(), **call.options())
            if max_items is not None:
                page: reatch.AsyncPage[Any]
                page, _ = await result
                items: list[Any] = []
                async for item in page:
                    items.append(item)
                    if len(items) >= max_items:
                        break
                return {"ok": True, "value": _wire(items)}
            data, meta = await result
            return {"ok": True, "value": _wire(data), "meta": _meta(meta)}
    finally:
        if http is not None:
            await http.aclose()


def main() -> None:
    kind = os.environ.get("REATCH_HARNESS_CLIENT", "sync")
    if kind not in ("sync", "async"):
        sys.exit(f"REATCH_HARNESS_CLIENT must be sync or async, not {kind!r}")
    document = json.loads(sys.stdin.read())
    scenario: Obj = document["scenario"]
    mock_url: str = document["mockUrl"]
    try:
        if kind == "async":
            outcome = asyncio.run(_perform_async(scenario, mock_url))
        else:
            outcome = _perform_sync(scenario, mock_url)
    except Exception as exc:  # an SDK error is an outcome, not a harness failure
        outcome = _error(exc)
    sys.stdout.write(json.dumps(outcome) + "\n")


if __name__ == "__main__":
    main()
