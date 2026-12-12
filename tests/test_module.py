# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The module-level style: `reatch.Emails.send(...)` on a client built lazily from `reatch.api_key`
and `reatch.base_url`, rebuilt when they change."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

import reatch
from reatch import _module

KEY_1 = "rch_test_00000000000000000001"
KEY_2 = "rch_test_00000000000000000002"
EMAIL = {"from": "a@acme.eu", "to": "b@example.de", "subject": "Hi", "html": "<p>Hi</p>"}


class Seen:
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    @property
    def keys(self) -> list[str]:
        return [
            request.headers["authorization"].removeprefix("Bearer ") for request in self.requests
        ]

    @property
    def hosts(self) -> list[str]:
        return [request.url.host for request in self.requests]


@pytest.fixture
def seen(monkeypatch: pytest.MonkeyPatch) -> Iterator[Seen]:
    """Every request of the module-level client lands here; no network is touched."""
    record = Seen()

    def handler(request: httpx.Request) -> httpx.Response:
        record.requests.append(request)
        return httpx.Response(200, json={"id": "em_1"})

    real_client = httpx.Client

    def client_factory(*args: object, **kwargs: object) -> httpx.Client:
        return real_client(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "Client", client_factory)
    monkeypatch.setattr(reatch, "api_key", None)
    monkeypatch.setattr(reatch, "base_url", None)
    monkeypatch.setattr(_module, "_client", None)
    monkeypatch.setattr(_module, "_stamp", None)
    yield record


def test_module_level_call(seen: Seen) -> None:
    reatch.api_key = KEY_1

    result = reatch.Emails.send(EMAIL)  # type: ignore[arg-type]

    assert result == {"id": "em_1"}
    assert seen.requests[0].url.path == "/v1/emails"
    assert seen.keys == [KEY_1]


def test_module_client_rebuilt_on_key_change(seen: Seen) -> None:
    reatch.api_key = KEY_1
    reatch.Emails.get("em_1")
    first = _module.default_client()
    reatch.Emails.get("em_1")
    assert _module.default_client() is first

    reatch.api_key = KEY_2
    reatch.Emails.get("em_1")

    assert seen.keys == [KEY_1, KEY_1, KEY_2]
    assert _module.default_client() is not first


def test_module_client_rebuilt_on_base_url_change(seen: Seen) -> None:
    reatch.api_key = KEY_1
    reatch.Emails.get("em_1")

    reatch.base_url = "https://api.example.test"
    reatch.Emails.get("em_1")

    assert seen.hosts == ["api.reatch.eu", "api.example.test"]


def test_env_read_after_import(seen: Seen, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REATCH_API_KEY", KEY_1)
    reatch.Emails.get("em_1")
    monkeypatch.setenv("REATCH_API_KEY", KEY_2)
    reatch.Emails.get("em_1")

    assert seen.keys == [KEY_1, KEY_2]


def test_attribute_beats_environment(seen: Seen, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REATCH_API_KEY", KEY_1)
    reatch.api_key = KEY_2

    reatch.Emails.get("em_1")

    assert seen.keys == [KEY_2]


def test_no_key_is_reported_at_the_call(seen: Seen) -> None:
    assert reatch.Emails is not None  # no client is built by touching the name
    with pytest.raises(reatch.ConfigurationError, match="REATCH_API_KEY"):
        reatch.Emails.get("em_1")
    assert seen.requests == []


def test_every_module_level_name_is_a_resource(seen: Seen) -> None:
    reatch.api_key = KEY_1
    for name in ("ApiKeys", "Batch", "Domains", "Emails", "Privacy", "Suppressions", "Usage"):
        assert hasattr(getattr(reatch, name), "with_response")
    assert callable(reatch.Webhooks.verify)
    assert callable(reatch.Emails.attachments.get)


def test_proxy_repr_and_dunders_do_not_build_a_client(seen: Seen) -> None:
    assert repr(reatch.Emails) == "<reatch.emails (module-level)>"
    assert not hasattr(reatch.Emails, "__wrapped__")
    assert _module._client is None  # pyright: ignore[reportPrivateUsage]


def test_import_does_not_import_django() -> None:
    code = (
        "import sys, reatch\n"
        "sys.exit(1 if any(name.split('.')[0] == 'django' for name in sys.modules) else 0)"
    )
    result = subprocess.run([sys.executable, "-I", "-c", code], check=False)
    assert result.returncode == 0


def test_public_exports() -> None:
    for name in reatch.__all__:
        assert hasattr(reatch, name), name
    # The release pull request bumps both together.
    manifest_file = Path(__file__).parent.parent / ".release-please-manifest.json"
    manifest = json.loads(manifest_file.read_text())
    assert reatch.__version__ == manifest["."]
