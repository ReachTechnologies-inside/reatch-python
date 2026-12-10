# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Schema-driven conversion between the SDK form and the wire form.

Names are wire names in both directions. Only the date-time fields the document declares are
converted (aware UTC `datetime` in the SDK, RFC 3339 string on the wire); the contents of a map are
never touched, at any depth; unknown fields keep their name and value. The caller's input is never
mutated: the converted path is rebuilt.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import cast

from reatch._generated.shapes import ArrayShape, DateShape, ObjectShape, Shape


def _format_datetime(value: datetime) -> str:
    if value.tzinfo is None or value.utcoffset() is None:
        raise TypeError(
            "Got a naive datetime; pass an aware datetime, e.g. datetime.now(timezone.utc)."
        )
    utc = value.astimezone(UTC)
    timespec = "milliseconds" if utc.microsecond % 1000 == 0 else "microseconds"
    return utc.isoformat(timespec=timespec).removesuffix("+00:00") + "Z"


def _parse_datetime(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(UTC)


def to_wire(value: object, shape: Shape | None) -> object:
    """SDK form to wire form: aware `datetime` values of date-time fields become strings."""
    if value is None or shape is None:
        return value
    if isinstance(shape, DateShape):
        return _format_datetime(value) if isinstance(value, datetime) else value
    if isinstance(shape, ArrayShape):
        if isinstance(value, list | tuple):
            return [to_wire(item, shape.items) for item in cast("Sequence[object]", value)]
        return value
    if isinstance(shape, ObjectShape):
        if not isinstance(value, Mapping):
            return value
        items = cast("Mapping[str, object]", value)
        return {key: to_wire(item, shape.props.get(key)) for key, item in items.items()}
    return value  # map


def from_wire(value: object, shape: Shape | None) -> object:
    """Wire form to SDK form: date-time strings become aware UTC `datetime` (else kept as is)."""
    if value is None or shape is None:
        return value
    if isinstance(shape, DateShape):
        if isinstance(value, str):
            return _parse_datetime(value) or value
        return value
    if isinstance(shape, ArrayShape):
        if isinstance(value, list):
            return [from_wire(item, shape.items) for item in cast("list[object]", value)]
        return value
    if isinstance(shape, ObjectShape):
        if not isinstance(value, dict):
            return value
        items = cast("dict[str, object]", value)
        return {key: from_wire(item, shape.props.get(key)) for key, item in items.items()}
    return value  # map
