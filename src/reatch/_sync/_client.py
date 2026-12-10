# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`Client`: configuration and the HTTP connection pool of one re@ch client."""

from __future__ import annotations

import os
from types import TracebackType
from typing import Literal, Self

import httpx

from reatch._sync.resources.api_keys import ApiKeysResource
from reatch._sync.resources.batch import BatchResource
from reatch._sync.resources.domains import DomainsResource
from reatch._sync.resources.emails import EmailsResource
from reatch._sync.resources.privacy import PrivacyResource
from reatch._sync.resources.suppressions import SuppressionsResource
from reatch._sync.resources.usage import UsageResource
from reatch._sync.resources.webhooks import WebhooksResource
from reatch._config import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, resolve_config


class Client:
    """The re@ch API client.

    The key and base URL come from the arguments, else from `REATCH_API_KEY` and
    `REATCH_BASE_URL` (read here, when the client is created), else the default base URL. A missing
    key is reported at the first call, as a `ConfigurationError`, before anything is sent.

    `timeout` is per attempt, in seconds; `max_retries` counts the retries after the first attempt.
    Pass `http_client` to bring your own `httpx.Client` (proxy, certificate authority,
    transport): it is used as is and never closed by this client. Without one, the client builds
    its own with httpx's defaults (so `HTTPS_PROXY`, `NO_PROXY` and `SSL_CERT_FILE` apply) and
    closes it in `close()`, or at the end of `with Client() as client:`.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._config = resolve_config(api_key, base_url, timeout, max_retries, os.environ)
        self._owns_http = http_client is None
        self._http = http_client if http_client is not None else httpx.Client()
        self.api_keys = ApiKeysResource(self)
        self.batch = BatchResource(self)
        self.domains = DomainsResource(self)
        self.emails = EmailsResource(self)
        self.privacy = PrivacyResource(self)
        self.suppressions = SuppressionsResource(self)
        self.usage = UsageResource(self)
        self.webhooks = WebhooksResource(self)

    @property
    def mode(self) -> Literal["live", "test"] | None:
        """`live` or `test` from the key prefix (`rch_live_`, `rch_test_`); `None` otherwise."""
        return self._config.mode

    def close(self) -> None:
        """Close the HTTP client this client built; a caller's `http_client` stays open."""
        if self._owns_http:
            self._http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        # Never the key.
        return f"{type(self).__name__}(base_url={self._config.base_url!r}, mode={self.mode!r})"
