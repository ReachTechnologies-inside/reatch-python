# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Webhook verification (docs/11 section 2.8): Standard Webhooks, HMAC-SHA256 over
`{webhook-id}.{webhook-timestamp}.{raw body}` with the base64-decoded part of the `whsec_` secret.

Every `v1,` signature of the header is tried (secret rotation) and compared in constant time as the
whole `v1,<base64>` string, so trailing data after a valid signature is refused. The timestamp must
be within the tolerance of the clock, either way. The verified payload is converted to SDK form but
never validated: the platform may truncate oversized fields, and an event type this SDK does not
know yet is returned, not refused. Nothing is sent anywhere.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import re
import time
from collections.abc import Mapping
from functools import cache
from typing import Protocol, cast, get_args, get_type_hints

from reatch._convert import from_wire
from reatch._errors import WebhookVerificationError
from reatch._generated.shapes import SHAPES
from reatch._generated.types import UnknownWebhookEvent, WebhookEvent

DEFAULT_TOLERANCE_SECONDS = 300

_MAX_TIMESTAMP = 2**53 - 1
_SECRET_PREFIX = "whsec_"
_BASE64 = re.compile(r"[A-Za-z0-9+/]+={0,2}")
_TIMESTAMP = re.compile(r"[0-9]+")
# Signatures are space-separated; repeated header lines arrive joined with ", ", so a comma also
# separates before a `v<n>,` token. A comma followed by anything else stays in the candidate, so
# `v1,<valid>,extra` is refused.
_SPLIT = re.compile(r"\s+|,\s*(?=v[0-9]+,)")


class SupportsGet(Protocol):
    """A header container with a case-insensitive `get`: Django's `request.headers`, Starlette's,
    Flask's (Werkzeug's) and `httpx.Headers`. Only `get(name)` is called, so an overloaded `get`
    with extra parameters fits."""

    def get(self, key: str, /) -> str | None: ...


@cache
def _known_types() -> frozenset[str]:
    """The `type` values of the event classes of this SDK version."""
    return frozenset(
        value
        for member in get_args(WebhookEvent)
        for value in get_args(cast("object", get_type_hints(member)["type"]))
        if isinstance(value, str)
    )


def known_event(event: WebhookEvent | UnknownWebhookEvent) -> WebhookEvent | None:
    """The event itself if this SDK version knows its `type`, else None (an `UnknownWebhookEvent`,
    or a payload whose `type` is missing or not a string).

    Accepts a verified event and the `payload` of a webhook delivery alike.

    Narrows under mypy and pyright alike: after `known = known_event(event)` and
    `if known is not None`, `known["type"]` narrows `known["data"]` to the data of that event type.
    """
    event_type = cast("Mapping[str, object]", event).get("type")
    if not isinstance(event_type, str) or event_type not in _known_types():
        return None
    return cast("WebhookEvent", event)


def _now() -> float:
    """The clock of verification, in Unix seconds (a harness may replace it)."""
    return time.time()


def _header(headers: Mapping[str, str] | SupportsGet, name: str) -> str | None:
    """A header value by name, case-insensitively; several values are joined with a space."""
    if isinstance(headers, dict):
        values: list[str] = []
        for key, value in cast("dict[object, object]", headers).items():
            if not isinstance(key, str) or key.lower() != name:
                continue
            if isinstance(value, str):
                values.append(value)
            elif isinstance(value, list | tuple):
                values.extend(item for item in cast("list[object]", value) if isinstance(item, str))
        return " ".join(values) if values else None
    found = headers.get(name)
    return found if isinstance(found, str) else None


def _required(headers: Mapping[str, str] | SupportsGet, name: str) -> str:
    value = (_header(headers, name) or "").strip()
    if not value:
        raise WebhookVerificationError(f"The {name} header is missing.")
    return value


