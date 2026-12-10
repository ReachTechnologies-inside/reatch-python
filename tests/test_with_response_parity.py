# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Each `with_response` twin has the methods and parameters of its resource, and returns
`tuple[<R>, ResponseMeta]` where the resource returns `<R>` (a paged list: the first page, not the
pager)."""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from types import ModuleType
from typing import Any, cast

import pytest

import reatch._async.resources as async_resources
import reatch._sync.resources as sync_resources

# The methods that call no API operation exist on the resource only.
LOCAL = {("WebhooksResource", "verify")}

TREES = [
    pytest.param(
        async_resources, "Async", "_pagination.AsyncPager", "_pagination.AsyncPage", id="async"
    ),
    pytest.param(sync_resources, "", "_pagination.Page", "_pagination.Page", id="sync"),
]


def classes(package: ModuleType, suffix: str) -> dict[str, type]:
    found: dict[str, type] = {}
    for module_info in pkgutil.iter_modules(package.__path__):
        if module_info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{package.__name__}.{module_info.name}")
        for name, value in vars(module).items():
            if (
                inspect.isclass(value)
                and name.endswith(suffix)
                and value.__module__ == module.__name__
            ):
                found[name] = value
    return found


def public_methods(cls: type) -> dict[str, inspect.Signature]:
    return {
        name: inspect.signature(member)
        for name, member in vars(cls).items()
        if not name.startswith("_") and callable(member)
    }


@pytest.mark.parametrize(("package", "prefix", "pager", "page"), TREES)
def test_with_response_parity(package: ModuleType, prefix: str, pager: str, page: str) -> None:
    resources = classes(package, "Resource")
    twins = classes(package, "WithResponse")
    assert len(resources) == 22  # the 8 top-level resources and their 14 nested ones
    assert {name.removesuffix("Resource") + "WithResponse" for name in resources} == set(twins)
    for name, resource in resources.items():
        twin = twins[name.removesuffix("Resource") + "WithResponse"]
        main = public_methods(resource)
        twin_methods = public_methods(twin)
        local = {method for owner, method in LOCAL if name.removeprefix("Async") == owner}
        assert set(main) - local == set(twin_methods), name
        for method, signature in main.items():
            if method in local:
                continue
            other = twin_methods[method]
            assert list(signature.parameters.values()) == list(other.parameters.values()), (
                f"{name}.{method}"
            )
            returns = signature.return_annotation
            assert isinstance(returns, str)
            if returns.startswith(pager + "["):
                expected = f"tuple[{page}[{returns.removeprefix(pager + '[')}, ResponseMeta]"
            else:
                expected = f"tuple[{returns}, ResponseMeta]"
            assert other.return_annotation == expected, f"{name}.{method}"


@pytest.mark.parametrize(("package", "prefix", "pager", "page"), TREES)
def test_every_resource_carries_its_twin(
    package: ModuleType, prefix: str, pager: str, page: str
) -> None:
    client_module = importlib.import_module(
        "reatch._async._client" if prefix else "reatch._sync._client"
    )
    client: Any = (client_module.AsyncClient if prefix else client_module.Client)("rch_test_x")

    def walk(resource: Any) -> int:
        count = 1
        twin = resource.with_response
        assert (
            type(twin).__name__ == type(resource).__name__.removesuffix("Resource") + "WithResponse"
        )
        attributes = cast("dict[str, object]", vars(resource))
        for name, value in attributes.items():
            if type(value).__name__.endswith("Resource"):
                assert type(getattr(twin, name)).__name__.endswith("WithResponse")
                count += walk(value)
        return count

    top = ("api_keys", "batch", "domains", "emails", "privacy", "suppressions", "usage", "webhooks")
    assert sum(walk(getattr(client, name)) for name in top) == 22
