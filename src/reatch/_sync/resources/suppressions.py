# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.suppressions`: suppressions operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync import _pagination
from reatch._sync.resources._base import Resource, ResourceWithResponse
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
    from reatch._sync._client import Client


class SuppressionsWithResponse(ResourceWithResponse):
    """`client.suppressions` with the response metadata."""

    def add(
        self, params: SuppressionsAddParams, *, options: RequestOptions | None = None
    ) -> tuple[SuppressionAdded, ResponseMeta]:
        """Add addresses to the suppression list."""
        return self._call(OPERATIONS["suppressions.add"], (), params, options)

    def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[SuppressionDeleted, ResponseMeta]:
        """Remove a suppression."""
        return self._call(OPERATIONS["suppressions.delete"], (id,), None, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Suppression, ResponseMeta]:
        """Retrieve a suppression."""
        return self._call(OPERATIONS["suppressions.get"], (id,), None, options)

    def list(
        self, params: SuppressionsListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.Page[Suppression], ResponseMeta]:
        """List suppressions."""
        return self._page(OPERATIONS["suppressions.list"], (), params, options)

    def lookup(
        self, params: SuppressionsLookupParams, *, options: RequestOptions | None = None
    ) -> tuple[Suppression, ResponseMeta]:
        """Look up an address."""
        return self._call(OPERATIONS["suppressions.lookup"], (), params, options)

    def remove(
        self,
        params: SuppressionsRemoveParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[SuppressionsRemoved, ResponseMeta]:
        """Remove suppressions in bulk."""
        return self._call(OPERATIONS["suppressions.remove"], (), params, options)


class SuppressionsResource(Resource):
    """`client.suppressions`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = SuppressionsWithResponse(client)

    def add(
        self, params: SuppressionsAddParams, *, options: RequestOptions | None = None
    ) -> SuppressionAdded:
        """Add addresses to the suppression list."""
        return self._call(OPERATIONS["suppressions.add"], (), params, options)

    def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> SuppressionDeleted:
        """Remove a suppression."""
        return self._call(OPERATIONS["suppressions.delete"], (id,), None, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> Suppression:
        """Retrieve a suppression."""
        return self._call(OPERATIONS["suppressions.get"], (id,), None, options)

    def list(
        self, params: SuppressionsListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.Page[Suppression]:
        """List suppressions."""
        return self._page(OPERATIONS["suppressions.list"], (), params, options)

    def lookup(
        self, params: SuppressionsLookupParams, *, options: RequestOptions | None = None
    ) -> Suppression:
        """Look up an address."""
        return self._call(OPERATIONS["suppressions.lookup"], (), params, options)

    def remove(
        self,
        params: SuppressionsRemoveParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> SuppressionsRemoved:
        """Remove suppressions in bulk."""
        return self._call(OPERATIONS["suppressions.remove"], (), params, options)
