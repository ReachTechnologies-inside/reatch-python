# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`client.emails`: emails operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._async import _pagination
from reatch._async.resources._base import AsyncResource, AsyncResourceWithResponse
from reatch._generated.operations import OPERATIONS
from reatch._generated.types import (
    Attachment,
    AttachmentList,
    Email,
    EmailCreated,
    EmailEvent,
    EmailRecipient,
    EmailsEventsListParams,
    EmailsListParams,
    EmailsRecipientsListParams,
    EmailsSearchParams,
    EmailsSendParams,
    EmailSummary,
    EmailsUpdateParams,
)
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient


class AsyncEmailsAttachmentsWithResponse(AsyncResourceWithResponse):
    """`client.emails.attachments` with the response metadata."""

    async def get(
        self, email_id: str, attachment_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Attachment, ResponseMeta]:
        """Retrieve an attachment."""
        return await self._call(
            OPERATIONS["emails.attachments.get"],
            (
                email_id,
                attachment_id,
            ),
            None,
            options,
        )

    async def list(
        self, email_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[AttachmentList, ResponseMeta]:
        """List the attachments of an email."""
        return await self._call(OPERATIONS["emails.attachments.list"], (email_id,), None, options)


class AsyncEmailsAttachmentsResource(AsyncResource):
    """`client.emails.attachments`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncEmailsAttachmentsWithResponse(client)

    async def get(
        self, email_id: str, attachment_id: str, /, *, options: RequestOptions | None = None
    ) -> Attachment:
        """Retrieve an attachment."""
        return await self._call(
            OPERATIONS["emails.attachments.get"],
            (
                email_id,
                attachment_id,
            ),
            None,
            options,
        )

    async def list(
        self, email_id: str, /, *, options: RequestOptions | None = None
    ) -> AttachmentList:
        """List the attachments of an email."""
        return await self._call(OPERATIONS["emails.attachments.list"], (email_id,), None, options)


class AsyncEmailsEventsWithResponse(AsyncResourceWithResponse):
    """`client.emails.events` with the response metadata."""

    async def list(
        self,
        email_id: str,
        /,
        params: EmailsEventsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.AsyncPage[EmailEvent], ResponseMeta]:
        """List the events of an email."""
        return await self._page(OPERATIONS["emails.events.list"], (email_id,), params, options)


class AsyncEmailsEventsResource(AsyncResource):
    """`client.emails.events`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncEmailsEventsWithResponse(client)

    def list(
        self,
        email_id: str,
        /,
        params: EmailsEventsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.AsyncPager[EmailEvent]:
        """List the events of an email."""
        return self._page(OPERATIONS["emails.events.list"], (email_id,), params, options)


class AsyncEmailsRecipientsWithResponse(AsyncResourceWithResponse):
    """`client.emails.recipients` with the response metadata."""

    async def list(
        self,
        email_id: str,
        /,
        params: EmailsRecipientsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.AsyncPage[EmailRecipient], ResponseMeta]:
        """List the recipients of an email."""
        return await self._page(OPERATIONS["emails.recipients.list"], (email_id,), params, options)


class AsyncEmailsRecipientsResource(AsyncResource):
    """`client.emails.recipients`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.with_response = AsyncEmailsRecipientsWithResponse(client)

    def list(
        self,
        email_id: str,
        /,
        params: EmailsRecipientsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.AsyncPager[EmailRecipient]:
        """List the recipients of an email."""
        return self._page(OPERATIONS["emails.recipients.list"], (email_id,), params, options)


class AsyncEmailsWithResponse(AsyncResourceWithResponse):
    """`client.emails` with the response metadata."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.attachments = AsyncEmailsAttachmentsWithResponse(client)
        self.events = AsyncEmailsEventsWithResponse(client)
        self.recipients = AsyncEmailsRecipientsWithResponse(client)

    async def cancel(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Email, ResponseMeta]:
        """Cancel a scheduled email."""
        return await self._call(OPERATIONS["emails.cancel"], (id,), None, options)

    async def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Email, ResponseMeta]:
        """Retrieve an email."""
        return await self._call(OPERATIONS["emails.get"], (id,), None, options)

    async def list(
        self, params: EmailsListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.AsyncPage[EmailSummary], ResponseMeta]:
        """List emails."""
        return await self._page(OPERATIONS["emails.list"], (), params, options)

    async def search(
        self, params: EmailsSearchParams, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.AsyncPage[EmailSummary], ResponseMeta]:
        """Search emails by recipient."""
        return await self._page(OPERATIONS["emails.search"], (), params, options)

    async def send(
        self, params: EmailsSendParams, *, options: RequestOptions | None = None
    ) -> tuple[EmailCreated, ResponseMeta]:
        """Send an email."""
        return await self._call(OPERATIONS["emails.send"], (), params, options)

    async def update(
        self, id: str, /, params: EmailsUpdateParams, *, options: RequestOptions | None = None
    ) -> tuple[Email, ResponseMeta]:
        """Reschedule an email."""
        return await self._call(OPERATIONS["emails.update"], (id,), params, options)


class AsyncEmailsResource(AsyncResource):
    """`client.emails`."""

    def __init__(self, client: AsyncClient) -> None:
        super().__init__(client)
        self.attachments = AsyncEmailsAttachmentsResource(client)
        self.events = AsyncEmailsEventsResource(client)
        self.recipients = AsyncEmailsRecipientsResource(client)
        self.with_response = AsyncEmailsWithResponse(client)

    async def cancel(self, id: str, /, *, options: RequestOptions | None = None) -> Email:
        """Cancel a scheduled email."""
        return await self._call(OPERATIONS["emails.cancel"], (id,), None, options)

    async def get(self, id: str, /, *, options: RequestOptions | None = None) -> Email:
        """Retrieve an email."""
        return await self._call(OPERATIONS["emails.get"], (id,), None, options)

    def list(
        self, params: EmailsListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.AsyncPager[EmailSummary]:
        """List emails."""
        return self._page(OPERATIONS["emails.list"], (), params, options)

    def search(
        self, params: EmailsSearchParams, *, options: RequestOptions | None = None
    ) -> _pagination.AsyncPager[EmailSummary]:
        """Search emails by recipient."""
        return self._page(OPERATIONS["emails.search"], (), params, options)

    async def send(
        self, params: EmailsSendParams, *, options: RequestOptions | None = None
    ) -> EmailCreated:
        """Send an email."""
        return await self._call(OPERATIONS["emails.send"], (), params, options)

    async def update(
        self, id: str, /, params: EmailsUpdateParams, *, options: RequestOptions | None = None
    ) -> Email:
        """Reschedule an email."""
        return await self._call(OPERATIONS["emails.update"], (id,), params, options)
