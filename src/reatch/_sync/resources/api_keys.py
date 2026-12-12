# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.api_keys`: api_keys operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync import _pagination
from reatch._sync.resources._base import Resource, ResourceWithResponse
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
    from reatch._sync._client import Client


class ApiKeysWithResponse(ResourceWithResponse):
    """`client.api_keys` with the response metadata."""

    def create(
        self, params: ApiKeysCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[ApiKeyCreated, ResponseMeta]:
        """Create an API key."""
        return self._call(OPERATIONS["api_keys.create"], (), params, options)

    def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[ApiKeyDeleted, ResponseMeta]:
        """Revoke an API key."""
        return self._call(OPERATIONS["api_keys.delete"], (id,), None, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[ApiKey, ResponseMeta]:
        """Retrieve an API key."""
        return self._call(OPERATIONS["api_keys.get"], (id,), None, options)

    def list(
        self, params: ApiKeysListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.Page[ApiKey], ResponseMeta]:
        """List API keys."""
        return self._page(OPERATIONS["api_keys.list"], (), params, options)

    def update(
        self,
        id: str,
        /,
        params: ApiKeysUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[ApiKey, ResponseMeta]:
        """Update an API key."""
        return self._call(OPERATIONS["api_keys.update"], (id,), params, options)


class ApiKeysResource(Resource):
    """`client.api_keys`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = ApiKeysWithResponse(client)

    def create(
        self, params: ApiKeysCreateParams, *, options: RequestOptions | None = None
    ) -> ApiKeyCreated:
        """Create an API key."""
        return self._call(OPERATIONS["api_keys.create"], (), params, options)

    def delete(self, id: str, /, *, options: RequestOptions | None = None) -> ApiKeyDeleted:
        """Revoke an API key."""
        return self._call(OPERATIONS["api_keys.delete"], (id,), None, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> ApiKey:
        """Retrieve an API key."""
        return self._call(OPERATIONS["api_keys.get"], (id,), None, options)

    def list(
        self, params: ApiKeysListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.Page[ApiKey]:
        """List API keys."""
        return self._page(OPERATIONS["api_keys.list"], (), params, options)

    def update(
        self,
        id: str,
        /,
        params: ApiKeysUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> ApiKey:
        """Update an API key."""
        return self._call(OPERATIONS["api_keys.update"], (id,), params, options)
