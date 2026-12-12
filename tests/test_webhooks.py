# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Webhook verification: Standard Webhooks signatures, rotation, tolerance, payload and header
forms, event conversion; the shared vectors of reatch-sdk-conformance when the checkout has them."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import typing
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

import reatch.types
from reatch import _webhooks
from reatch._async._client import AsyncClient
from reatch._errors import WebhookVerificationError
from reatch._generated.types import UnknownWebhookEvent
from reatch._sync._client import Client
from reatch._webhooks import verify

SECRET = "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw"
MESSAGE_ID = "msg_p5jXN8AQM9LWM0D4loKWxJek"
TIMESTAMP = 1614265330
PAYLOAD = '{"test": 2432232314}'
KNOWN = "v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE="


def sign(
    payload: str | bytes,
    secret: str = SECRET,
    *,
    message_id: str = MESSAGE_ID,
    timestamp: int = TIMESTAMP,
) -> str:
    key = base64.b64decode(secret.removeprefix("whsec_"))
    body = payload.encode() if isinstance(payload, str) else payload
    digest = hmac.new(key, f"{message_id}.{timestamp}.".encode() + body, hashlib.sha256).digest()
    return "v1," + base64.b64encode(digest).decode()


def headers_for(signature: str = KNOWN, *, timestamp: int = TIMESTAMP) -> dict[str, str]:
    return {
        "webhook-id": MESSAGE_ID,
        "webhook-timestamp": str(timestamp),
        "webhook-signature": signature,
    }


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_webhooks, "_now", lambda: float(TIMESTAMP))


def check(
    signature: str = KNOWN, payload: str | bytes | bytearray | memoryview = PAYLOAD, **kwargs: Any
) -> Any:
    return verify(payload=payload, headers=headers_for(signature), secret=SECRET, **kwargs)


def test_known_answer_vector_is_signed_as_documented() -> None:
    assert sign(PAYLOAD) == KNOWN


def test_valid() -> None:
    assert check() == {"test": 2432232314}


def test_rotation_second_signature_matches() -> None:
    assert check(f"v1,AAAA {KNOWN}") == {"test": 2432232314}
    assert check(f"{KNOWN} v1,AAAA") == {"test": 2432232314}


@pytest.mark.parametrize("offset", [301, -301])
def test_timestamp_beyond_tolerance_refused(offset: int) -> None:
    signature = sign(PAYLOAD, timestamp=TIMESTAMP + offset)
    with pytest.raises(WebhookVerificationError, match="300 seconds"):
        verify(
            payload=PAYLOAD,
            headers=headers_for(signature, timestamp=TIMESTAMP + offset),
            secret=SECRET,
        )


def test_timestamp_at_the_tolerance_accepted() -> None:
    for offset in (300, -300):
        signature = sign(PAYLOAD, timestamp=TIMESTAMP + offset)
        headers = headers_for(signature, timestamp=TIMESTAMP + offset)
        assert verify(payload=PAYLOAD, headers=headers, secret=SECRET)


def test_custom_tolerance() -> None:
    signature = sign(PAYLOAD, timestamp=TIMESTAMP - 10)
    headers = headers_for(signature, timestamp=TIMESTAMP - 10)
    assert verify(payload=PAYLOAD, headers=headers, secret=SECRET, tolerance_seconds=10)
    with pytest.raises(WebhookVerificationError):
        verify(payload=PAYLOAD, headers=headers, secret=SECRET, tolerance_seconds=9)


def test_time_is_read_through_the_module_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_webhooks, "_now", lambda: float(TIMESTAMP + 1000))
    with pytest.raises(WebhookVerificationError):
        check()


def test_default_clock_is_wall_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.undo()
    assert abs(_webhooks._now() - datetime.now(UTC).timestamp()) < 5  # pyright: ignore[reportPrivateUsage]


def test_tampered_body_refused() -> None:
    with pytest.raises(WebhookVerificationError, match="No webhook-signature matches"):
        check(payload='{"test": 2432232315}')


def test_wrong_secret_refused() -> None:
    other = "whsec_" + base64.b64encode(b"another secret key").decode()
    with pytest.raises(WebhookVerificationError, match="No webhook-signature matches"):
        verify(payload=PAYLOAD, headers=headers_for(), secret=other)


def test_trailing_data_refused() -> None:
    with pytest.raises(WebhookVerificationError):
        check(KNOWN + ",extra")


def test_joined_header_lines() -> None:
    assert check(f"v1,AAAA, {KNOWN}") == {"test": 2432232314}
    assert check(f"v2,BBBB, {KNOWN}, v1,CCCC") == {"test": 2432232314}


