# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.domains`: domains operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync import _pagination
from reatch._sync.resources._base import Resource, ResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import (
    DnsSetup,
    Domain,
    DomainDeleted,
    DomainsCreateParams,
    DomainsDnsSetupCloudflareParams,
    DomainsListParams,
    DomainsUpdateParams,
    DomainVerifyAccepted,
)
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._sync._client import Client


class DomainsDnsSetupWithResponse(ResourceWithResponse):
    """`client.domains.dns_setup` with the response metadata."""

    def cloudflare(
        self,
        domain_id: str,
        /,
        params: DomainsDnsSetupCloudflareParams,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[DnsSetup, ResponseMeta]:
        """Publish the domain records to a Cloudflare zone."""
        return self._call(
            OPERATIONS["domains.dns_setup.cloudflare"], (domain_id,), params, options
        )


class DomainsDnsSetupResource(Resource):
    """`client.domains.dns_setup`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = DomainsDnsSetupWithResponse(client)

    def cloudflare(
        self,
        domain_id: str,
        /,
        params: DomainsDnsSetupCloudflareParams,
        *,
        options: RequestOptions | None = None,
    ) -> DnsSetup:
        """Publish the domain records to a Cloudflare zone."""
        return self._call(
            OPERATIONS["domains.dns_setup.cloudflare"], (domain_id,), params, options
        )


class DomainsWithResponse(ResourceWithResponse):
    """`client.domains` with the response metadata."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.dns_setup = DomainsDnsSetupWithResponse(client)

    def create(
        self, params: DomainsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[Domain, ResponseMeta]:
        """Add a domain."""
        return self._call(OPERATIONS["domains.create"], (), params, options)

    def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[DomainDeleted, ResponseMeta]:
        """Delete a domain."""
        return self._call(OPERATIONS["domains.delete"], (id,), None, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Domain, ResponseMeta]:
        """Retrieve a domain."""
        return self._call(OPERATIONS["domains.get"], (id,), None, options)

    def list(
        self, params: DomainsListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.Page[Domain], ResponseMeta]:
        """List domains."""
        return self._page(OPERATIONS["domains.list"], (), params, options)

    def update(
        self,
        id: str,
        /,
        params: DomainsUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[Domain, ResponseMeta]:
        """Update domain settings."""
        return self._call(OPERATIONS["domains.update"], (id,), params, options)

    def verify(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[DomainVerifyAccepted, ResponseMeta]:
        """Request a DNS check now."""
        return self._call(OPERATIONS["domains.verify"], (id,), None, options)


class DomainsResource(Resource):
    """`client.domains`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.dns_setup = DomainsDnsSetupResource(client)
        self.with_response = DomainsWithResponse(client)

    def create(
        self, params: DomainsCreateParams, *, options: RequestOptions | None = None
    ) -> Domain:
        """Add a domain."""
        return self._call(OPERATIONS["domains.create"], (), params, options)

    def delete(self, id: str, /, *, options: RequestOptions | None = None) -> DomainDeleted:
        """Delete a domain."""
        return self._call(OPERATIONS["domains.delete"], (id,), None, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> Domain:
        """Retrieve a domain."""
        return self._call(OPERATIONS["domains.get"], (id,), None, options)

    def list(
        self, params: DomainsListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.Page[Domain]:
        """List domains."""
        return self._page(OPERATIONS["domains.list"], (), params, options)

    def update(
        self,
        id: str,
        /,
        params: DomainsUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Domain:
        """Update domain settings."""
        return self._call(OPERATIONS["domains.update"], (id,), params, options)

    def verify(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> DomainVerifyAccepted:
        """Request a DNS check now."""
        return self._call(OPERATIONS["domains.verify"], (id,), None, options)
