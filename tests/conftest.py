# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Shared fixtures: the anyio backend, a re@ch-free environment, the slow local server."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from tests.http_server import SlowServer


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def no_reatch_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """The developer's own REATCH_* variables never reach a test."""
    for name in ("REATCH_API_KEY", "REATCH_BASE_URL"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def slow_server() -> Iterator[SlowServer]:
    """A scripted HTTP server on 127.0.0.1 (see `tests.http_server`)."""
    server = SlowServer()
    server.start()
    try:
        yield server
    finally:
        server.stop()
