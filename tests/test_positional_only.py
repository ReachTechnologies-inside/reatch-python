# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Path arguments are positional-only: a resource id in the URL path never has a keyword name, so
the parameter can be renamed without breaking callers (and an id never collides with a field)."""

from __future__ import annotations

import inspect
from functools import reduce
from typing import Any

import pytest

from reatch._async._client import AsyncClient
from reatch._generated.operations import OPERATIONS
from reatch._sync._client import Client

PATH_OPERATIONS = [name for name, op in OPERATIONS.items() if op.path_params]


def method_of(root: Any, dotted: str) -> Any:
    return reduce(getattr, dotted.split("."), root)


def make_clients() -> list[Any]:
    key = "rch_test_0123456789abcdef"
    return [Client(key), AsyncClient(key)]


def test_the_api_has_operations_with_path_parameters() -> None:
    assert len(PATH_OPERATIONS) >= 30


@pytest.mark.parametrize("name", PATH_OPERATIONS)
def test_path_parameters_are_positional_only(name: str) -> None:
    count = len(OPERATIONS[name].path_params)
    for client in make_clients():
        *resource, method = OPERATIONS[name].python_name.split(".")
        holder = method_of(client, ".".join(resource))
        for target in (getattr(holder, method), getattr(holder.with_response, method)):
            parameters = list(inspect.signature(target).parameters.values())
            leading = parameters[:count]
            assert [p.kind for p in leading] == [inspect.Parameter.POSITIONAL_ONLY] * count, (
                type(client).__name__,
                name,
            )
            for parameter in parameters[count:]:
                assert parameter.kind != inspect.Parameter.POSITIONAL_ONLY


def test_an_id_by_keyword_is_refused() -> None:
    client = Client("rch_test_0123456789abcdef")
    with pytest.raises(TypeError):
        client.emails.get(id="e_1")  # type: ignore[call-arg]  # pyright: ignore[reportCallIssue]
