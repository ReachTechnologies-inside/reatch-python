# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The Django email backend: one `emails.send` per message over `httpx.MockTransport`, nothing
dropped silently, errors raised or swallowed by `fail_silently`."""

# Django ships no type hints (and is not installed in the type-check job): strict checking of
# this file would only report its unknown types.
# pyright: basic
# Without Django (the checks job of CI) its imports cannot be resolved.
# pyright: reportMissingImports=false

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from collections.abc import Callable
from email.message import Message, MIMEPart
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from typing import Any

import httpx
import pytest
from django.core.mail import (
    EmailMessage,
    EmailMultiAlternatives,
    get_connection,
    send_mail,
)
from django.test import RequestFactory
from django.test.utils import override_settings
from django.utils.translation import gettext_lazy

import django
import reatch
from reatch.django import EmailBackend

KEY = "rch_test_00000000000000000001"
PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(32))


class Api:
    """A scripted API: records every request, answers with the queued responses (default 200)."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.responses: list[httpx.Response] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.responses:
            return self.responses.pop(0)
        return httpx.Response(200, json={"id": f"em_{len(self.requests)}"})

    def bodies(self) -> list[dict[str, Any]]:
        return [json.loads(request.content) for request in self.requests]

    @property
    def body(self) -> dict[str, Any]:
        assert len(self.requests) == 1
        return self.bodies()[0]


def refusal() -> httpx.Response:
    error = {"type": "invalid_request_error", "code": "validation_error", "message": "Bad."}
    return httpx.Response(422, json={"error": error})


@pytest.fixture
def api() -> Api:
    return Api()


@pytest.fixture
def client(api: Api) -> reatch.Client:
    http = httpx.Client(transport=httpx.MockTransport(api.handler))
    return reatch.Client(KEY, http_client=http)


@pytest.fixture
def backend(client: reatch.Client) -> Callable[..., EmailBackend]:
    def make(**kwargs: Any) -> EmailBackend:
        connection = get_connection("reatch.django.EmailBackend", client=client, **kwargs)
        assert isinstance(connection, EmailBackend)
        return connection

    return make


def make_part(kind: str, data: bytes, subtype: str, **headers: Any) -> Message:
    """An attachment part: `MIMEBase` family (Django 5.2, deprecated in 6.0) or `MIMEPart`."""
    if kind == "mimepart":
        # Without Django, `import django` resolves to this directory, which has no VERSION.
        if django.VERSION < (6, 0):  # pyright: ignore[reportAttributeAccessIssue]
            pytest.skip("MIMEPart attachments need Django 6.0")
        part = MIMEPart()
        part.set_content(data, maintype="image", subtype=subtype)
    else:
        part = MIMEImage(data, subtype)
    for name, value in headers.items():
        part.add_header(name.replace("_", "-"), *value[0], **value[1])
    return part


PARTS = pytest.mark.parametrize("kind", ["mimebase", "mimepart"])
LEGACY = pytest.mark.filterwarnings("ignore:MIMEBase attachments are deprecated")


def message(**kwargs: Any) -> EmailMessage:
    fields: dict[str, Any] = {
        "subject": "Hi",
        "body": "Hello",
        "from_email": "Acme <a@acme.eu>",
        "to": ["b@example.de"],
    }
    return EmailMessage(**{**fields, **kwargs})


def test_send_mail_text_only(api: Api, client: reatch.Client) -> None:
    connection = get_connection("reatch.django.EmailBackend", client=client)
    sent = send_mail("Hi", "Hello", "a@acme.eu", ["b@example.de"], connection=connection)
    assert sent == 1
    assert api.body == {
        "from": "a@acme.eu",
        "to": ["b@example.de"],
        "subject": "Hi",
        "text": "Hello",
    }
    assert api.requests[0].url.path == "/v1/emails"
    assert api.requests[0].headers["idempotency-key"]


def test_default_from_email(api: Api, backend: Callable[..., EmailBackend]) -> None:
    backend().send_messages([message(from_email=None)])
    assert api.body["from"] == "noreply@acme.eu"


