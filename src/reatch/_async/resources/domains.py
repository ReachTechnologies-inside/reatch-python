# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.domains`: domains operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async import _pagination
from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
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
    from reatch._async._client import AsyncClient


class AsyncDomainsDnsSetupWithResponse(AsyncResourceWithResponse):
    """`client.domains.dns_setup` with the response metadata."""

    async def cloudflare(
        self,
        domain_id: str,
        /,
        params: DomainsDnsSetupCloudflareParams,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[DnsSetup, ResponseMeta]:
        """Publish the domain records to a Cloudflare zone."""
        return await self._call(
            OPERATIONS["domains.dns_setup.cloudflare"], (domain_id,), params, options
        )


class AsyncDomainsDnsSetupResource(AsyncResource):
    """`client.domains.dns_setup`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncDomainsDnsSetupWithResponse(client)

    async def cloudflare(
        self,
        domain_id: str,
        /,
        params: DomainsDnsSetupCloudflareParams,
        *,
        options: RequestOptions | None = None,
    ) -> DnsSetup:
        """Publish the domain records to a Cloudflare zone."""
        return await self._call(
            OPERATIONS["domains.dns_setup.cloudflare"], (domain_id,), params, options
        )


class AsyncDomainsWithResponse(AsyncResourceWithResponse):
    """`client.domains` with the response metadata."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.dns_setup = AsyncDomainsDnsSetupWithResponse(client)

    async def create(
        self, params: DomainsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[Domain, ResponseMeta]:
        """Add a domain."""
        return await self._call(OPERATIONS["domains.create"], (), params, options)

    async def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[DomainDeleted, ResponseMeta]:
        """Delete a domain."""
        return await self._call(OPERATIONS["domains.delete"], (id,), None, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Domain, ResponseMeta]:
        """Retrieve a domain."""
        return await self._call(OPERATIONS["domains.get"], (id,), None, options)

    async def list(
        self, params: DomainsListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.AsyncPage[Domain], ResponseMeta]:
        """List domains."""
        return await self._page(OPERATIONS["domains.list"], (), params, options)

    async def update(
        self,
        id: str,
        /,
        params: DomainsUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[Domain, ResponseMeta]:
        """Update domain settings."""
        return await self._call(OPERATIONS["domains.update"], (id,), params, options)

    async def verify(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[DomainVerifyAccepted, ResponseMeta]:
        """Request a DNS check now."""
        return await self._call(OPERATIONS["domains.verify"], (id,), None, options)


class AsyncDomainsResource(AsyncResource):
    """`client.domains`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.dns_setup = AsyncDomainsDnsSetupResource(client)
        self.with_response = AsyncDomainsWithResponse(client)

    async def create(
        self, params: DomainsCreateParams, *, options: RequestOptions | None = None
    ) -> Domain:
        """Add a domain."""
        return await self._call(OPERATIONS["domains.create"], (), params, options)

    async def delete(self, id: str, /, *, options: RequestOptions | None = None) -> DomainDeleted:
        """Delete a domain."""
        return await self._call(OPERATIONS["domains.delete"], (id,), None, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> Domain:
        """Retrieve a domain."""
        return await self._call(OPERATIONS["domains.get"], (id,), None, options)

    def list(
        self, params: DomainsListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.AsyncPager[Domain]:
        """List domains."""
        return self._page(OPERATIONS["domains.list"], (), params, options)

    async def update(
        self,
        id: str,
        /,
        params: DomainsUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Domain:
        """Update domain settings."""
        return await self._call(OPERATIONS["domains.update"], (id,), params, options)

    async def verify(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> DomainVerifyAccepted:
        """Request a DNS check now."""
        return await self._call(OPERATIONS["domains.verify"], (id,), None, options)
