# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Cursor pagination: the first page, `next_page()`, and iteration over every page."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from reatch._async import _pagination
from reatch._async._client import AsyncClient
from reatch._generated.operations import OPERATIONS
from reatch._response import ResponseMeta

KEY = "rch_test_0123456789abcdef"
Item = dict[str, object]


class Pages:
    """Serves three pages of two emails; the cursor is read from the query or the JSON body."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.method == "POST":
            cursor = json.loads(request.content).get("cursor")
        else:
            cursor = request.url.params.get("cursor")
        index = {None: 0, "c1": 1, "c2": 2}[cursor]
        last = index == 2
        body = {
            "object": "list",
            "data": [
                {"id": f"em_{2 * index + n}", "created_at": "2026-12-10T10:00:00Z"} for n in (1, 2)
            ],
            "has_more": not last,
            "next_cursor": None if last else f"c{index + 1}",
            "prev_cursor": None if index == 0 else f"p{index}",
        }
        return httpx.Response(200, json=body, headers={"Reatch-Request-Id": f"req_{index}"})


def client_for(pages: Pages) -> AsyncClient:
    http = httpx.AsyncClient(transport=httpx.MockTransport(pages))
    return AsyncClient(KEY, http_client=http)


def emails_list(client: AsyncClient) -> _pagination.AsyncPager[Item]:
    return _pagination.paginate(client, OPERATIONS["emails.list"], (), {"limit": 2}, None)


def ids(items: list[Item]) -> list[object]:
    return [item["id"] for item in items]


@pytest.mark.anyio
async def test_await_gives_first_page() -> None:
    pages = Pages()
    page = await emails_list(client_for(pages))
    assert ids(page.data) == ["em_1", "em_2"]
    assert page.data[0]["created_at"] == datetime(2026, 12, 10, 10, tzinfo=UTC)
    assert (page.has_more, page.next_cursor, page.prev_cursor) == (True, "c1", None)
    assert len(pages.requests) == 1
    assert pages.requests[0].url.params.multi_items() == [("limit", "2")]


@pytest.mark.anyio
async def test_iterates_every_page() -> None:
    pages = Pages()
    items = [item async for item in emails_list(client_for(pages))]
    assert ids(items) == ["em_1", "em_2", "em_3", "em_4", "em_5", "em_6"]
    assert len(pages.requests) == 3
    assert [r.url.params.multi_items() for r in pages.requests] == [
        [("limit", "2")],
        [("limit", "2"), ("cursor", "c1")],
        [("limit", "2"), ("cursor", "c2")],
    ]


@pytest.mark.anyio
async def test_next_page_none_at_end() -> None:
    pages = Pages()
    first = await emails_list(client_for(pages))
    second = await first.next_page()
    assert second is not None
    assert ids(second.data) == ["em_3", "em_4"]
    assert second.prev_cursor == "p1"
    third = await second.next_page()
    assert third is not None
    assert (ids(third.data), third.has_more, third.next_cursor) == (["em_5", "em_6"], False, None)
    assert await third.next_page() is None
    assert len(pages.requests) == 3


@pytest.mark.anyio
async def test_page_iterates_from_itself_on() -> None:
    pages = Pages()
    first = await emails_list(client_for(pages))
    second = await first.next_page()
    assert second is not None
    assert ids([item async for item in second]) == ["em_3", "em_4", "em_5", "em_6"]


@pytest.mark.anyio
async def test_first_page_with_meta() -> None:
    pages = Pages()
    result: tuple[
        _pagination.AsyncPage[Item], ResponseMeta
    ] = await _pagination.first_page_with_meta(
        client_for(pages), OPERATIONS["emails.list"], (), None, None
    )
    page, meta = result
    assert ids(page.data) == ["em_1", "em_2"]
    assert (meta.status, meta.request_id) == (200, "req_0")


@pytest.mark.anyio
async def test_cursor_in_body_for_search() -> None:
    pages = Pages()
    params: dict[str, object] = {"limit": 2, "status": "sent"}
    pager: _pagination.AsyncPager[Item] = _pagination.paginate(
        client_for(pages),
        OPERATIONS["emails.search"],
        (),
        params,
        {"idempotency_key": "search-1"},
    )
    assert len([item async for item in pager]) == 6
    assert [json.loads(r.content) for r in pages.requests] == [
        {"limit": 2, "status": "sent"},
        {"limit": 2, "status": "sent", "cursor": "c1"},
        {"limit": 2, "status": "sent", "cursor": "c2"},
    ]
    assert params == {"limit": 2, "status": "sent"}  # the caller's dict is not touched
    keys = [r.headers["Idempotency-Key"] for r in pages.requests]
    # The caller's key names the first call only; every later page is a new logical call.
    assert keys[0] == "search-1"
    assert len(set(keys)) == 3


@pytest.mark.anyio
async def test_path_parameters_kept_on_later_pages() -> None:
    pages = Pages()
    pager: _pagination.AsyncPager[Item] = _pagination.paginate(
        client_for(pages), OPERATIONS["emails.events.list"], ("em_9",), None, None
    )
    assert len([item async for item in pager]) == 6
    assert {r.url.path for r in pages.requests} == {"/v1/emails/em_9/events"}


@pytest.mark.anyio
async def test_unpaged_operation_refused() -> None:
    pages = Pages()
    with pytest.raises(TypeError, match=r"emails\.get is not a paged list operation"):
        await _pagination.first_page_with_meta(
            client_for(pages), OPERATIONS["emails.get"], ("em_1",), None, None
        )
    assert pages.requests == []


@pytest.mark.anyio
async def test_page_keeps_the_envelope() -> None:
    # The list envelope as received (docs/11 section 2.1: unknown fields pass through); a field
    # named like a private or class attribute does not replace it.
    body: dict[str, object] = {
        "object": "list",
        "data": [],
        "has_more": False,
        "next_cursor": None,
        "prev_cursor": None,
        "total_estimate": 12,
        "next_page": "not a method",
        "_call": "not the call",
    }
    http = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body))
    )
    page = await emails_list(AsyncClient(KEY, http_client=http))
    assert page.object == "list"
    assert getattr(page, "total_estimate") == 12  # noqa: B009
    assert {k: v for k, v in vars(page).items() if not k.startswith("_")} == {
        "object": "list",
        "data": [],
        "has_more": False,
        "next_cursor": None,
        "prev_cursor": None,
        "total_estimate": 12,
    }
    assert await page.next_page() is None
