# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`AsyncClient`: configuration and the HTTP connection pool of one re@ch client."""

from __future__ import annotations

import os
from types import TracebackType
from typing import Literal, Self

import httpx

from reatch._async.resources.api_keys import AsyncApiKeysResource
from reatch._async.resources.batch import AsyncBatchResource
from reatch._async.resources.domains import AsyncDomainsResource
from reatch._async.resources.emails import AsyncEmailsResource
from reatch._async.resources.privacy import AsyncPrivacyResource
from reatch._async.resources.suppressions import AsyncSuppressionsResource
from reatch._async.resources.usage import AsyncUsageResource
from reatch._async.resources.webhooks import AsyncWebhooksResource
from reatch._config import DEFAULT_MAX_RETRIES, DEFAULT_TIMEOUT, resolve_config


class AsyncClient:
    """The re@ch API client.

    The key and base URL come from the arguments, else from `REATCH_API_KEY` and
    `REATCH_BASE_URL` (read here, when the client is created), else the default base URL. A missing
    key is reported at the first call, as a `ConfigurationError`, before anything is sent.

    `timeout` is per attempt, in seconds; `max_retries` counts the retries after the first attempt.
    Pass `http_client` to bring your own `httpx.AsyncClient` (proxy, certificate authority,
    transport): it is used as is and never closed by this client. Without one, the client builds
    its own with httpx's defaults (so `HTTPS_PROXY`, `NO_PROXY` and `SSL_CERT_FILE` apply) and
    closes it in `aclose()`, or at the end of `async with AsyncClient() as client:`.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self._config = resolve_config(api_key, base_url, timeout, max_retries, os.environ)
        self._owns_http = http_client is None
        self._http = http_client if http_client is not None else httpx.AsyncClient()
        self.api_keys = AsyncApiKeysResource(self)
        self.batch = AsyncBatchResource(self)
        self.domains = AsyncDomainsResource(self)
        self.emails = AsyncEmailsResource(self)
        self.privacy = AsyncPrivacyResource(self)
        self.suppressions = AsyncSuppressionsResource(self)
        self.usage = AsyncUsageResource(self)
        self.webhooks = AsyncWebhooksResource(self)

    @property
    def mode(self) -> Literal["live", "test"] | None:
        """`live` or `test` from the key prefix (`rch_live_`, `rch_test_`); `None` otherwise."""
        return self._config.mode

    async def aclose(self) -> None:
        """Close the HTTP client this client built; a caller's `http_client` stays open."""
        if self._owns_http:
            await self._http.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    def __repr__(self) -> str:
        # Never the key.
        return f"{type(self).__name__}(base_url={self._config.base_url!r}, mode={self.mode!r})"
