# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.batch`: batch operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import BatchCreated, BatchSendParams
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient


class AsyncBatchWithResponse(AsyncResourceWithResponse):
    """`client.batch` with the response metadata."""

    async def send(
        self, params: BatchSendParams, *, options: RequestOptions | None = None
    ) -> tuple[BatchCreated, ResponseMeta]:
        """Send a batch of emails."""
        return await self._call(OPERATIONS["batch.send"], (), params, options)


class AsyncBatchResource(AsyncResource):
    """`client.batch`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncBatchWithResponse(client)

    async def send(
        self, params: BatchSendParams, *, options: RequestOptions | None = None
    ) -> BatchCreated:
        """Send a batch of emails."""
        return await self._call(OPERATIONS["batch.send"], (), params, options)
