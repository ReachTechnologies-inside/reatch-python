# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The two bases of every resource: `AsyncResource` returns the result, `...WithResponse` returns
the result with its `ResponseMeta`. Each public method of a resource is one call naming its
operation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from reatch._async import _pagination
from reatch._async._core import request
from reatch._generated.operations import OperationDef
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._async._client import AsyncClient

R = TypeVar("R")
T = TypeVar("T")


class AsyncResource:
    """A namespace of the client: its methods return the result of the call."""

    def __init__(self, client: AsyncClient) -> None:
        self._client = client

    async def _call(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> R:  # type: ignore[type-var,unused-ignore]  # pyright: ignore[reportInvalidTypeVarUse]
        body, _ = await request(self._client, op, path, params, options)
        return cast("R", body)

    def _page(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> _pagination.AsyncPager[T]:  # pyright: ignore[reportInvalidTypeVarUse]
        return _pagination.paginate(self._client, op, path, params, options)


class AsyncResourceWithResponse:
    """The same namespace, each method returning `(result, ResponseMeta)`."""

    def __init__(self, client: AsyncClient) -> None:
        self._client = client

    async def _call(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> tuple[R, ResponseMeta]:  # pyright: ignore[reportInvalidTypeVarUse]
        body, meta = await request(self._client, op, path, params, options)
        return cast("R", body), meta

    async def _page(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> tuple[_pagination.AsyncPage[T], ResponseMeta]:  # pyright: ignore[reportInvalidTypeVarUse]
        return await _pagination.first_page_with_meta(self._client, op, path, params, options)
