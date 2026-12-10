# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
# Generated from _async by scripts/unasync.py. Do not edit.
"""The two bases of every resource: `Resource` returns the result, `...WithResponse` returns
the result with its `ResponseMeta`. Each public method of a resource is one call naming its
operation."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from reatch._sync import _pagination
from reatch._sync._core import request
from reatch._generated.operations import OperationDef
from reatch._response import RequestOptions, ResponseMeta

if TYPE_CHECKING:
    from reatch._sync._client import Client

R = TypeVar("R")
T = TypeVar("T")


class Resource:
    """A namespace of the client: its methods return the result of the call."""

    def __init__(self, client: Client) -> None:
        self._client = client

    def _call(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> R:  # type: ignore[type-var,unused-ignore]  # pyright: ignore[reportInvalidTypeVarUse]
        body, _ = request(self._client, op, path, params, options)
        return cast("R", body)

    def _page(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> _pagination.Page[T]:  # pyright: ignore[reportInvalidTypeVarUse]
        return _pagination.paginate(self._client, op, path, params, options)


class ResourceWithResponse:
    """The same namespace, each method returning `(result, ResponseMeta)`."""

    def __init__(self, client: Client) -> None:
        self._client = client

    def _call(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> tuple[R, ResponseMeta]:  # pyright: ignore[reportInvalidTypeVarUse]
        body, meta = request(self._client, op, path, params, options)
        return cast("R", body), meta

    def _page(
        self,
        op: OperationDef,
        path: tuple[str, ...],
        params: Mapping[str, Any] | None,
        options: RequestOptions | None,
    ) -> tuple[_pagination.Page[T], ResponseMeta]:  # pyright: ignore[reportInvalidTypeVarUse]
        return _pagination.first_page_with_meta(self._client, op, path, params, options)
