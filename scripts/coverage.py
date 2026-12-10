# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""SDK method coverage against the pinned API document (openapi/openapi.json).

- every operation with `x-reatch-phase` <= 1 and an `x-reatch-sdk-method` has its method on a
  `Client`, on an `AsyncClient`, and on the `with_response` twin of each;
- every public method of the clients maps back to such an operation (or is a local method below).

Exits 1 and lists the gaps. `--write-sdk-methods FILE` writes the canonical method names (the
`x-reatch-sdk-method` form, e.g. `apiKeys.create`) as a JSON array, for
`reatch-conformance coverage --sdk-methods FILE`.

    python scripts/coverage.py [--write-sdk-methods FILE]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from reatch._async._client import AsyncClient
from reatch._generated.operations import OPERATIONS
from reatch._sync._client import Client

ROOT = Path(__file__).resolve().parent.parent
# Public methods that call no API operation.
LOCAL_METHODS = {"webhooks.verify": "verifies a webhook signature locally"}
_RESOURCE_BASES = ("Resource", "WithResponse")


def _is_resource(value: object) -> bool:
    return type(value).__name__.endswith(_RESOURCE_BASES) and type(value).__module__.startswith(
        "reatch."
    )


def methods_of(target: object, prefix: str, out: set[str]) -> set[str]:
    """The public methods of a resource tree, dotted under `prefix` (`with_response` skipped)."""
    for name in dir(type(target)):
        if not name.startswith("_") and callable(getattr(type(target), name)):
            out.add(prefix + name)
    for name, value in vars(target).items():
        if name.startswith("_") or name == "with_response":
            continue
        if _is_resource(value):
            methods_of(value, f"{prefix}{name}.", out)
    return out


def twins_of(target: object, prefix: str, out: set[str]) -> set[str]:
    """The methods of every `with_response` twin in the tree, dotted as the main methods are."""
    twin = vars(target).get("with_response")
    if twin is not None:
        methods_of(twin, prefix, out)
    for name, value in vars(target).items():
        if not name.startswith("_") and name != "with_response" and _is_resource(value):
            twins_of(value, f"{prefix}{name}.", out)
    return out


def tree(client: Client | AsyncClient) -> tuple[set[str], set[str]]:
    """(methods, with_response methods) of a client, as dotted python names."""
    methods: set[str] = set()
    twins: set[str] = set()
    for name, value in vars(client).items():
        if not name.startswith("_") and _is_resource(value):
            methods_of(value, f"{name}.", methods)
            twins_of(value, f"{name}.", twins)
    return methods, twins


def documented() -> dict[str, str]:
    """`x-reatch-sdk-method` -> operationId, for the operations of phase <= 1."""
    doc = json.loads((ROOT / "openapi" / "openapi.json").read_text(encoding="utf-8"))
    result: dict[str, str] = {}
    for item in doc["paths"].values():
        for op in item.values():
            if not isinstance(op, dict):
                continue
            method = op.get("x-reatch-sdk-method")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            phase = op.get("x-reatch-phase")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            if isinstance(method, str) and isinstance(phase, int) and phase <= 1:
                result[method] = str(op["operationId"])  # pyright: ignore[reportUnknownArgumentType]
    return result


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="coverage.py", description="SDK method coverage.")
    parser.add_argument("--write-sdk-methods", metavar="FILE", help="write the canonical names")
    args = parser.parse_args(argv)

    canonical = {name: op.sdk_method for name, op in OPERATIONS.items()}
    doc_methods = documented()
    gaps: list[str] = []

    for label, client in (
        ("Client", Client("rch_test_coverage")),
        ("AsyncClient", AsyncClient("rch_test_coverage")),
    ):
        methods, twins = tree(client)
        api = {m for m in methods if m not in LOCAL_METHODS}
        for method, op_id in sorted(doc_methods.items()):
            python = next((n for n, c in canonical.items() if c == method), None)
            if python is None or python not in api:
                gaps.append(f"MISSING {label}.{method} ({op_id})")
            elif python not in twins:
                gaps.append(f"MISSING {label}.with_response.{method} ({op_id})")
        for name in sorted(api):
            if name not in canonical:
                gaps.append(f"UNMAPPED {label}.{name}: no operation has this method")
            elif canonical[name] not in doc_methods:
                gaps.append(f"UNMAPPED {label}.{name}: not a shipped operation of the document")
        for name in sorted(twins - api):
            gaps.append(f"UNMAPPED {label}.with_response.{name}: no main method")

    print(f"{len(doc_methods)} operations in the document; {len(canonical)} in the SDK.")
    for gap in gaps:
        print(gap)
    if args.write_sdk_methods:
        names = sorted({*canonical.values(), *LOCAL_METHODS})
        Path(args.write_sdk_methods).write_text(
            json.dumps(names, indent=2) + "\n", encoding="utf-8"
        )
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
