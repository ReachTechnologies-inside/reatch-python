# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.webhooks`: webhooks operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from reatch._sync import _pagination
from reatch._sync.resources._base import Resource, ResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import (
    UnknownWebhookEvent,
    Webhook,
    WebhookAttempt,
    WebhookCreated,
    WebhookDeleted,
    WebhookDelivery,
    WebhookEvent,
    WebhooksCreateParams,
    WebhooksDeliveriesAttemptsListParams,
    WebhooksDeliveriesListParams,
    WebhookSecretRotated,
    WebhooksListParams,
    WebhooksUpdateParams,
)
from reatch._response import RequestOptions, ResponseMeta
from reatch._webhooks import DEFAULT_TOLERANCE_SECONDS, SupportsGet, verify

if TYPE_CHECKING:
    from reatch._sync._client import Client


class WebhooksDeliveriesAttemptsWithResponse(ResourceWithResponse):
    """`client.webhooks.deliveries.attempts` with the response metadata."""

    def list(
        self,
        webhook_id: str,
        delivery_id: str,
        /,
        params: WebhooksDeliveriesAttemptsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.Page[WebhookAttempt], ResponseMeta]:
        """List the attempts of a delivery."""
        return self._page(
            OPERATIONS["webhooks.deliveries.attempts.list"],
            (
                webhook_id,
                delivery_id,
            ),
            params,
            options,
        )


class WebhooksDeliveriesAttemptsResource(Resource):
    """`client.webhooks.deliveries.attempts`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = WebhooksDeliveriesAttemptsWithResponse(client)

    def list(
        self,
        webhook_id: str,
        delivery_id: str,
        /,
        params: WebhooksDeliveriesAttemptsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.Page[WebhookAttempt]:
        """List the attempts of a delivery."""
        return self._page(
            OPERATIONS["webhooks.deliveries.attempts.list"],
            (
                webhook_id,
                delivery_id,
            ),
            params,
            options,
        )


class WebhooksDeliveriesWithResponse(ResourceWithResponse):
    """`client.webhooks.deliveries` with the response metadata."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.attempts = WebhooksDeliveriesAttemptsWithResponse(client)

    def get(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDelivery, ResponseMeta]:
        """Retrieve a delivery."""
        return self._call(
            OPERATIONS["webhooks.deliveries.get"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )

    def list(
        self,
        webhook_id: str,
        /,
        params: WebhooksDeliveriesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.Page[WebhookDelivery], ResponseMeta]:
        """List deliveries of a webhook endpoint."""
        return self._page(
            OPERATIONS["webhooks.deliveries.list"], (webhook_id,), params, options
        )

    def replay(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDelivery, ResponseMeta]:
        """Replay a delivery."""
        return self._call(
            OPERATIONS["webhooks.deliveries.replay"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )


class WebhooksDeliveriesResource(Resource):
    """`client.webhooks.deliveries`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.attempts = WebhooksDeliveriesAttemptsResource(client)
        self.with_response = WebhooksDeliveriesWithResponse(client)

    def get(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> WebhookDelivery:
        """Retrieve a delivery."""
        return self._call(
            OPERATIONS["webhooks.deliveries.get"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )

    def list(
        self,
        webhook_id: str,
        /,
        params: WebhooksDeliveriesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.Page[WebhookDelivery]:
        """List deliveries of a webhook endpoint."""
        return self._page(OPERATIONS["webhooks.deliveries.list"], (webhook_id,), params, options)

    def replay(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> WebhookDelivery:
        """Replay a delivery."""
        return self._call(
            OPERATIONS["webhooks.deliveries.replay"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )


class WebhooksWithResponse(ResourceWithResponse):
    """`client.webhooks` with the response metadata."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.deliveries = WebhooksDeliveriesWithResponse(client)

    def create(
        self, params: WebhooksCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[WebhookCreated, ResponseMeta]:
        """Create a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.create"], (), params, options)

    def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDeleted, ResponseMeta]:
        """Delete a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.delete"], (id,), None, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Webhook, ResponseMeta]:
        """Retrieve a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.get"], (id,), None, options)

    def list(
        self, params: WebhooksListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.Page[Webhook], ResponseMeta]:
        """List webhook endpoints."""
        return self._page(OPERATIONS["webhooks.list"], (), params, options)

    def rotate_secret(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookSecretRotated, ResponseMeta]:
        """Rotate the signing secret."""
        return self._call(OPERATIONS["webhooks.rotate_secret"], (id,), None, options)

    def test(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDelivery, ResponseMeta]:
        """Send a test event."""
        return self._call(OPERATIONS["webhooks.test"], (id,), None, options)

    def update(
        self,
        id: str,
        /,
        params: WebhooksUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[Webhook, ResponseMeta]:
        """Update a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.update"], (id,), params, options)


class WebhooksResource(Resource):
    """`client.webhooks`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.deliveries = WebhooksDeliveriesResource(client)
        self.with_response = WebhooksWithResponse(client)

    def create(
        self, params: WebhooksCreateParams, *, options: RequestOptions | None = None
    ) -> WebhookCreated:
        """Create a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.create"], (), params, options)

    def delete(self, id: str, /, *, options: RequestOptions | None = None) -> WebhookDeleted:
        """Delete a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.delete"], (id,), None, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> Webhook:
        """Retrieve a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.get"], (id,), None, options)

    def list(
        self, params: WebhooksListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.Page[Webhook]:
        """List webhook endpoints."""
        return self._page(OPERATIONS["webhooks.list"], (), params, options)

    def rotate_secret(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> WebhookSecretRotated:
        """Rotate the signing secret."""
        return self._call(OPERATIONS["webhooks.rotate_secret"], (id,), None, options)

    def test(self, id: str, /, *, options: RequestOptions | None = None) -> WebhookDelivery:
        """Send a test event."""
        return self._call(OPERATIONS["webhooks.test"], (id,), None, options)

    def update(
        self,
        id: str,
        /,
        params: WebhooksUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Webhook:
        """Update a webhook endpoint."""
        return self._call(OPERATIONS["webhooks.update"], (id,), params, options)

    def verify(
        self,
        *,
        payload: str | bytes | bytearray | memoryview,
        headers: Mapping[str, str] | SupportsGet,
        secret: str,
        tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
    ) -> WebhookEvent | UnknownWebhookEvent:
        """Verify a webhook signature locally and return its event (no request is sent)."""
        return verify(
            payload=payload, headers=headers, secret=secret, tolerance_seconds=tolerance_seconds
        )