def test_other_version_refused() -> None:
    with pytest.raises(WebhookVerificationError):
        check("v2," + KNOWN.removeprefix("v1,"))


@pytest.mark.parametrize("name", ["webhook-id", "webhook-timestamp", "webhook-signature"])
def test_missing_header(name: str) -> None:
    headers = headers_for()
    del headers[name]
    with pytest.raises(WebhookVerificationError, match=name):
        verify(payload=PAYLOAD, headers=headers, secret=SECRET)


@pytest.mark.parametrize("value", ["12.5", "9" * 5000, str(2**53), "9" * 17])
def test_timestamp_not_a_number(value: str) -> None:
    headers = headers_for()
    headers["webhook-timestamp"] = value
    with pytest.raises(WebhookVerificationError, match="not a Unix time"):
        verify(payload=PAYLOAD, headers=headers, secret=SECRET)


PAYLOAD_FORMS: list[Callable[[str], str | bytes | bytearray | memoryview]] = [
    lambda text: text,
    lambda text: text.encode(),
    lambda text: bytearray(text.encode()),
    lambda text: memoryview(text.encode()),
    lambda text: memoryview(bytearray(text.encode())),
]


@pytest.mark.parametrize(
    "form",
    PAYLOAD_FORMS,
    ids=["str", "bytes", "bytearray", "memoryview", "memoryview-of-bytearray"],
)
def test_verify_payload_forms(form: Callable[[str], str | bytes | bytearray | memoryview]) -> None:
    assert check(payload=form(PAYLOAD)) == {"test": 2432232314}


def test_payload_of_another_type_is_a_type_error() -> None:
    with pytest.raises(TypeError, match="payload must be the raw body"):
        check(payload={"test": 2432232314})  # type: ignore[arg-type]


@pytest.mark.parametrize("secret", [None, 42, b"whsec_abcd"])
def test_secret_of_another_type_is_a_type_error(secret: Any) -> None:
    with pytest.raises(TypeError, match="secret must be the endpoint signing secret"):
        verify(payload=PAYLOAD, headers=headers_for(), secret=secret)


@pytest.mark.parametrize("secret", ["whsec_", "whsec_abc", "whsec_ab!d", "whsec_ab=d"])
def test_secret_not_base64_is_a_type_error(secret: str) -> None:
    with pytest.raises(TypeError, match="not a valid signing secret"):
        verify(payload=PAYLOAD, headers=headers_for(), secret=secret)


def test_secret_without_prefix_accepted() -> None:
    assert verify(payload=PAYLOAD, headers=headers_for(), secret=SECRET.removeprefix("whsec_"))


@pytest.mark.parametrize("tolerance", [-1, float("inf"), float("nan"), True])
def test_bad_tolerance_is_a_type_error(tolerance: Any) -> None:
    with pytest.raises(TypeError, match="tolerance_seconds"):
        check(tolerance_seconds=tolerance)


def test_headers_of_another_type_is_a_type_error() -> None:
    with pytest.raises(TypeError, match="headers must be"):
        verify(payload=PAYLOAD, headers=None, secret=SECRET)  # type: ignore[arg-type]


class CaseInsensitiveGet:
    """What a framework gives: only a case-insensitive `get`."""

    def __init__(self, values: Mapping[str, str]) -> None:
        self._values = {key.lower(): value for key, value in values.items()}

    def get(self, key: str, default: None = None) -> str | None:
        return self._values.get(key.lower(), default)


def test_verify_header_objects() -> None:
    plain = headers_for()
    mixed = {
        "Webhook-Id": MESSAGE_ID,
        "WEBHOOK-TIMESTAMP": str(TIMESTAMP),
        "Webhook-Signature": KNOWN,
    }
    lists = {
        "webhook-id": [MESSAGE_ID],
        "webhook-timestamp": [str(TIMESTAMP)],
        "webhook-signature": ["v1,AAAA", KNOWN],
    }
    for headers in (
        plain,
        mixed,
        lists,
        httpx.Headers(plain),
        httpx.Headers(mixed),
        CaseInsensitiveGet(mixed),
    ):
        assert verify(payload=PAYLOAD, headers=headers, secret=SECRET) == {"test": 2432232314}  # type: ignore[arg-type]


def test_repeated_header_lines_of_httpx_headers() -> None:
    headers = httpx.Headers(
        [
            ("webhook-id", MESSAGE_ID),
            ("webhook-timestamp", str(TIMESTAMP)),
            ("webhook-signature", "v1,AAAA"),
            ("webhook-signature", KNOWN),
        ]
    )
    assert verify(payload=PAYLOAD, headers=headers, secret=SECRET)


