# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Cursor pagination for the sync client (docs/11 section 2.7). Hand-written twin of
`reatch._async._pagination`: a list call requests its first page at once and returns it.

A paged list answers `{object: "list", data, has_more, next_cursor, prev_cursor}`. Iterating a
`Page` walks every item of that page and of every later page. The next page is the same call with
`cursor=<next_cursor>` added to the params (query or body), as a new logical call.
"""

from __future__ import annotations

import builtins
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeVar, cast

from reatch._generated.operations import OperationDef
from reatch._response import RequestOptions, ResponseMeta
from reatch._sync._core import request

if TYPE_CHECKING:
    from reatch._sync._client import Client

T = TypeVar("T")
_ENVELOPE = frozenset({"object", "data", "has_more", "next_cursor", "prev_cursor"})


class Page(Generic[T]):
    """One page of a list. `for item in page` walks this page and every later one.

    A field of the list envelope this SDK does not know yet (a newer API release) is an attribute
    too, under its wire name, unless the name is private or taken by the class.
    """

    object: Literal["list"]
    data: list[T]
    has_more: bool
    next_cursor: str | None
    """Pass back unchanged to get the next (older) page; `None` on the last page."""
    prev_cursor: str | None

    def __init__(self, body: builtins.object, call: _Call) -> None:
        envelope: Mapping[str, object] = (
            cast("Mapping[str, object]", body) if isinstance(body, Mapping) else {}
        )
        for key, value in envelope.items():
            if key not in _ENVELOPE and not key.startswith("_") and not hasattr(type(self), key):
                setattr(self, key, value)
        self.object = "list"
        data = envelope.get("data")
        self.data = cast("list[T]", data) if isinstance(data, list) else []
        self.has_more = envelope.get("has_more") is True
        self.next_cursor = _str_or_none(envelope.get("next_cursor"))
        self.prev_cursor = _str_or_none(envelope.get("prev_cursor"))
        self._call = call

    def next_page(self) -> Page[T] | None:
        """The next page, or `None` when this is the last one."""
        if not self.has_more or self.next_cursor is None:
            return None
        page: Page[T]
        page, _ = _fetch(self._call.after(self.next_cursor))
        return page

    def __iter__(self) -> Iterator[T]:
        page: Page[T] | None = self
        while page is not None:
            yield from page.data
            page = page.next_page()

    def __repr__(self) -> str:
        return (
            f"Page(data=<{len(self.data)} items>, has_more={self.has_more!r},"
            f" next_cursor={self.next_cursor!r})"
        )


@dataclass(frozen=True)
class _Call:
    """The arguments of one list call, kept to ask for the next page."""

    client: Client
    op: OperationDef
    path: tuple[str, ...]
    params: Mapping[str, object] | None
    options: RequestOptions | None

    def after(self, cursor: str) -> _Call:
        """The call for the page after `cursor`: the same params plus `cursor`."""
        options = self.options
        if options is not None and "idempotency_key" in options:
            # The caller's Idempotency-Key named the first call only: each page is a new call.
            options = options.copy()
            del options["idempotency_key"]
        return replace(self, params={**(self.params or {}), "cursor": cursor}, options=options)


def _fetch(call: _Call) -> tuple[Page[Any], ResponseMeta]:
    body, meta = request(call.client, call.op, call.path, call.params, call.options)
    return Page(body, call), meta


def _paged(op: OperationDef) -> OperationDef:
    if not op.paged:
        raise TypeError(f"{op.python_name} is not a paged list operation.")
    return op


def paginate(
    client: Client,
    op: OperationDef,
    path: tuple[str, ...],
    params: Mapping[str, object] | None,
    options: RequestOptions | None,
) -> Page[T]:  # pyright: ignore[reportInvalidTypeVarUse]
    """The first page of the paged list operation `op` (requested now)."""
    page: Page[T]
    page, _ = _fetch(_Call(client, _paged(op), path, params, options))
    return page


def first_page_with_meta(
    client: Client,
    op: OperationDef,
    path: tuple[str, ...],
    params: Mapping[str, object] | None,
    options: RequestOptions | None,
) -> tuple[Page[T], ResponseMeta]:  # pyright: ignore[reportInvalidTypeVarUse]
    """The first page of the paged list operation `op`, with its response metadata."""
    return _fetch(_Call(client, _paged(op), path, params, options))


def _str_or_none(value: object) -> str | None:
    return value if isinstance(value, str) else None
