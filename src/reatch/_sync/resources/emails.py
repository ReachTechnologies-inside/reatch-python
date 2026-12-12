# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""`client.emails`: emails operations."""

from __future__ import annotations

from typing import TYPE_CHECKING

from reatch._sync import _pagination
from reatch._sync.resources._base import Resource, ResourceWithResponse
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
    from reatch._sync._client import Client


class EmailsAttachmentsWithResponse(ResourceWithResponse):
    """`client.emails.attachments` with the response metadata."""

    def get(
        self, email_id: str, attachment_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Attachment, ResponseMeta]:
        """Retrieve an attachment."""
        return self._call(
            OPERATIONS["emails.attachments.get"],
            (
                email_id,
                attachment_id,
            ),
            None,
            options,
        )

    def list(
        self, email_id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[AttachmentList, ResponseMeta]:
        """List the attachments of an email."""
        return self._call(OPERATIONS["emails.attachments.list"], (email_id,), None, options)


class EmailsAttachmentsResource(Resource):
    """`client.emails.attachments`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = EmailsAttachmentsWithResponse(client)

    def get(
        self, email_id: str, attachment_id: str, /, *, options: RequestOptions | None = None
    ) -> Attachment:
        """Retrieve an attachment."""
        return self._call(
            OPERATIONS["emails.attachments.get"],
            (
                email_id,
                attachment_id,
            ),
            None,
            options,
        )

    def list(
        self, email_id: str, /, *, options: RequestOptions | None = None
    ) -> AttachmentList:
        """List the attachments of an email."""
        return self._call(OPERATIONS["emails.attachments.list"], (email_id,), None, options)


class EmailsEventsWithResponse(ResourceWithResponse):
    """`client.emails.events` with the response metadata."""

    def list(
        self,
        email_id: str,
        /,
        params: EmailsEventsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.Page[EmailEvent], ResponseMeta]:
        """List the events of an email."""
        return self._page(OPERATIONS["emails.events.list"], (email_id,), params, options)


class EmailsEventsResource(Resource):
    """`client.emails.events`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = EmailsEventsWithResponse(client)

    def list(
        self,
        email_id: str,
        /,
        params: EmailsEventsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.Page[EmailEvent]:
        """List the events of an email."""
        return self._page(OPERATIONS["emails.events.list"], (email_id,), params, options)


class EmailsRecipientsWithResponse(ResourceWithResponse):
    """`client.emails.recipients` with the response metadata."""

    def list(
        self,
        email_id: str,
        /,
        params: EmailsRecipientsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> tuple[_pagination.Page[EmailRecipient], ResponseMeta]:
        """List the recipients of an email."""
        return self._page(OPERATIONS["emails.recipients.list"], (email_id,), params, options)


class EmailsRecipientsResource(Resource):
    """`client.emails.recipients`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.with_response = EmailsRecipientsWithResponse(client)

    def list(
        self,
        email_id: str,
        /,
        params: EmailsRecipientsListParams | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> _pagination.Page[EmailRecipient]:
        """List the recipients of an email."""
        return self._page(OPERATIONS["emails.recipients.list"], (email_id,), params, options)


class EmailsWithResponse(ResourceWithResponse):
    """`client.emails` with the response metadata."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.attachments = EmailsAttachmentsWithResponse(client)
        self.events = EmailsEventsWithResponse(client)
        self.recipients = EmailsRecipientsWithResponse(client)

    def cancel(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Email, ResponseMeta]:
        """Cancel a scheduled email."""
        return self._call(OPERATIONS["emails.cancel"], (id,), None, options)

    def get(
        self, id: str, /, *, options: RequestOptions | None = None
    ) -> tuple[Email, ResponseMeta]:
        """Retrieve an email."""
        return self._call(OPERATIONS["emails.get"], (id,), None, options)

    def list(
        self, params: EmailsListParams | None = None, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.Page[EmailSummary], ResponseMeta]:
        """List emails."""
        return self._page(OPERATIONS["emails.list"], (), params, options)

    def search(
        self, params: EmailsSearchParams, *, options: RequestOptions | None = None
    ) -> tuple[_pagination.Page[EmailSummary], ResponseMeta]:
        """Search emails by recipient."""
        return self._page(OPERATIONS["emails.search"], (), params, options)

    def send(
        self, params: EmailsSendParams, *, options: RequestOptions | None = None
    ) -> tuple[EmailCreated, ResponseMeta]:
        """Send an email."""
        return self._call(OPERATIONS["emails.send"], (), params, options)

    def update(
        self, id: str, /, params: EmailsUpdateParams, *, options: RequestOptions | None = None
    ) -> tuple[Email, ResponseMeta]:
        """Reschedule an email."""
        return self._call(OPERATIONS["emails.update"], (id,), params, options)


class EmailsResource(Resource):
    """`client.emails`."""

    def __init__(self, client: Client) -> None:
        super().__init__(client)
        self.attachments = EmailsAttachmentsResource(client)
        self.events = EmailsEventsResource(client)
        self.recipients = EmailsRecipientsResource(client)
        self.with_response = EmailsWithResponse(client)

    def cancel(self, id: str, /, *, options: RequestOptions | None = None) -> Email:
        """Cancel a scheduled email."""
        return self._call(OPERATIONS["emails.cancel"], (id,), None, options)

    def get(self, id: str, /, *, options: RequestOptions | None = None) -> Email:
        """Retrieve an email."""
        return self._call(OPERATIONS["emails.get"], (id,), None, options)

    def list(
        self, params: EmailsListParams | None = None, *, options: RequestOptions | None = None
    ) -> _pagination.Page[EmailSummary]:
        """List emails."""
        return self._page(OPERATIONS["emails.list"], (), params, options)

    def search(
        self, params: EmailsSearchParams, *, options: RequestOptions | None = None
    ) -> _pagination.Page[EmailSummary]:
        """Search emails by recipient."""
        return self._page(OPERATIONS["emails.search"], (), params, options)

    def send(
        self, params: EmailsSendParams, *, options: RequestOptions | None = None
    ) -> EmailCreated:
        """Send an email."""
        return self._call(OPERATIONS["emails.send"], (), params, options)

    def update(
        self, id: str, /, params: EmailsUpdateParams, *, options: RequestOptions | None = None
    ) -> Email:
        """Reschedule an email."""
        return self._call(OPERATIONS["emails.update"], (id,), params, options)
