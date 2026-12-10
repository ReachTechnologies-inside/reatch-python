# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
from __future__ import annotations

import copy
from datetime import UTC, datetime, timedelta, timezone
from typing import cast

import pytest

from reatch._convert import from_wire, to_wire
from reatch._generated.shapes import SHAPES, ArrayShape, DateShape, MapShape, ObjectShape

SEND = ObjectShape(
    {
        "scheduled_at": DateShape(),
        "tags": MapShape(),
        "headers": MapShape(),
        "attachments": ArrayShape(ObjectShape({"expires": DateShape()})),
    }
)


def test_to_wire_does_not_mutate() -> None:
    params = {
        "to": ["a@example.com"],
        "scheduled_at": datetime(2026, 12, 10, 10, tzinfo=UTC),
        "tags": {"userId": "1", "nested": {"when": datetime(2026, 1, 1, tzinfo=UTC)}},
        "attachments": [{"filename": "a.txt", "expires": datetime(2027, 1, 1, tzinfo=UTC)}],
    }
    before = copy.deepcopy(params)
    out = to_wire(params, SEND)
    assert params == before
    assert isinstance(params["scheduled_at"], datetime)
    assert out == {
        "to": ["a@example.com"],
        "scheduled_at": "2026-12-10T10:00:00.000Z",
        "tags": {"userId": "1", "nested": {"when": datetime(2026, 1, 1, tzinfo=UTC)}},
        "attachments": [{"filename": "a.txt", "expires": "2027-01-01T00:00:00.000Z"}],
    }
    assert out is not params
    assert out["attachments"] is not params["attachments"]  # type: ignore[index]
    # reusable: the second conversion gives the same result
    assert to_wire(params, SEND) == out


def test_naive_datetime_rejected() -> None:
    with pytest.raises(TypeError, match="naive datetime"):
        to_wire({"scheduled_at": datetime(2026, 12, 10, 10)}, SEND)
    with pytest.raises(TypeError, match=r"datetime\.now\(timezone\.utc\)"):
        to_wire({"attachments": [{"expires": datetime(2026, 1, 1)}]}, SEND)


def test_string_date_passes_through_and_offsets_convert() -> None:
    assert to_wire({"scheduled_at": "tomorrow-ish"}, SEND) == {"scheduled_at": "tomorrow-ish"}
    plus2 = datetime(2026, 12, 10, 12, tzinfo=timezone(timedelta(hours=2)))
    assert to_wire({"scheduled_at": plus2}, SEND) == {"scheduled_at": "2026-12-10T10:00:00.000Z"}


def test_sub_millisecond_uses_microseconds() -> None:
    d = datetime(2026, 12, 10, 10, 0, 0, 123456, tzinfo=UTC)
    assert to_wire({"scheduled_at": d}, SEND) == {"scheduled_at": "2026-12-10T10:00:00.123456Z"}
    d = datetime(2026, 12, 10, 10, 0, 0, 123000, tzinfo=UTC)
    assert to_wire({"scheduled_at": d}, SEND) == {"scheduled_at": "2026-12-10T10:00:00.123Z"}


def test_map_keys_untouched() -> None:
    value = {
        "tags": {"userId": "1", "order_ref": "x"},
        "headers": {"X-Entity-Ref-ID": "a"},
    }
    assert to_wire(value, SEND) == value
    assert from_wire(value, SEND) == value


def test_dates_round_trip() -> None:
    shape = ObjectShape({"created_at": DateShape()})
    got = from_wire({"created_at": "2026-12-10T10:00:00Z"}, shape)
    assert got == {"created_at": datetime(2026, 12, 10, 10, tzinfo=UTC)}
    assert cast("dict[str, datetime]", got)["created_at"].tzinfo is not None
    assert to_wire(got, shape) == {"created_at": "2026-12-10T10:00:00.000Z"}


def test_from_wire_offsets_and_fractions() -> None:
    shape = ObjectShape({"at": DateShape()})
    got = from_wire({"at": "2026-12-10T12:00:00.123456+02:00"}, shape)
    assert got == {"at": datetime(2026, 12, 10, 10, 0, 0, 123456, tzinfo=UTC)}
    got = from_wire({"at": "2026-12-10T10:00:00.1234567891Z"}, shape)
    assert cast("dict[str, datetime]", got)["at"].year == 2026


@pytest.mark.parametrize("bad", ["not a date", "", "2026-12-10", "2026-12-10T10:00:00", 5, None])
def test_unparseable_date_left_as_is(bad: object) -> None:
    shape = ObjectShape({"at": DateShape()})
    assert from_wire({"at": bad}, shape) == {"at": bad}


def test_unknown_fields_pass_through() -> None:
    shape = ObjectShape({"created_at": DateShape()})
    wire = {"created_at": "2026-12-10T10:00:00Z", "new_field": {"a_b": "2026-12-10T10:00:00Z"}}
    got = from_wire(wire, shape)
    assert isinstance(got, dict)
    assert got["new_field"] == {"a_b": "2026-12-10T10:00:00Z"}
    sent = to_wire({"extra": {"a_b": 1}, "scheduled_at": None}, SEND)
    assert sent == {"extra": {"a_b": 1}, "scheduled_at": None}


def test_arrays_and_none_shape() -> None:
    shape = ArrayShape(ObjectShape({"at": DateShape()}))
    got = from_wire([{"at": "2026-12-10T10:00:00Z"}, {"at": "x"}], shape)
    assert got == [{"at": datetime(2026, 12, 10, 10, tzinfo=UTC)}, {"at": "x"}]
    raw = {"a": [1]}
    assert to_wire(raw, None) is raw
    assert from_wire(raw, None) is raw
    assert from_wire("scalar", shape) == "scalar"


def test_generated_query_shape() -> None:
    assert "listEmails:query" in SHAPES