def event_payload(event_type: str = "email.delivered", **extra: Any) -> str:
    event = {
        "id": "evt_1",
        "object": "event",
        "type": event_type,
        "api_version": "v1",
        "livemode": False,
        "created_at": "2026-12-09T09:59:58.412Z",
        "data": {
            "email_id": "e1",
            "occurred_at": "2026-12-09T09:59:57.903Z",
            "tags": {"createdAt": "2026-01-01T00:00:00Z", "userId": "42"},
            **extra,
        },
    }
    return json.dumps(event)


def verify_event(payload: str) -> Any:
    headers = headers_for(sign(payload))
    return verify(payload=payload, headers=headers, secret=SECRET)


def test_dates_parsed_and_maps_untouched() -> None:
    event = verify_event(event_payload())

    assert event["created_at"] == datetime(2026, 12, 9, 9, 59, 58, 412000, tzinfo=UTC)
    assert event["data"]["occurred_at"] == datetime(2026, 12, 9, 9, 59, 57, 903000, tzinfo=UTC)
    assert event["data"]["tags"] == {"createdAt": "2026-01-01T00:00:00Z", "userId": "42"}
    assert event["type"] == "email.delivered"


def test_unknown_type_returned_without_conversion() -> None:
    payload = event_payload("future.thing", extra_field=[1, 2])

    event = verify_event(payload)

    assert event["type"] == "future.thing"
    assert event["data"]["extra_field"] == [1, 2]
    assert event["data"]["tags"] == {"createdAt": "2026-01-01T00:00:00Z", "userId": "42"}


def test_known_type_is_a_typed_event_and_unknown_is_an_unknown_event() -> None:
    known = verify_event(event_payload("email.delivered"))
    unknown = verify_event(event_payload("future.thing", extra_field=[1, 2]))

    assert known["type"] == "email.delivered"
    assert known["data"]["email_id"] == "e1"
    assert set(unknown) >= set(UnknownWebhookEvent.__required_keys__)
    assert unknown["id"] == "evt_1"
    assert unknown["type"] == "future.thing"
    assert unknown["created_at"] == datetime(2026, 12, 9, 9, 59, 58, 412000, tzinfo=UTC)
    assert isinstance(unknown["data"], dict)
    assert unknown["data"]["extra_field"] == [1, 2]


def test_unknown_type_with_a_bad_signature_still_raises() -> None:
    payload = event_payload("future.thing")
    headers = headers_for(sign(payload, secret="whsec_" + "A" * 32))

    with pytest.raises(WebhookVerificationError, match="signature"):
        verify(payload=payload, headers=headers, secret=SECRET)


def test_verify_return_type_names_unknown_event() -> None:
    returns = typing.get_type_hints(verify)["return"]

    assert UnknownWebhookEvent in typing.get_args(returns)
    assert "UnknownWebhookEvent" in reatch.types.__all__


@pytest.mark.parametrize("payload", ["not json", "[1, 2]", '"text"'])
def test_signed_payload_must_be_a_json_object(payload: str) -> None:
    with pytest.raises(WebhookVerificationError):
        verify_event(payload)


def test_signed_payload_must_be_utf8() -> None:
    raw = b'{"a": "\xff"}'
    with pytest.raises(WebhookVerificationError, match="UTF-8"):
        verify(payload=raw, headers=headers_for(sign(raw)), secret=SECRET)


def test_exposed_on_both_clients() -> None:
    client = Client("rch_test_0123456789abcdef")
    aclient = AsyncClient("rch_test_0123456789abcdef")
    for namespace in (client.webhooks, aclient.webhooks):
        assert namespace.verify(payload=PAYLOAD, headers=headers_for(), secret=SECRET) == {
            "test": 2432232314
        }


VECTORS = (
    Path(__file__).resolve().parents[2]
    / "reatch-sdk-conformance"
    / "vectors"
    / "standard-webhooks.json"
)


@pytest.mark.skipif(not VECTORS.is_file(), reason="reatch-sdk-conformance is not checked out")
def test_conformance_vectors(monkeypatch: pytest.MonkeyPatch) -> None:
    vectors = json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]
    assert vectors
    for vector in vectors:
        monkeypatch.setattr(_webhooks, "_now", lambda now=vector["now"]: float(now))
        headers = {
            "webhook-id": vector["id"],
            "webhook-timestamp": str(vector["timestamp"]),
            "webhook-signature": vector["signature"],
        }
        if vector["valid"]:
            assert verify(payload=vector["payload"], headers=headers, secret=vector["secret"]), (
                vector["name"]
            )
        else:
            with pytest.raises(WebhookVerificationError):
                verify(payload=vector["payload"], headers=headers, secret=vector["secret"])
