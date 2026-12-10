# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.usage`: usage operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync.resources._base import Resource, ResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import Usage
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._sync._client import Client


class UsageWithResponse(ResourceWithResponse):
    """`client.usage` with the response metadata."""

    def get(self, *, options: RequestOptions | None = None) -> tuple[Usage, ResponseMeta]:
        """Retrieve usage."""
        return self._call(OPERATIONS["usage.get"], (), None, options)


class UsageResource(Resource):
    """`client.usage`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = UsageWithResponse(client)

    def get(self, *, options: RequestOptions | None = None) -> Usage:
        """Retrieve usage."""
        return self._call(OPERATIONS["usage.get"], (), None, options)
