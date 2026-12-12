# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.webhooks`: webhooks operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from reatch._async import _pagination
from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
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
    from reatch._async._client import AsyncClient


class AsyncWebhooksDeliveriesAttemptsWithResponse(AsyncResourceWithResponse):
    """`client.webhooks.deliveries.attempts` with the response metadata."""

    async def list(
        self,
        webhook_id: str,
        delivery_id: str,
        /,
        params: WebhooksDeliveriesAttemptsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.AsyncPage[WebhookAttempt], ResponseMeta]:
        """List the attempts of a delivery."""
        return await self._page(
            OPERATIONS["webhooks.deliveries.attempts.list"],
            (
                webhook_id,
                delivery_id,
            ),
            params,
            options,
        )


class AsyncWebhooksDeliveriesAttemptsResource(AsyncResource):
    """`client.webhooks.deliveries.attempts`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncWebhooksDeliveriesAttemptsWithResponse(client)

    def list(
        self,
        webhook_id: str,
        delivery_id: str,
        /,
        params: WebhooksDeliveriesAttemptsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.AsyncPager[WebhookAttempt]:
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


class AsyncWebhooksDeliveriesWithResponse(AsyncResourceWithResponse):
    """`client.webhooks.deliveries` with the response metadata."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.attempts = AsyncWebhooksDeliveriesAttemptsWithResponse(client)

    async def get(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDelivery, ResponseMeta]:
        """Retrieve a delivery."""
        return await self._call(
            OPERATIONS["webhooks.deliveries.get"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )

    async def list(
        self,
        webhook_id: str,
        /,
        params: WebhooksDeliveriesListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.AsyncPage[WebhookDelivery], ResponseMeta]:
        """List deliveries of a webhook endpoint."""
        return await self._page(
            OPERATIONS["webhooks.deliveries.list"], (webhook_id,), params, options
        )

    async def replay(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDelivery, ResponseMeta]:
        """Replay a delivery."""
        return await self._call(
            OPERATIONS["webhooks.deliveries.replay"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )


class AsyncWebhooksDeliveriesResource(AsyncResource):
    """`client.webhooks.deliveries`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.attempts = AsyncWebhooksDeliveriesAttemptsResource(client)
        self.with_response = AsyncWebhooksDeliveriesWithResponse(client)

    async def get(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> WebhookDelivery:
        """Retrieve a delivery."""
        return await self._call(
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
    ) -> _pagination.AsyncPager[WebhookDelivery]:
        """List deliveries of a webhook endpoint."""
        return self._page(OPERATIONS["webhooks.deliveries.list"], (webhook_id,), params, options)

    async def replay(
        self, webhook_id: str, delivery_id: str, /, *, options: RequestOptions | None = None
    ) -> WebhookDelivery:
        """Replay a delivery."""
        return await self._call(
            OPERATIONS["webhooks.deliveries.replay"],
            (
                webhook_id,
                delivery_id,
            ),
            None,
            options,
        )


class AsyncWebhooksWithResponse(AsyncResourceWithResponse):
    """`client.webhooks` with the response metadata."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.deliveries = AsyncWebhooksDeliveriesWithResponse(client)

    async def create(
        self, params: WebhooksCreateParams, *, options: RequestOptions | None = None
    ) -> tuple[WebhookCreated, ResponseMeta]:
        """Create a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.create"], (), params, options)

    async def delete(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDeleted, ResponseMeta]:
        """Delete a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.delete"], (id,), None, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Webhook, ResponseMeta]:
        """Retrieve a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.get"], (id,), None, options)

    async def list(
        self, params: WebhooksListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.AsyncPage[Webhook], ResponseMeta]:
        """List webhook endpoints."""
        return await self._page(OPERATIONS["webhooks.list"], (), params, options)

    async def rotate_secret(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookSecretRotated, ResponseMeta]:
        """Rotate the signing secret."""
        return await self._call(OPERATIONS["webhooks.rotate_secret"], (id,), None, options)

    async def test(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[WebhookDelivery, ResponseMeta]:
        """Send a test event."""
        return await self._call(OPERATIONS["webhooks.test"], (id,), None, options)

    async def update(
        self,
        id: str,
        /,
        params: WebhooksUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[Webhook, ResponseMeta]:
        """Update a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.update"], (id,), params, options)


class AsyncWebhooksResource(AsyncResource):
    """`client.webhooks`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.deliveries = AsyncWebhooksDeliveriesResource(client)
        self.with_response = AsyncWebhooksWithResponse(client)

    async def create(
        self, params: WebhooksCreateParams, *, options: RequestOptions | None = None
    ) -> WebhookCreated:
        """Create a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.create"], (), params, options)

    async def delete(self, id: str, /, *, options: RequestOptions | None = None) -> WebhookDeleted:
        """Delete a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.delete"], (id,), None, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> Webhook:
        """Retrieve a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.get"], (id,), None, options)

    def list(
        self, params: WebhooksListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.AsyncPager[Webhook]:
        """List webhook endpoints."""
        return self._page(OPERATIONS["webhooks.list"], (), params, options)

    async def rotate_secret(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> WebhookSecretRotated:
        """Rotate the signing secret."""
        return await self._call(OPERATIONS["webhooks.rotate_secret"], (id,), None, options)

    async def test(self, id: str, /, *, options: RequestOptions | None = None) -> WebhookDelivery:
        """Send a test event."""
        return await self._call(OPERATIONS["webhooks.test"], (id,), None, options)

    async def update(
        self,
        id: str,
        /,
        params: WebhooksUpdateParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Webhook:
        """Update a webhook endpoint."""
        return await self._call(OPERATIONS["webhooks.update"], (id,), params, options)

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
