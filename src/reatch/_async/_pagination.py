# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Cursor pagination for the asyncio client (docs/11 section 2.7). Hand-written: the sync twin,
`reatch._sync._pagination`, requests its first page at once and so has no pager.

A paged list answers `{object: "list", data, has_more, next_cursor, prev_cursor}`. A list call
returns an `AsyncPager`: `await` it for the first `AsyncPage`, or `async for` over it for every
item of every page. The next page is the same call with `cursor=<next_cursor>` added to the
params (query or body), as a new logical call.
"""

from __future__ import annotations

import builtins
from collections.abc import AsyncIterator, Generator, Mapping
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Generic, Literal, TypeVar, cast

from reatch._async._core import request
from reatch._generated.operations import OperationDef
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient

T = TypeVar("T")
_ENVELOPE = frozenset({"object", "data", "has_more", "next_cursor", "prev_cursor"})


class AsyncPage(Generic[T]):
    """One page of a list. `async for item in page` walks this page and every later one.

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

    async def next_page(self) -> AsyncPage[T] | None:
        """The next page, or `None` when this is the last one."""
        if not self.has_more or self.next_cursor is None:
            return None
        page: AsyncPage[T]
        page, _ = await _fetch(self._call.after(self.next_cursor))
        return page

    async def __aiter__(self) -> AsyncIterator[T]:
        page: AsyncPage[T] | None = self
        while page is not None:
            for item in page.data:
                yield item
            page = await page.next_page()

    def __repr__(self) -> str:
        return (
            f"AsyncPage(data=<{len(self.data)} items>, has_more={self.has_more!r},"
            f" next_cursor={self.next_cursor!r})"
        )


class AsyncPager(Generic[T]):
    """A list call. `await` it for the first page, or `async for` over it for every item.

    Nothing is sent until then; each `await` or `async for` starts from a new first request.
    """

    def __init__(self, call: _Call) -> None:
        self._call = call

    async def _first_page(self) -> AsyncPage[T]:
        page: AsyncPage[T]
        page, _ = await _fetch(self._call)
        return page

    def __await__(self) -> Generator[Any, None, AsyncPage[T]]:
        return self._first_page().__await__()

    async def __aiter__(self) -> AsyncIterator[T]:
        page = await self._first_page()
        async for item in page:
            yield item


@dataclass(frozen=True)
class _Call:
    """The arguments of one list call, kept to ask for the next page."""

    client: AsyncClient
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


async def _fetch(call: _Call) -> tuple[AsyncPage[Any], ResponseMeta]:
    body, meta = await request(call.client, call.op, call.path, call.params, call.options)
    return AsyncPage(body, call), meta


def _paged(op: OperationDef) -> OperationDef:
    if not op.paged:
        raise TypeError(f"{op.python_name} is not a paged list operation.")
    return op


def paginate(
    client: AsyncClient,
    op: OperationDef,
    path: tuple[str, ...],
    params: Mapping[str, object] | None,
    options: RequestOptions | None,
) -> AsyncPager[T]:  # pyright: ignore[reportInvalidTypeVarUse]
    """A pager over the paged list operation `op`; nothing is sent yet."""
    return AsyncPager(_Call(client, _paged(op), path, params, options))


async def first_page_with_meta(
    client: AsyncClient,
    op: OperationDef,
    path: tuple[str, ...],
    params: Mapping[str, object] | None,
    options: RequestOptions | None,
) -> tuple[AsyncPage[T], ResponseMeta]:  # pyright: ignore[reportInvalidTypeVarUse]
    """The first page of the paged list operation `op`, with its response metadata."""
    return await _fetch(_Call(client, _paged(op), path, params, options))


def _str_or_none(value: object) -> str | None:
    return value if isinstance(value, str) else None
