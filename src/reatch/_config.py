# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Client configuration (docs/11 section 2.1): explicit argument, then environment, then default.

Only REATCH_API_KEY and REATCH_BASE_URL are read, when the client is created.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import urlsplit

from reatch._errors import ConfigurationError

DEFAULT_BASE_URL = "https://api.reatch.eu"
API_VERSION_PREFIX = "/v1"
DEFAULT_TIMEOUT = 30.0
DEFAULT_MAX_RETRIES = 2


@dataclass(frozen=True)
class Config:
    # repr=False: the key never appears in repr().
    api_key: str | None = field(repr=False)
    base_url: str
    """The API root: origin + optional prefix + `/v1`, without a trailing slash."""
    timeout: float
    max_retries: int

    @property
    def mode(self) -> Literal["live", "test"] | None:
        """`live` for `rch_live_` keys, `test` for `rch_test_` keys, `None` otherwise."""
        if self.api_key is not None:
            if self.api_key.startswith("rch_live_"):
                return "live"
            if self.api_key.startswith("rch_test_"):
                return "test"
        return None


def _present(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def api_root(base: str, source: str) -> str:
    """Origin + prefix (trailing slashes removed) + `/v1`, appended once."""
    try:
        parts = urlsplit(base)
        _ = parts.port  # raises ValueError for a malformed port
    except ValueError:
        raise ConfigurationError(
            f"{source} must be an absolute http(s) URL such as {DEFAULT_BASE_URL}."
        ) from None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ConfigurationError(
            f"{source} must be an absolute http(s) URL such as {DEFAULT_BASE_URL}, got {base!r}."
        )
    if parts.username is not None or parts.password is not None:
        raise ConfigurationError(f"{source} must not carry credentials.")
    if parts.query or parts.fragment or "?" in base or "#" in base:
        raise ConfigurationError(f"{source} must not carry a query or a fragment, got {base!r}.")
    return f"{parts.scheme}://{parts.netloc}{parts.path.rstrip('/')}{API_VERSION_PREFIX}"


def resolve_config(
    api_key: str | None,
    base_url: str | None,
    timeout: float,
    max_retries: int,
    env: Mapping[str, str],
) -> Config:
    """Resolve the configuration: argument > environment > default."""
    option_url = _present(base_url)
    env_url = _present(env.get("REATCH_BASE_URL"))
    base = option_url or env_url or DEFAULT_BASE_URL
    source = "base_url" if option_url else "REATCH_BASE_URL" if env_url else "The base URL"
    return Config(
        api_key=_present(api_key) or _present(env.get("REATCH_API_KEY")),
        base_url=api_root(base, source),
        timeout=check_timeout(timeout),
        max_retries=check_max_retries(max_retries),
    )


# Validated as `object`: callers of an untyped script may pass anything. Used for the client
# arguments and for the per-call `options`.
def check_timeout(value: object) -> float:
    """A positive, finite number of seconds as a float, or a `ConfigurationError`."""
    if (
        isinstance(value, bool)
        or not isinstance(value, int | float)
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ConfigurationError(f"timeout must be a positive number of seconds, got {value!r}.")
    return float(value)


def check_max_retries(value: object) -> int:
    """An integer of at least 0, or a `ConfigurationError`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ConfigurationError(f"max_retries must be an integer of at least 0, got {value!r}.")
    return value


def require_key(config: Config) -> str:
    """The API key, or a `ConfigurationError` naming `REATCH_API_KEY` (no request is sent)."""
    if config.api_key is None:
        raise ConfigurationError(
            "No API key. Pass api_key=... to the client or set REATCH_API_KEY in the environment."
        )
    return config.api_key
