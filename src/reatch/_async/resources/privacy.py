# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.privacy`: privacy operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async import _pagination
from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import (
    PrivacyErasure,
    PrivacyErasuresCreateParams,
    PrivacyExport,
    PrivacyExportsCreateParams,
    PrivacyObjection,
    PrivacyObjectionsCreateParams,
    PrivacyPurgesListParams,
    PrivacyRequest,
    PrivacyRequestsListParams,
    PrivacyRestrictionsCreateParams,
    PrivacyRetentionUpdateParams,
    PrivacySubjectsSearchParams,
    PurgeRecord,
    Restriction,
    RetentionPolicy,
    SubjectSearch,
)
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient


class AsyncPrivacyErasuresWithResponse(AsyncResourceWithResponse):
    """`client.privacy.erasures` with the response metadata."""

    async def create(
        self, params: PrivacyErasuresCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyRequest, ResponseMeta]:
        """Erase a data subject."""
        return await self._call(OPERATIONS["privacy.erasures.create"], (), params, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyErasure, ResponseMeta]:
        """Retrieve an erasure."""
        return await self._call(OPERATIONS["privacy.erasures.get"], (id,), None, options)


class AsyncPrivacyErasuresResource(AsyncResource):
    """`client.privacy.erasures`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyErasuresWithResponse(client)

    async def create(
        self, params: PrivacyErasuresCreateParams, *, options: RequestOptions | None = None
    ) -> PrivacyRequest:
        """Erase a data subject."""
        return await self._call(OPERATIONS["privacy.erasures.create"], (), params, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> PrivacyErasure:
        """Retrieve an erasure."""
        return await self._call(OPERATIONS["privacy.erasures.get"], (id,), None, options)


class AsyncPrivacyExportsWithResponse(AsyncResourceWithResponse):
    """`client.privacy.exports` with the response metadata."""

    async def create(
        self, params: PrivacyExportsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyRequest, ResponseMeta]:
        """Export a data subject's data."""
        return await self._call(OPERATIONS["privacy.exports.create"], (), params, options)

    async def download(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[bytes, ResponseMeta]:
        """Download an export."""
        return await self._call(OPERATIONS["privacy.exports.download"], (id,), None, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyExport, ResponseMeta]:
        """Retrieve an export."""
        return await self._call(OPERATIONS["privacy.exports.get"], (id,), None, options)


class AsyncPrivacyExportsResource(AsyncResource):
    """`client.privacy.exports`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyExportsWithResponse(client)

    async def create(
        self, params: PrivacyExportsCreateParams, *, options: RequestOptions | None = None
    ) -> PrivacyRequest:
        """Export a data subject's data."""
        return await self._call(OPERATIONS["privacy.exports.create"], (), params, options)

    async def download(self, id: str, /, *, options: RequestOptions | None = None) -> bytes:
        """Download an export."""
        return await self._call(OPERATIONS["privacy.exports.download"], (id,), None, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> PrivacyExport:
        """Retrieve an export."""
        return await self._call(OPERATIONS["privacy.exports.get"], (id,), None, options)


class AsyncPrivacyObjectionsWithResponse(AsyncResourceWithResponse):
    """`client.privacy.objections` with the response metadata."""

    async def create(
        self, params: PrivacyObjectionsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyObjection, ResponseMeta]:
        """Record an objection."""
        return await self._call(OPERATIONS["privacy.objections.create"], (), params, options)


class AsyncPrivacyObjectionsResource(AsyncResource):
    """`client.privacy.objections`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyObjectionsWithResponse(client)

    async def create(
        self, params: PrivacyObjectionsCreateParams, *, options: RequestOptions | None = None
    ) -> PrivacyObjection:
        """Record an objection."""
        return await self._call(OPERATIONS["privacy.objections.create"], (), params, options)


class AsyncPrivacyPurgesWithResponse(AsyncResourceWithResponse):
    """`client.privacy.purges` with the response metadata."""

    async def list(
        self,
        params: PrivacyPurgesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.AsyncPage[PurgeRecord], ResponseMeta]:
        """List purge records."""
        return await self._page(OPERATIONS["privacy.purges.list"], (), params, options)


class AsyncPrivacyPurgesResource(AsyncResource):
    """`client.privacy.purges`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyPurgesWithResponse(client)

    def list(
        self,
        params: PrivacyPurgesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.AsyncPager[PurgeRecord]:
        """List purge records."""
        return self._page(OPERATIONS["privacy.purges.list"], (), params, options)


class AsyncPrivacyRequestsWithResponse(AsyncResourceWithResponse):
    """`client.privacy.requests` with the response metadata."""

    async def list(
        self,
        params: PrivacyRequestsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.AsyncPage[PrivacyRequest], ResponseMeta]:
        """List privacy requests."""
        return await self._page(OPERATIONS["privacy.requests.list"], (), params, options)


class AsyncPrivacyRequestsResource(AsyncResource):
    """`client.privacy.requests`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyRequestsWithResponse(client)

    def list(
        self,
        params: PrivacyRequestsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.AsyncPager[PrivacyRequest]:
        """List privacy requests."""
        return self._page(OPERATIONS["privacy.requests.list"], (), params, options)


class AsyncPrivacyRestrictionsWithResponse(AsyncResourceWithResponse):
    """`client.privacy.restrictions` with the response metadata."""

    async def create(
        self, params: PrivacyRestrictionsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[Restriction, ResponseMeta]:
        """Restrict processing of an address."""
        return await self._call(OPERATIONS["privacy.restrictions.create"], (), params, options)

    async def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Restriction, ResponseMeta]:
        """Lift a restriction."""
        return await self._call(OPERATIONS["privacy.restrictions.delete"], (id,), None, options)


class AsyncPrivacyRestrictionsResource(AsyncResource):
    """`client.privacy.restrictions`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyRestrictionsWithResponse(client)

    async def create(
        self, params: PrivacyRestrictionsCreateParams, *, options: RequestOptions | None = None
    ) -> Restriction:
        """Restrict processing of an address."""
        return await self._call(OPERATIONS["privacy.restrictions.create"], (), params, options)

    async def delete(self, id: str, /, *, options: RequestOptions | None = None) -> Restriction:
        """Lift a restriction."""
        return await self._call(OPERATIONS["privacy.restrictions.delete"], (id,), None, options)


class AsyncPrivacyRetentionWithResponse(AsyncResourceWithResponse):
    """`client.privacy.retention` with the response metadata."""

    async def get(
        self, *, options: RequestOptions | None = None
    ) -> tuple[RetentionPolicy, ResponseMeta]:
        """Retrieve the retention settings."""
        return await self._call(OPERATIONS["privacy.retention.get"], (), None, options)

    async def update(
        self,
        params: PrivacyRetentionUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[RetentionPolicy, ResponseMeta]:
        """Change the retention settings."""
        return await self._call(OPERATIONS["privacy.retention.update"], (), params, options)


class AsyncPrivacyRetentionResource(AsyncResource):
    """`client.privacy.retention`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacyRetentionWithResponse(client)

    async def get(self, *, options: RequestOptions | None = None) -> RetentionPolicy:
        """Retrieve the retention settings."""
        return await self._call(OPERATIONS["privacy.retention.get"], (), None, options)

    async def update(
        self,
        params: PrivacyRetentionUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> RetentionPolicy:
        """Change the retention settings."""
        return await self._call(OPERATIONS["privacy.retention.update"], (), params, options)


class AsyncPrivacySubjectsWithResponse(AsyncResourceWithResponse):
    """`client.privacy.subjects` with the response metadata."""

    async def search(
        self, params: PrivacySubjectsSearchParams, *, options: RequestOptions | None = None
    ) -> tuple[SubjectSearch, ResponseMeta]:
        """Search for a data subject."""
        return await self._call(OPERATIONS["privacy.subjects.search"], (), params, options)


class AsyncPrivacySubjectsResource(AsyncResource):
    """`client.privacy.subjects`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncPrivacySubjectsWithResponse(client)

    async def search(
        self, params: PrivacySubjectsSearchParams, *, options: RequestOptions | None = None
    ) -> SubjectSearch:
        """Search for a data subject."""
        return await self._call(OPERATIONS["privacy.subjects.search"], (), params, options)


class AsyncPrivacyWithResponse(AsyncResourceWithResponse):
    """`client.privacy` with the response metadata."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.erasures = AsyncPrivacyErasuresWithResponse(client)
        self.exports = AsyncPrivacyExportsWithResponse(client)
        self.objections = AsyncPrivacyObjectionsWithResponse(client)
        self.purges = AsyncPrivacyPurgesWithResponse(client)
        self.requests = AsyncPrivacyRequestsWithResponse(client)
        self.restrictions = AsyncPrivacyRestrictionsWithResponse(client)
        self.retention = AsyncPrivacyRetentionWithResponse(client)
        self.subjects = AsyncPrivacySubjectsWithResponse(client)


class AsyncPrivacyResource(AsyncResource):
    """`client.privacy`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.erasures = AsyncPrivacyErasuresResource(client)
        self.exports = AsyncPrivacyExportsResource(client)
        self.objections = AsyncPrivacyObjectionsResource(client)
        self.purges = AsyncPrivacyPurgesResource(client)
        self.requests = AsyncPrivacyRequestsResource(client)
        self.restrictions = AsyncPrivacyRestrictionsResource(client)
        self.retention = AsyncPrivacyRetentionResource(client)
        self.subjects = AsyncPrivacySubjectsResource(client)
        self.with_response = AsyncPrivacyWithResponse(client)
