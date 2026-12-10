# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
from __future__ import annotations

import pytest

from reatch._config import Config, require_key, resolve_config
from reatch._errors import ConfigurationError

KEY = "rch_live_SECRETSECRET123"


def make(
    api_key: str | None = None,
    base_url: str | None = None,
    env: dict[str, str] | None = None,
    timeout: float = 30.0,
    max_retries: int = 2,
) -> Config:
    return resolve_config(api_key, base_url, timeout, max_retries, env or {})


def test_defaults() -> None:
    c = make()
    assert (c.api_key, c.base_url, c.timeout, c.max_retries) == (
        None,
        "https://api.reatch.eu/v1",
        30.0,
        2,
    )


def test_argument_beats_env_beats_default() -> None:
    env = {"REATCH_API_KEY": "rch_test_env", "REATCH_BASE_URL": "https://env.example"}
    assert make(env=env).api_key == "rch_test_env"
    assert make(env=env).base_url == "https://env.example/v1"
    c = make(api_key=KEY, base_url="https://arg.example", env=env)
    assert (c.api_key, c.base_url) == (KEY, "https://arg.example/v1")


@pytest.mark.parametrize(
    ("base", "root"),
    [
        ("https://proxy.internal/reatch/", "https://proxy.internal/reatch/v1"),
        ("https://proxy.internal/reatch", "https://proxy.internal/reatch/v1"),
        ("https://api.reatch.eu/v1", "https://api.reatch.eu/v1/v1"),
        ("https://api.reatch.eu///", "https://api.reatch.eu/v1"),
        ("http://127.0.0.1:8080", "http://127.0.0.1:8080/v1"),
    ],
)
def test_base_url_gets_v1_appended_once(base: str, root: str) -> None:
    assert make(base_url=base).base_url == root


@pytest.mark.parametrize(
    "base", ["api.reatch.eu", "ftp://x.example", "https://u:p@x.example", "https://x.example/?a=1"]
)
def test_bad_base_url(base: str) -> None:
    with pytest.raises(ConfigurationError):
        make(base_url=base)


def test_key_used_verbatim_empty_means_absent() -> None:
    assert make(api_key="rch_live_a b").api_key == "rch_live_a b"
    assert make(api_key="", env={"REATCH_API_KEY": "rch_test_x"}).api_key == "rch_test_x"
    assert make(api_key="  ").api_key is None


def test_mode() -> None:
    assert make(api_key="rch_live_x").mode == "live"
    assert make(api_key="rch_test_x").mode == "test"
    assert make(api_key="other").mode is None
    assert make().mode is None


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf")])
def test_bad_timeout(timeout: float) -> None:
    with pytest.raises(ConfigurationError):
        make(timeout=timeout)


@pytest.mark.parametrize("retries", [-1, 1.5, True])
def test_bad_max_retries(retries: int) -> None:
    with pytest.raises(ConfigurationError):
        make(max_retries=retries)


def test_require_key() -> None:
    with pytest.raises(ConfigurationError, match="REATCH_API_KEY"):
        require_key(make())
    assert require_key(make(api_key=KEY)) == KEY


def test_key_not_in_repr() -> None:
    c = make(api_key=KEY)
    assert KEY not in repr(c)
    assert KEY not in str(c)
    try:
        require_key(make())
    except ConfigurationError as exc:
        assert KEY not in str(exc)
        assert KEY not in repr(exc)
