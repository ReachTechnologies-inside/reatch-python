# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.usage`: usage operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import Usage
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient


class AsyncUsageWithResponse(AsyncResourceWithResponse):
    """`client.usage` with the response metadata."""

    async def get(self, *, options: RequestOptions | None = None) -> tuple[Usage, ResponseMeta]:
        """Retrieve usage."""
        return await self._call(OPERATIONS["usage.get"], (), None, options)


class AsyncUsageResource(AsyncResource):
    """`client.usage`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncUsageWithResponse(client)

    async def get(self, *, options: RequestOptions | None = None) -> Usage:
        """Retrieve usage."""
        return await self._call(OPERATIONS["usage.get"], (), None, options)