def test_multi_alternatives(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = EmailMultiAlternatives("Hi", "plain", "a@acme.eu", ["b@example.de"])
    mail.attach_alternative("<p>rich</p>", "text/html")
    assert backend().send_messages([mail]) == 1
    assert api.body["text"] == "plain"
    assert api.body["html"] == "<p>rich</p>"


def test_html_content_subtype(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message(body="<p>Hi</p>")
    mail.content_subtype = "html"
    backend().send_messages([mail])
    assert api.body["html"] == "<p>Hi</p>"
    assert "text" not in api.body


def test_html_body_with_text_alternative_refused(
    api: Api, backend: Callable[..., EmailBackend]
) -> None:
    mail = EmailMultiAlternatives("Hi", "<p>Hi</p>", "a@acme.eu", ["b@example.de"])
    mail.content_subtype = "html"
    mail.attach_alternative("plain", "text/plain")
    with pytest.raises(ValueError, match=r"text/plain"):
        backend().send_messages([mail])
    assert api.requests == []


def test_body_subtype_other_than_plain_or_html_refused(
    api: Api, backend: Callable[..., EmailBackend]
) -> None:
    mail = message()
    mail.content_subtype = "calendar"
    with pytest.raises(ValueError, match=r"calendar"):
        backend().send_messages([mail])
    assert api.requests == []


def test_cc_bcc_reply_to(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message(
        to=["b@example.de", "c@example.de"],
        cc=["d@example.de"],
        bcc=["e@example.de"],
        reply_to=["r@acme.eu"],
    )
    backend().send_messages([mail])
    assert api.body["to"] == ["b@example.de", "c@example.de"]
    assert api.body["cc"] == ["d@example.de"]
    assert api.body["bcc"] == ["e@example.de"]
    assert api.body["reply_to"] == ["r@acme.eu"]


def test_empty_lists_omitted(api: Api, backend: Callable[..., EmailBackend]) -> None:
    backend().send_messages([message()])
    assert not {"cc", "bcc", "reply_to", "headers", "attachments", "tags"} & api.body.keys()


def test_bcc_only_message_refused(api: Api, backend: Callable[..., EmailBackend]) -> None:
    with pytest.raises(ValueError, match=r"to"):
        backend().send_messages([message(to=[], bcc=["e@example.de"])])
    assert api.requests == []


def test_extra_headers(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message(
        headers={"X-Campaign": "spring", "List-Unsubscribe": "<mailto:u@acme.eu>"},
    )
    backend().send_messages([mail])
    assert api.body["headers"] == {"X-Campaign": "spring", "List-Unsubscribe": "<mailto:u@acme.eu>"}


def test_reply_to_header_overrides(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message(reply_to=["old@acme.eu"], headers={"reply-to": "new@acme.eu", "X-A": "1"})
    backend().send_messages([mail])
    assert api.body["reply_to"] == "new@acme.eu"
    assert api.body["headers"] == {"X-A": "1"}


def test_from_header_overrides(api: Api, backend: Callable[..., EmailBackend]) -> None:
    backend().send_messages([message(headers={"FROM": "Other <o@acme.eu>"})])
    assert api.body["from"] == "Other <o@acme.eu>"
    assert "headers" not in api.body


@pytest.mark.parametrize("name", ["To", "cc", "CC", "to"])
def test_to_and_cc_headers_refused(
    api: Api, backend: Callable[..., EmailBackend], name: str
) -> None:
    with pytest.raises(ValueError, match=r"(?i)to|cc"):
        backend().send_messages([message(headers={name: "x@example.de"})])
    assert api.requests == []


def test_file_attachment_bytes_and_str(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message()
    mail.attach("report.pdf", b"%PDF-1.7 \xff", "application/pdf")
    mail.attach("notes.txt", "café", "text/plain")
    backend().send_messages([mail])
    pdf, notes = api.body["attachments"]
    assert pdf == {
        "filename": "report.pdf",
        "content": base64.b64encode(b"%PDF-1.7 \xff").decode(),
        "content_type": "application/pdf",
    }
    assert base64.b64decode(notes["content"]).decode() == "café"
    assert notes["content_type"] == "text/plain"


def test_attach_file(api: Api, backend: Callable[..., EmailBackend], tmp_path: Any) -> None:
    path = tmp_path / "data.csv"
    path.write_bytes(b"a,b\n1,2\n")
    mail = message()
    mail.attach_file(str(path))
    backend().send_messages([mail])
    (attachment,) = api.body["attachments"]
    assert attachment["filename"] == "data.csv"
    assert base64.b64decode(attachment["content"]) == b"a,b\n1,2\n"
    assert attachment["content_type"] == "text/csv"


@PARTS
@LEGACY
def test_inline_image_part(api: Api, backend: Callable[..., EmailBackend], kind: str) -> None:
    image = make_part(
        kind,
        PNG,
        "png",
        Content_ID=(("<logo@acme>",), {}),
        Content_Disposition=(("inline",), {"filename": "logo.png"}),
    )
    mail = message()
    mail.attach(image)
    backend().send_messages([mail])
    (attachment,) = api.body["attachments"]
    assert attachment == {
        "filename": "logo.png",
        "content": base64.b64encode(PNG).decode(),
        "content_type": "image/png",
        "content_id": "logo@acme",
        "disposition": "inline",
    }


@LEGACY
def test_attachment_part_disposition(api: Api, backend: Callable[..., EmailBackend]) -> None:
    part = MIMEApplication(b"zip-bytes", "zip")
    part.add_header("Content-Disposition", "attachment", filename="a.zip")
    mail = message()
    mail.attach(part)
    backend().send_messages([mail])
    (attachment,) = api.body["attachments"]
    assert attachment["disposition"] == "attachment"
    assert "content_id" not in attachment
    assert attachment["content_type"] == "application/zip"


@PARTS
@LEGACY
def test_part_without_filename_or_content_id_refused(
    api: Api, backend: Callable[..., EmailBackend], kind: str
) -> None:
    mail = message()
    mail.attach(make_part(kind, PNG, "png"))
    with pytest.raises(ValueError, match=r"filename"):
        backend().send_messages([mail])
    assert api.requests == []


def inline_image(kind: str, data: bytes, subtype: str, cid: str) -> Message:
    """An inline image with a Content-ID and no filename, as Django's documentation builds it."""
    if kind == "mimepart":
        if django.VERSION < (6, 0):  # pyright: ignore[reportAttributeAccessIssue]
            pytest.skip("MIMEPart attachments need Django 6.0")
        part = MIMEPart()
        part.set_content(data, maintype="image", subtype=subtype, disposition="inline", cid=cid)
        return part
    image = MIMEImage(data, subtype)
    image.add_header("Content-ID", cid)
    return image


@PARTS
@LEGACY
def test_inline_image_without_filename_named_after_content_id(
    api: Api, backend: Callable[..., EmailBackend], kind: str
) -> None:
    mail = EmailMultiAlternatives("Hi", "plain", "a@acme.eu", ["b@example.de"])
    mail.attach_alternative('<img src="cid:logo@acme.eu">', "text/html")
    mail.attach(inline_image(kind, PNG, "png", "<logo@acme.eu>"))
    assert backend().send_messages([mail]) == 1
    (attachment,) = api.body["attachments"]
    assert attachment == {
        "filename": "logo@acme.eu.png",
        "content": base64.b64encode(PNG).decode(),
        "content_type": "image/png",
        "content_id": "logo@acme.eu",
        "disposition": "inline",
    }


@PARTS
@LEGACY
def test_filename_from_content_id_follows_the_api_rules(
    api: Api, backend: Callable[..., EmailBackend], kind: str
) -> None:
    cid = "<a/b\\c:d\u202ee\u200bf\ufeffg" + "x" * 300 + ">"
    mail = message()
    mail.attach(inline_image(kind, PNG, "png", cid))
    mail.attach(inline_image(kind, b"raw", "x-unknown-kind", "<blob>"))
    backend().send_messages([mail])
    image, blob = api.body["attachments"]
    assert image["filename"].startswith("a_b_c_d_e_f_gxxx")
    assert image["filename"].endswith(".png")
    assert len(image["filename"]) == 255
    assert image["content_id"] == cid[1:-1]
    assert blob["filename"] == "blob.bin"


def test_tuple_without_filename_refused(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message()
    mail.attach(None, b"data", "application/octet-stream")
    with pytest.raises(ValueError, match=r"filename"):
        backend().send_messages([mail])
    assert api.requests == []


def test_second_non_html_alternative_refused(
    api: Api, backend: Callable[..., EmailBackend]
) -> None:
    mail = EmailMultiAlternatives("Hi", "plain", "a@acme.eu", ["b@example.de"])
    mail.attach_alternative("<p>x</p>", "text/html")
    mail.attach_alternative("BEGIN:VCALENDAR", "text/calendar")
    with pytest.raises(ValueError, match=r"text/calendar"):
        backend().send_messages([mail])
    assert api.requests == []


def test_two_html_alternatives_refused(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = EmailMultiAlternatives("Hi", "plain", "a@acme.eu", ["b@example.de"])
    mail.attach_alternative("<p>1</p>", "text/html")
    mail.attach_alternative("<p>2</p>", "text/html")
    with pytest.raises(ValueError, match=r"text/html"):
        backend().send_messages([mail])
    assert api.requests == []


def lazy(text: str) -> Any:
    """A lazy translation string, typed `Any`: Django annotates these parameters as `str`."""
    return gettext_lazy(text)


def test_lazy_strings(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = EmailMultiAlternatives(
        lazy("Hi"),
        lazy("Hello"),
        lazy("Acme <a@acme.eu>"),
        [lazy("b@example.de")],
        cc=[lazy("c@example.de")],
        reply_to=[lazy("r@acme.eu")],
        headers={"X-Campaign": lazy("spring")},
    )
    mail.attach_alternative(lazy("<p>Hello</p>"), "text/html")
    mail.attach(lazy("notes.txt"), b"n", "text/plain")
    assert backend().send_messages([mail]) == 1
    assert api.body == {
        "from": "Acme <a@acme.eu>",
        "to": ["b@example.de"],
        "cc": ["c@example.de"],
        "reply_to": ["r@acme.eu"],
        "subject": "Hi",
        "text": "Hello",
        "html": "<p>Hello</p>",
        "headers": {"X-Campaign": "spring"},
        "attachments": [{"filename": "notes.txt", "content": "bg==", "content_type": "text/plain"}],
    }


@pytest.mark.parametrize("fail_silently", [False, True])
def test_lazy_subject_and_body_in_a_batch(
    api: Api, backend: Callable[..., EmailBackend], fail_silently: bool
) -> None:
    translated = message(subject=lazy("Hi"), body=lazy("Hello"))
    other = message(subject="Other")
    sent = backend(fail_silently=fail_silently).send_messages([translated, other])
    assert sent == 2
    first, second = api.bodies()
    assert (first["subject"], first["text"]) == ("Hi", "Hello")
    assert second["subject"] == "Other"


def test_tags_and_idempotency_key(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message()
    mail.tags = {"campaign": "spring"}  # type: ignore[attr-defined]
    mail.idempotency_key = "order-42"  # type: ignore[attr-defined]
    backend().send_messages([mail])
    assert api.body["tags"] == {"campaign": "spring"}
    assert api.requests[0].headers["idempotency-key"] == "order-42"


def test_bad_tags_refused(api: Api, backend: Callable[..., EmailBackend]) -> None:
    mail = message()
    mail.tags = ["a"]  # type: ignore[attr-defined]
    with pytest.raises(ValueError, match=r"tags"):
        backend().send_messages([mail])
    assert api.requests == []


def test_error_raised(api: Api, backend: Callable[..., EmailBackend]) -> None:
    api.responses = [refusal()]
    with pytest.raises(reatch.InvalidRequestError):
        backend().send_messages([message(), message()])
    assert len(api.requests) == 1


def test_fail_silently(api: Api, backend: Callable[..., EmailBackend]) -> None:
    api.responses = [refusal()]
    bad = message(to=[], bcc=["e@example.de"])
    sent = backend(fail_silently=True).send_messages([message(), bad, message()])
    assert sent == 1
    assert len(api.requests) == 2


def test_count_of_accepted(api: Api, backend: Callable[..., EmailBackend]) -> None:
    assert backend().send_messages([message(), message(), message()]) == 3
    assert len(api.requests) == 3


def test_no_recipient_message_skipped(api: Api, backend: Callable[..., EmailBackend]) -> None:
    assert backend().send_messages([message(to=[]), message()]) == 1
    assert len(api.requests) == 1


def test_empty_list(backend: Callable[..., EmailBackend]) -> None:
    assert backend().send_messages([]) == 0


def test_given_client_never_closed(
    client: reatch.Client, backend: Callable[..., EmailBackend]
) -> None:
    connection = backend()
    with connection:
        connection.send_messages([message()])
    assert not client._http.is_closed  # pyright: ignore[reportPrivateUsage]


def test_own_client_opened_and_closed(monkeypatch: pytest.MonkeyPatch, api: Api) -> None:
    made: list[reatch.Client] = []
    real = reatch.Client

    def factory(*args: Any, **kwargs: Any) -> reatch.Client:
        http = httpx.Client(transport=httpx.MockTransport(api.handler))
        made.append(real(*args, http_client=http, **kwargs))
        return made[-1]

    monkeypatch.setattr("reatch.django.Client", factory)
    with override_settings(REATCH_API_KEY=KEY):
        connection = get_connection("reatch.django.EmailBackend")
        assert connection.send_messages([message()]) == 1
    assert len(made) == 1
    assert api.requests[0].headers["authorization"] == f"Bearer {KEY}"
    # opened for the call, closed again after it
    assert connection._client is None  # type: ignore[attr-defined]  # pyright: ignore


def test_settings_key_used(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REATCH_API_KEY", "rch_test_from_env")
    real = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(api.handler))
    )
    with override_settings(REATCH_API_KEY=KEY, REATCH_BASE_URL="https://api.example.test/"):
        get_connection("reatch.django.EmailBackend").send_messages([message()])
    assert api.requests[0].headers["authorization"] == f"Bearer {KEY}"
    assert str(api.requests[0].url) == "https://api.example.test/v1/emails"


def test_argument_key_beats_settings(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    real = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(api.handler))
    )
    other = "rch_test_00000000000000000002"
    with override_settings(REATCH_API_KEY=KEY):
        get_connection("reatch.django.EmailBackend", api_key=other).send_messages([message()])
    assert api.requests[0].headers["authorization"] == f"Bearer {other}"


def test_environment_key_used(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REATCH_API_KEY", KEY)
    real = httpx.Client
    monkeypatch.setattr(
        httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(api.handler))
    )
    get_connection("reatch.django.EmailBackend").send_messages([message()])
    assert api.requests[0].headers["authorization"] == f"Bearer {KEY}"


def test_missing_key_raises_configuration_error(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(reatch.ConfigurationError, match="REATCH_API_KEY"):
        get_connection("reatch.django.EmailBackend").send_messages([message()])


def test_verify_with_django_request() -> None:
    secret = "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw"
    payload = json.dumps({"type": "email.delivered", "data": {"email_id": "em_1"}})
    stamp = int(time.time())
    digest = hmac.new(
        base64.b64decode(secret.removeprefix("whsec_")),
        f"msg_1.{stamp}.{payload}".encode(),
        hashlib.sha256,
    ).digest()
    request = RequestFactory().post(
        "/hooks/reatch",
        data=payload,
        content_type="application/json",
        headers={
            "Webhook-Id": "msg_1",
            "Webhook-Timestamp": str(stamp),
            "Webhook-Signature": "v1," + base64.b64encode(digest).decode(),
        },
    )
    # Django's `cached_property` is untyped to pyright; at runtime these are bytes and HttpHeaders.
    body: bytes = request.body
    headers: Any = request.headers
    event = reatch.Webhooks.verify(payload=body, headers=headers, secret=secret)
    assert event["type"] == "email.delivered"


def test_rfc822_attachment_from_django_message(
    api: Api, backend: Callable[..., EmailBackend]
) -> None:
    inner = message(subject="Inner", body="inner body")
    mail = message()
    mail.attach("forward.eml", inner, "message/rfc822")
    assert backend().send_messages([mail]) == 1
    (attachment,) = api.body["attachments"]
    assert attachment["content_type"] == "message/rfc822"
    assert b"Subject: Inner" in base64.b64decode(attachment["content"])


def test_rfc822_attachment_from_message(api: Api, backend: Callable[..., EmailBackend]) -> None:
    inner = message(subject="Inner", body="inner body").message()
    mail = message()
    mail.attach("forward.eml", inner, "message/rfc822")
    assert backend().send_messages([mail]) == 1
    (attachment,) = api.body["attachments"]
    assert b"Subject: Inner" in base64.b64decode(attachment["content"])


def test_unsupported_content_type_refused(api: Api, backend: Callable[..., EmailBackend]) -> None:
    bad = message()
    bad.attachments.append(("a.bin", 42, "application/octet-stream"))
    with pytest.raises(ValueError, match=r"int"):
        backend().send_messages([bad])
    assert backend(fail_silently=True).send_messages([bad, message()]) == 1
    assert len(api.requests) == 1


@LEGACY
def test_unsupported_disposition_refused(api: Api, backend: Callable[..., EmailBackend]) -> None:
    part = MIMEApplication(b"x", "zip")
    part.add_header("Content-Disposition", "form-data", filename="a.zip")
    mail = message()
    mail.attach(part)
    with pytest.raises(ValueError, match=r"form-data"):
        backend().send_messages([mail])
    assert api.requests == []
