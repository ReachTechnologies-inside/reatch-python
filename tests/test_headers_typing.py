# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`webhooks.verify` takes framework header objects whose `get` is overloaded, such as
Flask's (Werkzeug's) `request.headers`. pyright checks this file, so a protocol too narrow for
them fails it."""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar, overload

import pytest

from reatch import _webhooks
from reatch._webhooks import verify
from tests.test_webhooks import KNOWN, MESSAGE_ID, PAYLOAD, SECRET, TIMESTAMP

T = TypeVar("T")


class OverloadedHeaders:
    """The shape of `werkzeug.datastructures.Headers.get`: case-insensitive, with overloads for a
    default and a `type` converter."""

    def __init__(self, values: dict[str, str]) -> None:
        self._values = {key.lower(): value for key, value in values.items()}

    @overload
    def get(self, key: str) -> str | None: ...
    @overload
    def get(self, key: str, default: str) -> str: ...
    @overload
    def get(self, key: str, default: T) -> str | T: ...
    @overload
    def get(self, key: str, *, type: Callable[[str], T]) -> T | None: ...
    def get(
        self, key: str, default: object = None, type: Callable[[str], object] | None = None
    ) -> object:
        value = self._values.get(key.lower())
        if value is None:
            return default
        return type(value) if type is not None else value


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_webhooks, "_now", lambda: float(TIMESTAMP))


def test_verify_accepts_headers_with_an_overloaded_get() -> None:
    headers = OverloadedHeaders(
        {"Webhook-Id": MESSAGE_ID, "Webhook-Timestamp": str(TIMESTAMP), "Webhook-Signature": KNOWN}
    )
    event: object = verify(payload=PAYLOAD, headers=headers, secret=SECRET)
    assert event == {"test": 2432232314}
