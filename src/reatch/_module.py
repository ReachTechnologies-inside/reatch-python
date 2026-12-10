# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The module-level style: `reatch.api_key = "..."` then `reatch.Emails.send({...})`.

The default client is built lazily from `reatch.api_key` and `reatch.base_url` (else the
environment), read when a call is made, and rebuilt when one of them changes, so rotating a key
at run time takes effect on the next call.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import Any

from reatch._sync._client import Client

_lock = threading.Lock()
_client: Client | None = None
_stamp: tuple[str | None, str | None, str | None, str | None] | None = None


def default_client() -> Client:
    """The client behind `reatch.Emails` and the other module-level names."""
    global _client, _stamp
    package = sys.modules["reatch"]
    api_key: str | None = getattr(package, "api_key", None)
    base_url: str | None = getattr(package, "base_url", None)
    # The environment is part of the stamp: a REATCH_API_KEY set after the first call is used too.
    stamp = (api_key, base_url, os.environ.get("REATCH_API_KEY"), os.environ.get("REATCH_BASE_URL"))
    with _lock:
        if _client is None or stamp != _stamp:
            # The replaced client is not closed: a call of another thread may still use it.
            _client = Client(api_key, base_url=base_url)
            _stamp = stamp
        return _client


class _Proxy:  # pyright: ignore[reportUnusedClass]
    """A module-level resource: each attribute is looked up on `default_client()` when accessed."""

    def __init__(self, name: str) -> None:
        self._name = name

    def __getattr__(self, attr: str) -> Any:
        if attr.startswith("__"):
            raise AttributeError(attr)
        return getattr(getattr(default_client(), self._name), attr)

    def __repr__(self) -> str:
        return f"<reatch.{self._name} (module-level)>"
