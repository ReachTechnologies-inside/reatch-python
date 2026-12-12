# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""re@ch Python SDK.

import reatch

client = reatch.Client("rch_live_...")            # or reatch.AsyncClient
client.emails.send({...})

reatch.api_key = "rch_live_..."                   # or the REATCH_API_KEY variable
reatch.Emails.send({...})
"""

from typing import cast

from reatch._async._client import AsyncClient
from reatch._async._pagination import AsyncPage
from reatch._errors import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    ConfigurationError,
    ConflictError,
    InvalidRequestError,
    NotFoundError,
    PermissionDeniedError,
    QuotaExceededError,
    RateLimitError,
    ReatchError,
    SendRateRestrictedError,
    WebhookVerificationError,
)
from reatch._module import _Proxy  # pyright: ignore[reportPrivateUsage]
from reatch._response import RequestOptions, ResponseMeta
from reatch._sync._client import Client
from reatch._sync._pagination import Page
from reatch._sync.resources.api_keys import ApiKeysResource
from reatch._sync.resources.batch import BatchResource
from reatch._sync.resources.domains import DomainsResource
from reatch._sync.resources.emails import EmailsResource
from reatch._sync.resources.privacy import PrivacyResource
from reatch._sync.resources.suppressions import SuppressionsResource
from reatch._sync.resources.usage import UsageResource
from reatch._sync.resources.webhooks import WebhooksResource
from reatch._version import __version__
from reatch._webhooks import known_event

api_key: str | None = None
"""The API key of the module-level style (else `REATCH_API_KEY`); read at each call."""
base_url: str | None = None
"""The API base URL of the module-level style (else `REATCH_BASE_URL`); read at each call."""

ApiKeys: ApiKeysResource = cast(ApiKeysResource, _Proxy("api_keys"))
Batch: BatchResource = cast(BatchResource, _Proxy("batch"))
Domains: DomainsResource = cast(DomainsResource, _Proxy("domains"))
Emails: EmailsResource = cast(EmailsResource, _Proxy("emails"))
Privacy: PrivacyResource = cast(PrivacyResource, _Proxy("privacy"))
Suppressions: SuppressionsResource = cast(SuppressionsResource, _Proxy("suppressions"))
Usage: UsageResource = cast(UsageResource, _Proxy("usage"))
Webhooks: WebhooksResource = cast(WebhooksResource, _Proxy("webhooks"))

__all__ = [
    "APIConnectionError",
    "APIError",
    "APITimeoutError",
    "ApiKeys",
    "AsyncClient",
    "AsyncPage",
    "AuthenticationError",
    "Batch",
    "Client",
    "ConfigurationError",
    "ConflictError",
    "Domains",
    "Emails",
    "InvalidRequestError",
    "NotFoundError",
    "Page",
    "PermissionDeniedError",
    "Privacy",
    "QuotaExceededError",
    "RateLimitError",
    "ReatchError",
    "RequestOptions",
    "ResponseMeta",
    "SendRateRestrictedError",
    "Suppressions",
    "Usage",
    "WebhookVerificationError",
    "Webhooks",
    "__version__",
    "api_key",
    "base_url",
    "known_event",
]
