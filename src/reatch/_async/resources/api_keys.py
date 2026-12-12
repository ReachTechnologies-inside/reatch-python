# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.api_keys`: api_keys operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async import _pagination
from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import (
    ApiKey,
    ApiKeyCreated,
    ApiKeyDeleted,
    ApiKeysCreateParams,
    ApiKeysListParams,
    ApiKeysUpdateParams,
)
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient


class AsyncApiKeysWithResponse(AsyncResourceWithResponse):
    """`client.api_keys` with the response metadata."""

    async def create(
        self, params: ApiKeysCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[ApiKeyCreated, ResponseMeta]:
        """Create an API key."""
        return await self._call(OPERATIONS["api_keys.create"], (), params, options)

    async def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[ApiKeyDeleted, ResponseMeta]:
        """Revoke an API key."""
        return await self._call(OPERATIONS["api_keys.delete"], (id,), None, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[ApiKey, ResponseMeta]:
        """Retrieve an API key."""
        return await self._call(OPERATIONS["api_keys.get"], (id,), None, options)

    async def list(
        self, params: ApiKeysListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.AsyncPage[ApiKey], ResponseMeta]:
        """List API keys."""
        return await self._page(OPERATIONS["api_keys.list"], (), params, options)

    async def update(
        self,
        id: str,
        /,
        params: ApiKeysUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[ApiKey, ResponseMeta]:
        """Update an API key."""
        return await self._call(OPERATIONS["api_keys.update"], (id,), params, options)


class AsyncApiKeysResource(AsyncResource):
    """`client.api_keys`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncApiKeysWithResponse(client)

    async def create(
        self, params: ApiKeysCreateParams, *, options: RequestOptions | None = None
    ) -> ApiKeyCreated:
        """Create an API key."""
        return await self._call(OPERATIONS["api_keys.create"], (), params, options)

    async def delete(self, id: str, /, *, options: RequestOptions | None = None) -> ApiKeyDeleted:
        """Revoke an API key."""
        return await self._call(OPERATIONS["api_keys.delete"], (id,), None, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> ApiKey:
        """Retrieve an API key."""
        return await self._call(OPERATIONS["api_keys.get"], (id,), None, options)

    def list(
        self, params: ApiKeysListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.AsyncPager[ApiKey]:
        """List API keys."""
        return self._page(OPERATIONS["api_keys.list"], (), params, options)

    async def update(
        self,
        id: str,
        /,
        params: ApiKeysUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> ApiKey:
        """Update an API key."""
        return await self._call(OPERATIONS["api_keys.update"], (id,), params, options)
