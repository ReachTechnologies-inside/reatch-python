# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.batch`: batch operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync.resources._base import Resource, ResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import BatchCreated, BatchSendParams
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._sync._client import Client


class BatchWithResponse(ResourceWithResponse):
    """`client.batch` with the response metadata."""

    def send(
        self, params: BatchSendParams, *, options: RequestOptions | None = None
    ) -> tuple[BatchCreated, ResponseMeta]:
        """Send a batch of emails."""
        return self._call(OPERATIONS["batch.send"], (), params, options)


class BatchResource(Resource):
    """`client.batch`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = BatchWithResponse(client)

    def send(
        self, params: BatchSendParams, *, options: RequestOptions | None = None
    ) -> BatchCreated:
        """Send a batch of emails."""
        return self._call(OPERATIONS["batch.send"], (), params, options)
