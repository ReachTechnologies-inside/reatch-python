# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Django email backend: `EMAIL_BACKEND = "reatch.django.EmailBackend"` (extra `reatch[django]`).

The key is read from `settings.REATCH_API_KEY`, else the `REATCH_API_KEY` variable; the base URL
from `settings.REATCH_BASE_URL`, else `REATCH_BASE_URL`. Each message becomes one `emails.send`.
Nothing is dropped silently: a feature the API cannot carry raises a `ValueError`. Lazy
translation strings are accepted wherever Django accepts them (subject, body, addresses, headers).
An inline MIME part with a Content-ID but no filename is named after its Content-ID.

Optional attributes of a message: `tags` (a dict of strings) and `idempotency_key` (a string).
"""

# Django ships no type hints and the type-check job does not install it, so its names are unknown
# to pyright. Each relaxation below is limited to this file.
# Django is not installed in the type-check job.
# pyright: reportMissingImports=false
# Django has no stubs when it is installed.
# pyright: reportMissingTypeStubs=false
# Same reason: the import resolves to untyped source, or to nothing.
# pyright: reportMissingModuleSource=false
# Everything that comes from Django is of unknown type (variables, members, arguments, params).
# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
# pyright: reportUnknownArgumentType=false, reportUnknownParameterType=false
# pyright: reportMissingParameterType=false
# BaseEmailBackend is unknown, so it is an untyped base class.
# pyright: reportUntypedBaseClass=false
# Django's own SMTP backend also returns bool from open(); the base class says None.
# pyright: reportIncompatibleMethodOverride=false

from __future__ import annotations

import base64
import mimetypes
import re
from collections.abc import Iterable
from email.message import Message
from types import TracebackType
from typing import Any, Self

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.mail.backends.base import BaseEmailBackend

from reatch import Client, ReatchError, RequestOptions
from reatch.types import AttachmentInput, EmailsSendParams

__all__ = ["EmailBackend"]

_OCTET_STREAM = "application/octet-stream"
# What the API refuses in a filename: slashes, colons, C0/C1 controls, bidirectional controls and
# zero-width or invisible characters. It also allows at most 255 UTF-16 code units.
_BAD_FILENAME_CHAR = re.compile(
    r"[/\\:\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]"
)
_MAX_FILENAME = 255


def _addresses(name: str, value: Iterable[str]) -> dict[str, list[str]]:
    addresses = [str(address) for address in value]
    return {name: addresses} if addresses else {}


def _split_headers(message: Any) -> tuple[dict[str, str], dict[str, str]]:
    """Return (the headers to pass on, the `From` / `Reply-To` overrides by lower-case name)."""
    headers: dict[str, str] = {}
    overrides: dict[str, str] = {}
    for name, value in (message.extra_headers or {}).items():
        lowered = str(name).lower()
        if lowered in ("to", "cc"):
            raise ValueError(
                f"The {name} header cannot be set in extra_headers: use the to and cc "
                "attributes of the message."
            )
        if lowered in ("from", "reply-to"):
            overrides[lowered] = str(value)
        else:
            headers[str(name)] = str(value)
    return headers, overrides


def _bodies(message: Any) -> dict[str, str]:
    subtype = message.content_subtype
    if subtype not in ("plain", "html"):
        raise ValueError(f"A body of content subtype {subtype!r} cannot be sent.")
    fields: dict[str, str] = {}
    if message.body:
        fields["html" if subtype == "html" else "text"] = str(message.body)
    for content, mimetype in getattr(message, "alternatives", None) or []:
        kind = str(mimetype).split(";")[0].strip().lower()
        if kind != "text/html":
            raise ValueError(f"The alternative of type {kind} cannot be sent: only text/html.")
        if "html" in fields:
            raise ValueError("The message has more than one text/html body or alternative.")
        fields["html"] = content.decode() if isinstance(content, bytes) else str(content)
    return fields


def _encode(content: bytes, filename: str, content_type: str) -> AttachmentInput:
    return {
        "filename": filename,
        "content": base64.b64encode(content).decode("ascii"),
        "content_type": content_type,
    }


def _part_content(part: Message) -> bytes:
    payload = part.get_payload(decode=True)
    if isinstance(payload, bytes):
        return payload
    inner = part.get_payload()
    if part.get_content_maintype() == "message" and isinstance(inner, list) and len(inner) == 1:
        nested = inner[0]
        if isinstance(nested, Message):
            return nested.as_bytes()
    raise ValueError(
        f"The attachment of type {part.get_content_type()} cannot be sent: it has no content."
    )


def _content_bytes(content: Any, filename: str) -> bytes:
    if isinstance(content, str):
        return content.encode()
    if isinstance(content, bytes | bytearray | memoryview):
        return bytes(content)
    if isinstance(content, EmailMessage):  # a message/rfc822 attachment
        return bytes(content.message().as_bytes())
    if isinstance(content, Message):
        return content.as_bytes()
    raise ValueError(
        f"The attachment {filename!r} has content of type {type(content).__name__}, "
        "which cannot be sent."
    )


def _filename_from_content_id(content_id: str, content_type: str) -> str:
    """A filename the API accepts for an inline part that has none: its Content-ID, the characters
    the API refuses replaced by `_`, plus the extension of its content type."""
    extension = mimetypes.guess_extension(content_type) or ".bin"
    stem = _BAD_FILENAME_CHAR.sub("_", content_id)
    room = _MAX_FILENAME - len(extension)
    while len(stem.encode("utf-16-le")) // 2 > room:
        stem = stem[:-1]
    return stem + extension


def _attachment(item: Any) -> AttachmentInput:
    if isinstance(item, Message):  # MIMEBase (Django 5.2), MIMEPart (Django 6.0)
        content_id = str(item.get("Content-ID", "")).strip().removeprefix("<").removesuffix(">")
        content_type = item.get_content_type()
        filename = item.get_filename() or (
            _filename_from_content_id(content_id, content_type) if content_id else None
        )
        if not filename:
            raise ValueError(
                "A MIME attachment needs a filename (Content-Disposition) or a Content-ID."
            )
        attachment = _encode(_part_content(item), filename, content_type)
        disposition = item.get_content_disposition() or ("inline" if content_id else None)
        if content_id:
            attachment["content_id"] = content_id
        if disposition == "inline":
            attachment["disposition"] = "inline"
        elif disposition == "attachment":
            attachment["disposition"] = "attachment"
        elif disposition is not None:
            raise ValueError(
                f"The attachment {filename!r} has the unsupported disposition {disposition!r}."
            )
        return attachment
    name, content, mimetype = item  # a (filename, content, mimetype) tuple or EmailAttachment
    if not name:
        raise ValueError("An attachment needs a filename.")
    filename = str(name)
    data = _content_bytes(content, filename)
    guessed = mimetype or mimetypes.guess_type(filename)[0] or _OCTET_STREAM
    return _encode(data, filename, str(guessed))


def _build(message: Any) -> tuple[EmailsSendParams, RequestOptions | None]:
    """The `emails.send` call for one message; `ValueError` when it cannot be represented."""
    headers, overrides = _split_headers(message)
    if not message.to:
        raise ValueError("The message has no to recipient: the API needs at least one.")
    params: dict[str, Any] = {
        "from": overrides.get("from", str(message.from_email)),
        "to": [str(address) for address in message.to],
        "subject": str(message.subject),
        **_addresses("cc", message.cc),
        **_addresses("bcc", message.bcc),
        **_bodies(message),
    }
    if "reply-to" in overrides:
        params["reply_to"] = overrides["reply-to"]
    else:
        params.update(_addresses("reply_to", message.reply_to))
    if headers:
        params["headers"] = headers
    if message.attachments:
        params["attachments"] = [_attachment(item) for item in message.attachments]
    tags = getattr(message, "tags", None)
    if tags is not None:
        if not isinstance(tags, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in tags.items()
        ):
            raise ValueError("The tags attribute of a message must be a dict of strings.")
        params["tags"] = dict(tags)
    options: RequestOptions | None = None
    key = getattr(message, "idempotency_key", None)
    if key is not None:
        if not isinstance(key, str) or not key:
            raise ValueError("The idempotency_key attribute of a message must be a string.")
        options = {"idempotency_key": key}
    return params, options  # type: ignore[return-value]


class EmailBackend(BaseEmailBackend):  # type: ignore[misc]  # Django ships no type hints
    """Sends Django messages through the re@ch API, one `emails.send` per message.

    `api_key` beats `settings.REATCH_API_KEY`, which beats the environment. `client` is a
    ready `reatch.Client` (tests, custom transports): it is used as is and never closed.
    """

    def __init__(
        self,
        fail_silently: bool = False,
        *,
        api_key: str | None = None,
        client: Client | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(fail_silently=fail_silently, **kwargs)
        self._api_key = api_key
        self._client = client
        self._owns_client = False

    def open(self) -> bool:
        """Build the own client; `False` when there already is one (or one was given)."""
        if self._client is not None:
            return False
        self._client = Client(
            self._api_key or getattr(settings, "REATCH_API_KEY", None) or None,
            base_url=getattr(settings, "REATCH_BASE_URL", None) or None,
        )
        self._owns_client = True
        return True

    def close(self) -> None:
        """Close the own client; a client given at construction stays open."""
        if self._owns_client and self._client is not None:
            self._client.close()
            self._client = None
            self._owns_client = False

    def __enter__(self) -> Self:
        self.open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def send_messages(self, email_messages: Iterable[Any]) -> int:
        """Send each message; return how many the API accepted."""
        opened = self.open()
        sent = 0
        try:
            client = self._client
            assert client is not None
            for message in email_messages:
                if not message.recipients():
                    continue  # as Django's own backends: nothing to send to
                try:
                    params, options = _build(message)
                    client.emails.send(params, options=options)
                except (ReatchError, ValueError):
                    if not self.fail_silently:
                        raise
                else:
                    sent += 1
        finally:
            if opened:
                self.close()
        return sent
