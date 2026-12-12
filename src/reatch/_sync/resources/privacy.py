# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.privacy`: privacy operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync import _pagination
from reatch._sync.resources._base import Resource, ResourceWithResponse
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
    from reatch._sync._client import Client


class PrivacyErasuresWithResponse(ResourceWithResponse):
    """`client.privacy.erasures` with the response metadata."""

    def create(
        self, params: PrivacyErasuresCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyRequest, ResponseMeta]:
        """Erase a data subject."""
        return self._call(OPERATIONS["privacy.erasures.create"], (), params, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyErasure, ResponseMeta]:
        """Retrieve an erasure."""
        return self._call(OPERATIONS["privacy.erasures.get"], (id,), None, options)


class PrivacyErasuresResource(Resource):
    """`client.privacy.erasures`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyErasuresWithResponse(client)

    def create(
        self, params: PrivacyErasuresCreateParams, *, options: RequestOptions | None = None
    ) -> PrivacyRequest:
        """Erase a data subject."""
        return self._call(OPERATIONS["privacy.erasures.create"], (), params, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> PrivacyErasure:
        """Retrieve an erasure."""
        return self._call(OPERATIONS["privacy.erasures.get"], (id,), None, options)


class PrivacyExportsWithResponse(ResourceWithResponse):
    """`client.privacy.exports` with the response metadata."""

    def create(
        self, params: PrivacyExportsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyRequest, ResponseMeta]:
        """Export a data subject's data."""
        return self._call(OPERATIONS["privacy.exports.create"], (), params, options)

    def download(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[bytes, ResponseMeta]:
        """Download an export."""
        return self._call(OPERATIONS["privacy.exports.download"], (id,), None, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyExport, ResponseMeta]:
        """Retrieve an export."""
        return self._call(OPERATIONS["privacy.exports.get"], (id,), None, options)


class PrivacyExportsResource(Resource):
    """`client.privacy.exports`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyExportsWithResponse(client)

    def create(
        self, params: PrivacyExportsCreateParams, *, options: RequestOptions | None = None
    ) -> PrivacyRequest:
        """Export a data subject's data."""
        return self._call(OPERATIONS["privacy.exports.create"], (), params, options)

    def download(self, id: str, /, *, options: RequestOptions | None = None) -> bytes:
        """Download an export."""
        return self._call(OPERATIONS["privacy.exports.download"], (id,), None, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> PrivacyExport:
        """Retrieve an export."""
        return self._call(OPERATIONS["privacy.exports.get"], (id,), None, options)


class PrivacyObjectionsWithResponse(ResourceWithResponse):
    """`client.privacy.objections` with the response metadata."""

    def create(
        self, params: PrivacyObjectionsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[PrivacyObjection, ResponseMeta]:
        """Record an objection."""
        return self._call(OPERATIONS["privacy.objections.create"], (), params, options)


class PrivacyObjectionsResource(Resource):
    """`client.privacy.objections`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyObjectionsWithResponse(client)

    def create(
        self, params: PrivacyObjectionsCreateParams, *, options: RequestOptions | None = None
    ) -> PrivacyObjection:
        """Record an objection."""
        return self._call(OPERATIONS["privacy.objections.create"], (), params, options)


class PrivacyPurgesWithResponse(ResourceWithResponse):
    """`client.privacy.purges` with the response metadata."""

    def list(
        self,
        params: PrivacyPurgesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.Page[PurgeRecord], ResponseMeta]:
        """List purge records."""
        return self._page(OPERATIONS["privacy.purges.list"], (), params, options)


class PrivacyPurgesResource(Resource):
    """`client.privacy.purges`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyPurgesWithResponse(client)

    def list(
        self,
        params: PrivacyPurgesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.Page[PurgeRecord]:
        """List purge records."""
        return self._page(OPERATIONS["privacy.purges.list"], (), params, options)


class PrivacyRequestsWithResponse(ResourceWithResponse):
    """`client.privacy.requests` with the response metadata."""

    def list(
        self,
        params: PrivacyRequestsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.Page[PrivacyRequest], ResponseMeta]:
        """List privacy requests."""
        return self._page(OPERATIONS["privacy.requests.list"], (), params, options)


class PrivacyRequestsResource(Resource):
    """`client.privacy.requests`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyRequestsWithResponse(client)

    def list(
        self,
        params: PrivacyRequestsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.Page[PrivacyRequest]:
        """List privacy requests."""
        return self._page(OPERATIONS["privacy.requests.list"], (), params, options)


class PrivacyRestrictionsWithResponse(ResourceWithResponse):
    """`client.privacy.restrictions` with the response metadata."""

    def create(
        self, params: PrivacyRestrictionsCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[Restriction, ResponseMeta]:
        """Restrict processing of an address."""
        return self._call(OPERATIONS["privacy.restrictions.create"], (), params, options)

    def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Restriction, ResponseMeta]:
        """Lift a restriction."""
        return self._call(OPERATIONS["privacy.restrictions.delete"], (id,), None, options)


class PrivacyRestrictionsResource(Resource):
    """`client.privacy.restrictions`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyRestrictionsWithResponse(client)

    def create(
        self, params: PrivacyRestrictionsCreateParams, *, options: RequestOptions | None = None
    ) -> Restriction:
        """Restrict processing of an address."""
        return self._call(OPERATIONS["privacy.restrictions.create"], (), params, options)

    def delete(self, id: str, /, *, options: RequestOptions | None = None) -> Restriction:
        """Lift a restriction."""
        return self._call(OPERATIONS["privacy.restrictions.delete"], (id,), None, options)


class PrivacyRetentionWithResponse(ResourceWithResponse):
    """`client.privacy.retention` with the response metadata."""

    def get(
        self, *, options: RequestOptions | None = None
    ) -> tuple[RetentionPolicy, ResponseMeta]:
        """Retrieve the retention settings."""
        return self._call(OPERATIONS["privacy.retention.get"], (), None, options)

    def update(
        self,
        params: PrivacyRetentionUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[RetentionPolicy, ResponseMeta]:
        """Change the retention settings."""
        return self._call(OPERATIONS["privacy.retention.update"], (), params, options)


class PrivacyRetentionResource(Resource):
    """`client.privacy.retention`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacyRetentionWithResponse(client)

    def get(self, *, options: RequestOptions | None = None) -> RetentionPolicy:
        """Retrieve the retention settings."""
        return self._call(OPERATIONS["privacy.retention.get"], (), None, options)

    def update(
        self,
        params: PrivacyRetentionUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> RetentionPolicy:
        """Change the retention settings."""
        return self._call(OPERATIONS["privacy.retention.update"], (), params, options)


class PrivacySubjectsWithResponse(ResourceWithResponse):
    """`client.privacy.subjects` with the response metadata."""

    def search(
        self, params: PrivacySubjectsSearchParams, *, options: RequestOptions | None = None
    ) -> tuple[SubjectSearch, ResponseMeta]:
        """Search for a data subject."""
        return self._call(OPERATIONS["privacy.subjects.search"], (), params, options)


class PrivacySubjectsResource(Resource):
    """`client.privacy.subjects`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = PrivacySubjectsWithResponse(client)

    def search(
        self, params: PrivacySubjectsSearchParams, *, options: RequestOptions | None = None
    ) -> SubjectSearch:
        """Search for a data subject."""
        return self._call(OPERATIONS["privacy.subjects.search"], (), params, options)


class PrivacyWithResponse(ResourceWithResponse):
    """`client.privacy` with the response metadata."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.erasures = PrivacyErasuresWithResponse(client)
        self.exports = PrivacyExportsWithResponse(client)
        self.objections = PrivacyObjectionsWithResponse(client)
        self.purges = PrivacyPurgesWithResponse(client)
        self.requests = PrivacyRequestsWithResponse(client)
        self.restrictions = PrivacyRestrictionsWithResponse(client)
        self.retention = PrivacyRetentionWithResponse(client)
        self.subjects = PrivacySubjectsWithResponse(client)


class PrivacyResource(Resource):
    """`client.privacy`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.erasures = PrivacyErasuresResource(client)
        self.exports = PrivacyExportsResource(client)
        self.objections = PrivacyObjectionsResource(client)
        self.purges = PrivacyPurgesResource(client)
        self.requests = PrivacyRequestsResource(client)
        self.restrictions = PrivacyRestrictionsResource(client)
        self.retention = PrivacyRetentionResource(client)
        self.subjects = PrivacySubjectsResource(client)
        self.with_response = PrivacyWithResponse(client)
