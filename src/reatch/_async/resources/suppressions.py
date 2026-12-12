# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.suppressions`: suppressions operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async import _pagination
from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import (
    Suppression,
    SuppressionAdded,
    SuppressionDeleted,
    SuppressionsAddParams,
    SuppressionsListParams,
    SuppressionsLookupParams,
    SuppressionsRemoved,
    SuppressionsRemoveParams,
)
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient


class AsyncSuppressionsWithResponse(AsyncResourceWithResponse):
    """`client.suppressions` with the response metadata."""

    async def add(
        self, params: SuppressionsAddParams, *, options: RequestOptions | None = None
    ) -> tuple[SuppressionAdded, ResponseMeta]:
        """Add addresses to the suppression list."""
        return await self._call(OPERATIONS["suppressions.add"], (), params, options)

    async def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[SuppressionDeleted, ResponseMeta]:
        """Remove a suppression."""
        return await self._call(OPERATIONS["suppressions.delete"], (id,), None, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Suppression, ResponseMeta]:
        """Retrieve a suppression."""
        return await self._call(OPERATIONS["suppressions.get"], (id,), None, options)

    async def list(
        self, params: SuppressionsListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.AsyncPage[Suppression], ResponseMeta]:
        """List suppressions."""
        return await self._page(OPERATIONS["suppressions.list"], (), params, options)

    async def lookup(
        self, params: SuppressionsLookupParams, *, options: RequestOptions | None = None
    ) -> tuple[Suppression, ResponseMeta]:
        """Look up an address."""
        return await self._call(OPERATIONS["suppressions.lookup"], (), params, options)

    async def remove(
        self,
        params: SuppressionsRemoveParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[SuppressionsRemoved, ResponseMeta]:
        """Remove suppressions in bulk."""
        return await self._call(OPERATIONS["suppressions.remove"], (), params, options)


class AsyncSuppressionsResource(AsyncResource):
    """`client.suppressions`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncSuppressionsWithResponse(client)

    async def add(
        self, params: SuppressionsAddParams, *, options: RequestOptions | None = None
    ) -> SuppressionAdded:
        """Add addresses to the suppression list."""
        return await self._call(OPERATIONS["suppressions.add"], (), params, options)

    async def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> SuppressionDeleted:
        """Remove a suppression."""
        return await self._call(OPERATIONS["suppressions.delete"], (id,), None, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> Suppression:
        """Retrieve a suppression."""
        return await self._call(OPERATIONS["suppressions.get"], (id,), None, options)

    def list(
        self, params: SuppressionsListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.AsyncPager[Suppression]:
        """List suppressions."""
        return self._page(OPERATIONS["suppressions.list"], (), params, options)

    async def lookup(
        self, params: SuppressionsLookupParams, *, options: RequestOptions | None = None
    ) -> Suppression:
        """Look up an address."""
        return await self._call(OPERATIONS["suppressions.lookup"], (), params, options)

    async def remove(
        self,
        params: SuppressionsRemoveParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> SuppressionsRemoved:
        """Remove suppressions in bulk."""
        return await self._call(OPERATIONS["suppressions.remove"], (), params, options)
