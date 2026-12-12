# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""`known_event`: the run-time answers, and the narrowing a type checker
does with them (this file is checked by mypy --strict and pyright, so a regression fails them)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import reatch
from reatch._generated.types import UnknownWebhookEvent, WebhookDelivery, WebhookEvent

CREATED = datetime(2026, 12, 9, tzinfo=UTC)


def known_event() -> WebhookEvent | UnknownWebhookEvent:
    delivered: Any = {
        "api_version": "v1",
        "created_at": CREATED,
        "data": {"email_id": "e1"},
        "id": "evt_1",
        "livemode": False,
        "object": "event",
        "type": "email.delivered",
    }
    return delivered  # type: ignore[no-any-return]


def unknown_event() -> WebhookEvent | UnknownWebhookEvent:
    unknown: UnknownWebhookEvent = {
        "id": "evt_2",
        "object": "event",
        "type": "future.thing",
        "api_version": "v1",
        "livemode": False,
        "created_at": CREATED,
        "data": {"x": 1},
    }
    return unknown


def test_runtime_answers() -> None:
    assert reatch.known_event(unknown_event()) is None
    assert reatch.known_event(known_event()) == known_event()
    assert "known_event" in reatch.__all__


def describe(event: WebhookEvent | UnknownWebhookEvent) -> str:
    known = reatch.known_event(event)
    if known is None:
        return event["type"]
    if known["type"] == "email.bounced":
        return known["data"]["bounce"]["type"]  # only the bounce event's data has `bounce`
    if known["type"] == "email.delivered":
        return known["data"]["email_id"]
    return known["id"]


def test_narrowing_code_runs() -> None:
    assert describe(known_event()) == "e1"
    assert describe(unknown_event()) == "future.thing"


def test_missing_or_non_string_type_is_not_a_known_event() -> None:
    missing: Any = {"id": "evt_3", "created_at": CREATED, "data": {}}
    not_a_string: Any = {"id": "evt_4", "type": 7, "created_at": CREATED, "data": {}}
    unhashable: Any = {"id": "evt_5", "type": ["email.sent"], "created_at": CREATED, "data": {}}

    assert reatch.known_event(missing) is None
    assert reatch.known_event(not_a_string) is None
    assert reatch.known_event(unhashable) is None


def test_a_webhook_delivery_payload_is_accepted() -> None:
    delivery: WebhookDelivery = {
        "object": "webhook_delivery",
        "id": "dl_1",
        "event_id": "evt_2",
        "event_type": "future.thing",
        "status": "succeeded",
        "attempt_count": 1,
        "next_attempt_at": None,
        "created_at": CREATED,
        "payload": unknown_event(),
    }

    assert reatch.known_event(delivery["payload"]) is None