def _secret_key(secret: object) -> bytes:
    """The HMAC key of a secret: the base64 part after `whsec_` (the prefix may be left out)."""
    if not isinstance(secret, str):
        raise TypeError(
            "webhooks.verify: secret must be the endpoint signing secret, a whsec_... string."
        )
    encoded = secret.removeprefix(_SECRET_PREFIX)
    if not encoded or len(encoded) % 4 != 0 or _BASE64.fullmatch(encoded) is None:
        raise TypeError(
            "webhooks.verify: secret is not a valid signing secret (whsec_ followed by base64)."
        )
    try:
        return base64.b64decode(encoded, validate=True)
    except binascii.Error:
        raise TypeError(
            "webhooks.verify: secret is not a valid signing secret (whsec_ followed by base64)."
        ) from None


def _payload_bytes(payload: object) -> bytes:
    if isinstance(payload, str):
        return payload.encode("utf-8")
    if isinstance(payload, bytes | bytearray):
        return bytes(payload)
    if isinstance(payload, memoryview):
        return payload.tobytes()
    raise TypeError(
        "webhooks.verify: payload must be the raw body as a str, bytes, bytearray or memoryview,"
        " never parsed and re-serialised JSON."
    )


def verify(
    *,
    payload: str | bytes | bytearray | memoryview,
    headers: Mapping[str, str] | SupportsGet,
    secret: str,
    tolerance_seconds: int = DEFAULT_TOLERANCE_SECONDS,
) -> WebhookEvent | UnknownWebhookEvent:
    """Verify a webhook and return its event; raises `WebhookVerificationError`.

    An event whose `type` this SDK version does not know is returned as an `UnknownWebhookEvent`
    (its `data` a plain dict, as sent), never refused: keep a default branch.

    `payload` is the raw request body exactly as received. `headers` holds `webhook-id`,
    `webhook-timestamp` and `webhook-signature` (names in any case). `secret` is the endpoint's
    signing secret, `whsec_...`. `tolerance_seconds` is how far the timestamp may be from now,
    either way.
    """
    tolerance = tolerance_seconds
    if isinstance(tolerance, bool) or not (0 <= tolerance < float("inf")):
        raise TypeError(
            f"webhooks.verify: tolerance_seconds must be a finite number of at least 0,"
            f" got {tolerance!r}."
        )
    key = _secret_key(secret)
    body = _payload_bytes(payload)
    headers_object: object = headers
    if not isinstance(headers_object, dict) and not callable(getattr(headers_object, "get", None)):
        raise TypeError(
            "webhooks.verify: headers must be a dict or an object with a case-insensitive get()."
        )

    message_id = _required(headers, "webhook-id")
    timestamp = _required(headers, "webhook-timestamp")
    signatures = _required(headers, "webhook-signature")
    # Length first: int() refuses more than 4300 digits, and Node bounds it at 2**53 - 1.
    if (
        _TIMESTAMP.fullmatch(timestamp) is None
        or len(timestamp) > 16
        or int(timestamp) > _MAX_TIMESTAMP
    ):
        raise WebhookVerificationError(
            "The webhook-timestamp header is not a Unix time in seconds."
        )
    if abs(int(_now()) - int(timestamp)) > tolerance:
        raise WebhookVerificationError(
            f"The webhook-timestamp is more than {tolerance} seconds from now: a delayed or"
            " replayed message, or a wrong clock."
        )

    signed = f"{message_id}.{timestamp}.".encode() + body
    digest = hmac.new(key, signed, hashlib.sha256).digest()
    expected = ("v1," + base64.b64encode(digest).decode("ascii")).encode("ascii")
    matched = False
    # Every candidate is compared (no early exit): the time taken does not tell which one matched.
    for candidate in _SPLIT.split(signatures):
        if hmac.compare_digest(candidate.encode("utf-8"), expected):
            matched = True
    if not matched:
        raise WebhookVerificationError(
            "No webhook-signature matches the payload: check the secret, and pass the raw body."
        )

    try:
        event: object = json.loads(body.decode("utf-8"))
    except ValueError as cause:
        raise WebhookVerificationError("The signed payload is not UTF-8 JSON.") from cause
    if not isinstance(event, dict):
        raise WebhookVerificationError("The signed payload is not a JSON object.")
    return cast(
        "WebhookEvent | UnknownWebhookEvent",
        from_wire(cast("dict[str, object]", event), SHAPES["WebhookEvent"]),
    )
