#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Generates src/reatch/_generated/ from the pinned OpenAPI document (openapi/openapi.json).

    operations.py  one OperationDef per SDK operation (x-reatch-phase <= 1 and an
                   x-reatch-sdk-method): method, path, parameters, shape ids, response kind and
                   whether a list is paged.
    shapes.py      the conversion shapes of the queries, request bodies, responses and webhook
                   events: where date-times and maps are. Subtrees with neither are omitted.
                   Unions merge their props.
    types.py       TypedDicts of the component schemas and of the operation parameters.

    python scripts/gen.py            write the three modules
    python scripts/gen.py --check    exit 1, listing the files that drifted, without writing

The generator refuses an openapi.json whose sha256 differs from openapi/PINNED.
Standard library only; output is deterministic (sorted, stable).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import keyword
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, cast

ROOT = Path(__file__).resolve().parent.parent
DOC_PATH = ROOT / "openapi" / "openapi.json"
PINNED_PATH = ROOT / "openapi" / "PINNED"
OUT_DIR = ROOT / "src" / "reatch" / "_generated"

HTTP_METHODS = ("get", "put", "post", "patch", "delete")
SDK_PHASE = 1
SCALAR_TYPES = ("string", "integer", "number", "boolean")
SUCCESS = re.compile(r"^2\d\d$")
SCHEMA_PREFIX = "#/components/schemas/"

LICENSE_HEADER = "# SPDX-License-Identifier: MIT\n# Copyright (c) 2026 re@ch\n"


class GenError(Exception):
    """A problem with the pinned document or the generator's assumptions about it."""


Schema = dict[str, Any]


def as_schema(value: Any) -> Schema | None:
    """`value` when it is a JSON object, else None (keeps the checkers from inferring Unknown)."""
    return cast("Schema", value) if isinstance(value, dict) else None


def as_list(value: Any) -> list[Any]:
    items: list[Any] = []
    if isinstance(value, list):
        items.extend(cast("list[Any]", value))  # type: ignore[redundant-cast]
    return items


def ref_name(ref: str) -> str:
    if not ref.startswith(SCHEMA_PREFIX):
        raise GenError(f"unsupported $ref {ref}")
    return ref[len(SCHEMA_PREFIX) :]


def types_of(schema: Schema) -> list[str]:
    declared = schema.get("type")
    if declared is None:
        return []
    if isinstance(declared, list):
        return [str(t) for t in as_list(declared)]
    return [str(declared)]


def pascal(text: str) -> str:
    """`api_keys.create` -> `ApiKeysCreate`; keeps the capitals already there (`WebhookEvent`)."""
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", text) if part)


def snake(segment: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", segment).lower()


# ---------------------------------------------------------------------------------------------
# Shapes (internal form, merged like reatch-node/scripts/shape-merge.mjs)
# ---------------------------------------------------------------------------------------------

ShapeKind = Literal["scalar", "date", "map", "array", "object"]


@dataclass(eq=False)
class Sh:
    """An internal shape. Compared by identity: the same component is the same object."""

    kind: ShapeKind
    # scalar: the explicit non-date types it was declared with (empty: untyped)
    types: tuple[str, ...] = ()
    items: Sh | None = None
    props: dict[str, Sh] = field(default_factory=lambda: {})


SCALAR = Sh("scalar")


def typed_scalar(types: list[str]) -> Sh:
    return Sh("scalar", types=tuple(sorted(types)))


def merge(a: Sh, b: Sh, where: str) -> Sh:
    """Merges the shapes of two union members; a scalar adds nothing to an object, map or array."""
    if a is b:
        return a
    if a.kind == "scalar" and b.kind == "scalar":
        return a if a.types else b
    if (a.kind == "date" and b.types) or (b.kind == "date" and a.types):
        types = "|".join(a.types or b.types)
        raise GenError(f"{where}: a union mixes a date-time and a {types} scalar")
    if a.kind == "scalar":
        return b
    if b.kind == "scalar":
        return a
    if a.kind != b.kind:
        raise GenError(f"{where}: a union mixes {a.kind} and {b.kind}")
    if a.kind == "array":
        assert a.items is not None
        assert b.items is not None
        return Sh("array", items=merge(a.items, b.items, f"{where}[]"))
    if a.kind == "object":
        props = dict(a.props)
        for key, shape in b.props.items():
            props[key] = merge(props[key], shape, f"{where}.{key}") if key in props else shape
        return Sh("object", props=props)
    return a  # map, date


class Document:
    """The OpenAPI document, with the lookups the generator needs."""

    def __init__(self, doc: dict[str, Any]) -> None:
        self.doc = doc
        self.schemas: dict[str, Schema] = doc.get("components", {}).get("schemas", {})
        self.parameters: dict[str, Schema] = doc.get("components", {}).get("parameters", {})

    def deref(self, schema: Any) -> Schema | None:
        current = as_schema(schema)
        while current is not None and "$ref" in current:
            current = self.schemas[ref_name(current["$ref"])]
        return current

    def collect_refs(self, value: Any, out: set[str]) -> None:
        """Adds the names of every component schema reachable from `value`."""
        node = as_schema(value)
        if node is None:
            for item in as_list(value):
                self.collect_refs(item, out)
            return
        ref: Any = node.get("$ref")
        if isinstance(ref, str):
            name = ref_name(ref)
            if name not in out:
                out.add(name)
                self.collect_refs(self.schemas[name], out)
        for item in node.values():
            self.collect_refs(item, out)


class ShapeBuilder:
    def __init__(self, document: Document) -> None:
        self.document = document
        self.components: dict[str, Sh] = {}
        self.building: set[str] = set()

    def component(self, name: str) -> Sh:
        if name in self.components:
            return self.components[name]
        if name in self.building:
            raise GenError(f"recursive schema {name}: shapes.py cannot express it")
        if name not in self.document.schemas:
            raise GenError(f"unknown schema {name}")
        self.building.add(name)
        shape = self.of(self.document.schemas[name], name)
        self.building.discard(name)
        self.components[name] = shape
        return shape

    def of(self, schema: Any, where: str) -> Sh:
        s = as_schema(schema)
        if s is None:
            return SCALAR
        if "$ref" in s:
            return self.component(ref_name(s["$ref"]))
        types = [t for t in types_of(s) if t != "null"]
        scalar_types = [t for t in types if t in SCALAR_TYPES]
        shape = (
            typed_scalar(scalar_types)
            if scalar_types and s.get("format") != "date-time"
            else SCALAR
        )
        additional = s.get("additionalProperties", None)
        if "properties" in s:
            shape = Sh(
                "object",
                props={key: self.of(sub, f"{where}.{key}") for key, sub in s["properties"].items()},
            )
        elif additional is not None and additional is not False:
            shape = Sh("map")
        elif "object" in types:
            shape = Sh("object")
        if "array" in types or "items" in s:
            shape = merge(shape, Sh("array", items=self.of(s.get("items"), f"{where}[]")), where)
        if s.get("format") == "date-time" and (not types or "string" in types):
            shape = merge(shape, Sh("date"), where)
        for key in ("allOf", "anyOf", "oneOf"):
            for i, sub in enumerate(s.get(key, [])):
                shape = merge(shape, self.of(sub, f"{where}.{key}[{i}]"), where)
        return shape


class Pruner:
    """Drops the subtrees that hold neither a date nor a map; keeps shared shapes shared."""

    def __init__(self) -> None:
        self.memo: dict[int, tuple[Sh, Sh | None]] = {}

    def prune(self, shape: Sh) -> Sh | None:
        cached = self.memo.get(id(shape))
        if cached is not None:
            return cached[1]
        result: Sh | None
        if shape.kind in ("date", "map"):
            result = shape
        elif shape.kind == "array":
            assert shape.items is not None
            items = self.prune(shape.items)
            result = Sh("array", items=items) if items is not None else None
        elif shape.kind == "object":
            props: dict[str, Sh] = {}
            for key in sorted(shape.props):
                kept = self.prune(shape.props[key])
                if kept is not None:
                    props[key] = kept
            result = Sh("object", props=props) if props else None
        else:
            result = None
        self.memo[id(shape)] = (shape, result)  # keeps `shape` alive so its id stays unique
        return result


# ---------------------------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------------------------


@dataclass
class Op:
    sdk_method: str
    python_name: str
    operation_id: str
    method: str
    path: str
    path_params: tuple[str, ...]
    params_in: Literal["body", "query", "none"]
    paged: bool
    response: Literal["json", "bytes", "empty"]
    request_shape: str | None
    response_shape: str | None
    body_schema: Schema | None
    query_params: list[Schema]


def json_schema_of(content: Any) -> Schema | None:
    media = as_schema((as_schema(content) or {}).get("application/json"))
    return as_schema(media.get("schema")) if media is not None else None


@dataclass
class Model:
    document: Document
    builder: ShapeBuilder
    pruner: Pruner
    operations: list[Op]
    op_shapes: dict[str, Sh]  # pruned shapes of inline schemas, by id
    input_refs: set[str]
    output_refs: set[str]


def shape_id(
    parts: tuple[ShapeBuilder, Pruner, dict[str, Sh]], schema: Any, key: str
) -> str | None:
    """The id of a schema's shape in SHAPES: the component name, or `key` for an inline schema."""
    builder, pruner, op_shapes = parts
    declared = as_schema(schema)
    if declared is not None and "$ref" in declared:
        name = ref_name(declared["$ref"])
        return name if pruner.prune(builder.component(name)) is not None else None
    pruned = pruner.prune(builder.of(schema, key))
    if pruned is None:
        return None
    op_shapes[key] = pruned
    return key


def build_model(document: Document) -> Model:
    builder = ShapeBuilder(document)
    pruner = Pruner()
    op_shapes: dict[str, Sh] = {}
    parts = (builder, pruner, op_shapes)
    operations: list[Op] = []
    seen_names: set[str] = set()

    for path, item in document.doc["paths"].items():
        for method in HTTP_METHODS:
            op: Schema | None = item.get(method)
            if op is None:
                continue
            operation_id = op.get("operationId")
            if not operation_id:
                raise GenError(f"{method.upper()} {path} has no operationId")
            sdk_method = op.get("x-reatch-sdk-method")
            phase = op.get("x-reatch-phase")
            if sdk_method is None or phase is None or phase > SDK_PHASE:
                continue
            python_name = ".".join(snake(segment) for segment in sdk_method.split("."))
            if python_name in seen_names:
                raise GenError(f"two operations are named {python_name}")
            seen_names.add(python_name)

            raw_params = [*item.get("parameters", []), *op.get("parameters", [])]
            parameters: list[Schema] = [
                document.parameters[p["$ref"].rsplit("/", 1)[-1]] if "$ref" in p else p
                for p in raw_params
            ]
            path_params = tuple(re.findall(r"\{([^}]+)\}", path))
            query_params = [p for p in parameters if p.get("in") == "query"]

            query_shape: str | None = None
            if query_params:
                props = {
                    str(p["name"]): builder.of(p.get("schema"), f"{operation_id}:query.{p['name']}")
                    for p in query_params
                }
                pruned_query = pruner.prune(Sh("object", props=props))
                if pruned_query is not None:
                    query_shape = f"{operation_id}:query"
                    op_shapes[query_shape] = pruned_query

            body_schema = json_schema_of(op.get("requestBody", {}).get("content"))
            request_shape = (
                shape_id(parts, body_schema, f"{operation_id}:request")
                if body_schema is not None
                else None
            )
            if body_schema is not None and query_params:
                raise GenError(f"{operation_id}: both a request body and query parameters")
            params_in: Literal["body", "query", "none"] = (
                "body" if body_schema is not None else "query" if query_params else "none"
            )
            if params_in == "query":
                request_shape = query_shape

            success = [
                (status, r)
                for status, r in op.get("responses", {}).items()
                if SUCCESS.match(status)
            ]
            media: list[Schema] = [
                m.get("schema", {}) for _, r in success for m in r.get("content", {}).values()
            ]
            response: Literal["json", "bytes", "empty"]
            response_shape: str | None = None
            paged = False
            if any(m.get("format") == "binary" for m in media):
                response = "bytes"
            elif not media:
                response = "empty"
            else:
                response = "json"
                json_schemas = [
                    s for s in (json_schema_of(r.get("content")) for _, r in success) if s
                ]
                if not json_schemas:
                    raise GenError(f"{operation_id}: a success response without a JSON schema")
                refs = {s["$ref"] for s in json_schemas if "$ref" in s}
                if len(refs) == 1 and all(s.get("$ref") in refs for s in json_schemas):
                    response_shape = shape_id(parts, json_schemas[0], f"{operation_id}:response")
                else:
                    merged = SCALAR
                    for i, s in enumerate(json_schemas):
                        merged = merge(
                            merged,
                            builder.of(s, f"{operation_id}:response[{i}]"),
                            f"{operation_id}:response",
                        )
                    pruned_response = pruner.prune(merged)
                    if pruned_response is not None:
                        response_shape = f"{operation_id}:response"
                        op_shapes[response_shape] = pruned_response
                listed: dict[str, Any] = (document.deref(json_schemas[0]) or {}).get(
                    "properties", {}
                )
                paged = "data" in listed and "has_more" in listed and "next_cursor" in listed
            if paged:
                has_cursor = any(p["name"] == "cursor" for p in query_params) or "cursor" in (
                    document.deref(body_schema) or {}
                ).get("properties", {})
                if not has_cursor:
                    raise GenError(f"{operation_id}: a paged list without a cursor parameter")

            operations.append(
                Op(
                    sdk_method=sdk_method,
                    python_name=python_name,
                    operation_id=operation_id,
                    method=method.upper(),
                    path=path,
                    path_params=path_params,
                    params_in=params_in,
                    paged=paged,
                    response=response,
                    request_shape=request_shape,
                    response_shape=response_shape,
                    body_schema=body_schema,
                    query_params=query_params,
                )
            )
    operations.sort(key=lambda o: o.python_name)

    # Webhook events: the shape is the component they reference.
    webhooks: dict[str, Schema] = document.doc.get("webhooks", {})
    for item in webhooks.values():
        for method in HTTP_METHODS:
            operation = as_schema(item.get(method)) or {}
            event_schema = json_schema_of(
                (as_schema(operation.get("requestBody")) or {}).get("content")
            )
            if event_schema is not None and "$ref" in event_schema:
                builder.component(ref_name(event_schema["$ref"]))

    # Which component schemas are inputs (request bodies, query parameters) and which outputs
    # (2xx responses, webhook events) of the operations the SDK exposes.
    input_refs: set[str] = set()
    output_refs: set[str] = set()
    exposed = {o.operation_id for o in operations}
    for item in document.doc["paths"].values():
        for method in HTTP_METHODS:
            op = item.get(method)
            if op is None or op.get("operationId") not in exposed:
                continue
            document.collect_refs(op.get("requestBody"), input_refs)
            document.collect_refs(
                [*item.get("parameters", []), *op.get("parameters", [])], input_refs
            )
            for status, r in op.get("responses", {}).items():
                if SUCCESS.match(status):
                    document.collect_refs(r, output_refs)
    document.collect_refs(document.doc.get("webhooks"), output_refs)
    return Model(document, builder, pruner, operations, op_shapes, input_refs, output_refs)


# ---------------------------------------------------------------------------------------------
# operations.py
# ---------------------------------------------------------------------------------------------


def header(pinned: dict[str, str]) -> str:
    return (
        f"{LICENSE_HEADER}"
        f"# Generated by scripts/gen.py from openapi/openapi.json (tag={pinned['tag']}, sha256={pinned['sha256']}).\n"
        "# Do not edit: pin the API document and run `python scripts/gen.py`.\n"
    )


def py_str(value: str) -> str:
    return json.dumps(
        value
    )  # JSON string syntax is valid Python for the ASCII text of the document


def emit_operations(model: Model, pinned: dict[str, str]) -> str:
    out = f'''{header(pinned)}"""One definition per API operation the SDK exposes, as the HTTP core needs it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class OperationDef:
    """One API operation. Names are wire names; shape ids index `reatch._generated.shapes.SHAPES`."""

    sdk_method: str
    """`x-reatch-sdk-method`, canonical camelCase (`apiKeys.create`)."""
    python_name: str
    """Each segment in snake_case (`api_keys.create`); the key of `OPERATIONS`."""
    operation_id: str
    method: Literal["GET", "POST", "PATCH", "PUT", "DELETE"]
    path: str
    """Below the API root, without `/v1`: `/emails/{{id}}`."""
    path_params: tuple[str, ...]
    """Path parameter names in path order."""
    params_in: Literal["body", "query", "none"]
    """Where the optional params dict goes: the JSON body, the query string, or nowhere."""
    paged: bool
    """A list answering `{{data, has_more, next_cursor, ...}}`; its `cursor` is in `params_in`."""
    response: Literal["json", "bytes", "empty"]
    request_shape: str | None
    """Shape id of the params (body or query); None when they hold no date-time and no map."""
    response_shape: str | None
    """Shape id of the JSON response; None when it holds no date-time and no map."""


OPERATIONS: dict[str, OperationDef] = {{
'''
    for op in model.operations:
        path_params = "(" + "".join(f"{py_str(p)}, " for p in op.path_params).rstrip(" ") + ")"
        if len(op.path_params) == 0:
            path_params = "()"
        request = py_str(op.request_shape) if op.request_shape else "None"
        response_shape = py_str(op.response_shape) if op.response_shape else "None"
        out += f"""    {py_str(op.python_name)}: OperationDef(
        sdk_method={py_str(op.sdk_method)},
        python_name={py_str(op.python_name)},
        operation_id={py_str(op.operation_id)},
        method={py_str(op.method)},
        path={py_str(op.path)},
        path_params={path_params},
        params_in={py_str(op.params_in)},
        paged={op.paged},
        response={py_str(op.response)},
        request_shape={request},
        response_shape={response_shape},
    ),
"""
    return out + "}\n"


# ---------------------------------------------------------------------------------------------
# shapes.py
# ---------------------------------------------------------------------------------------------


def emit_shapes(model: Model, pinned: dict[str, str]) -> str:
    pruner = model.pruner
    components: dict[str, Sh] = {}
    for name in sorted(model.builder.components):
        pruned = pruner.prune(model.builder.components[name])
        if pruned is not None:
            components[name] = pruned
    named: dict[int, str] = {
        id(s): n for n, s in components.items() if s.kind in ("object", "array")
    }

    def ident(name: str) -> str:
        return "_S_" + re.sub(r"[^A-Za-z0-9_]", "_", name)

    def expr(shape: Sh, indent: int, self_name: str | None) -> str:
        known = named.get(id(shape))
        if known is not None and known != self_name:
            return ident(known)
        if shape.kind == "date":
            return "_DATE"
        if shape.kind == "map":
            return "_MAP"
        if shape.kind == "array":
            assert shape.items is not None
            return f"ArrayShape({expr(shape.items, indent, None)})"
        outer = "    " * indent
        body = "".join(
            f"{outer}        {py_str(key)}: {expr(sub, indent + 2, None)},\n"
            for key, sub in shape.props.items()
        )
        return f"ObjectShape(\n{outer}    {{\n{body}{outer}    }}\n{outer})"

    def dependencies(shape: Sh, self_name: str | None, out: set[str]) -> None:
        known = named.get(id(shape))
        if known is not None and known != self_name:
            out.add(known)
            return
        if shape.kind == "array":
            assert shape.items is not None
            dependencies(shape.items, None, out)
        elif shape.kind == "object":
            for sub in shape.props.values():
                dependencies(sub, None, out)

    ordered: list[str] = []
    placed: set[str] = set()

    def place(name: str) -> None:
        if name in placed:
            return
        placed.add(name)
        deps: set[str] = set()
        dependencies(components[name], name, deps)
        for dep in sorted(deps):
            place(dep)
        ordered.append(name)

    for name in sorted(named.values()):
        place(name)

    out = f'''{header(pinned)}"""How a value converts between its wire form and the SDK form.

Which values are date-times (aware UTC `datetime` in the SDK) and which are maps (keys and
contents never touched). Everything not listed passes through unchanged.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class DateShape:
    """An RFC 3339 date-time string on the wire."""


@dataclass(frozen=True)
class MapShape:
    """A map (`additionalProperties` only): keys and values are never converted, at any depth."""


@dataclass(frozen=True)
class ArrayShape:
    items: Shape


@dataclass(frozen=True)
class ObjectShape:
    """Properties holding a date-time or a map, by wire name; other properties pass through."""

    props: Mapping[str, Shape]


Shape = DateShape | MapShape | ArrayShape | ObjectShape

_DATE = DateShape()
_MAP = MapShape()

'''
    for name in ordered:
        out += f"{ident(name)}: Shape = {expr(components[name], 0, name)}\n"
    out += (
        "\nSHAPES: dict[str, Shape] = {\n"
        "    # Component schemas by name, then inline schemas by `<operationId>:query|request|response`.\n"
    )
    entries: dict[str, str] = {}
    for name in components:
        entries[name] = ident(name) if name in ordered else expr(components[name], 1, None)
    for key, shape in model.op_shapes.items():
        entries[key] = expr(shape, 1, None)
    for key in sorted(entries):
        out += f"    {py_str(key)}: {entries[key]},\n"
    return out + "}\n"


# ---------------------------------------------------------------------------------------------
# types.py
# ---------------------------------------------------------------------------------------------

# Where this component schema is referenced, the type is `WebhookEvent | UnknownWebhookEvent`.
OPEN_EVENT_UNION = "WebhookEvent"

UNKNOWN_EVENT = '''

class UnknownWebhookEvent(TypedDict):
    """An event whose `type` this SDK version does not know: verification returns it as is."""

    id: str
    object: Literal["event"]
    type: str
    api_version: str
    livemode: bool
    created_at: datetime
    data: dict[str, Any]
'''


class TypeGen:
    def __init__(self, model: Model) -> None:
        self.model = model
        self.document = model.document
        self.blocks: list[str] = []
        self.names: set[str] = set()
        self.done: dict[tuple[str, str], str] = {}
        self.active: set[tuple[str, str]] = set()

    # -- names ---------------------------------------------------------------------------------
    def component_name(self, name: str, mode: str) -> str:
        if mode == "input" and name in self.model.input_refs and name in self.model.output_refs:
            if f"{name}Input" in self.document.schemas:
                raise GenError(f"{name}Input collides with a component schema")
            return f"{pascal(name)}Input"
        return pascal(name)

    def register(self, name: str, code: str) -> None:
        if name in self.names:
            raise GenError(f"the type name {name} is generated twice")
        self.names.add(name)
        self.blocks.append(code)

    # -- components ----------------------------------------------------------------------------
    def component(self, name: str, mode: str) -> str:
        key = (name, mode)
        if key in self.done:
            return self.done[key]
        if key in self.active:
            raise GenError(f"recursive schema {name}: types.py cannot express it")
        self.active.add(key)
        type_name = self.component_name(name, mode)
        schema = self.document.schemas[name]
        props, required, is_object = self.object_parts(schema)
        if is_object:
            self.emit_object(type_name, props, required, mode)
        else:
            alias = self.render(schema, mode, type_name, top=True)
            self.register(type_name, f"{type_name} = {alias}\n")
        self.active.discard(key)
        self.done[key] = type_name
        return type_name

    def object_parts(self, schema: Any) -> tuple[dict[str, Schema], set[str], bool]:
        """Properties and required keys of an object schema, `allOf` members merged in."""
        props: dict[str, Schema] = {}
        required: set[str] = set()
        is_object = False
        s = as_schema(schema)
        if s is None:
            return props, required, False
        for member in s.get("allOf", []):
            member_props, member_required, member_is_object = self.object_parts(
                self.document.deref(member)
            )
            props.update(member_props)
            required |= member_required
            is_object = is_object or member_is_object
        if "properties" in s:
            props.update(s["properties"])
            is_object = True
        required |= set(s.get("required", []))
        return props, required, is_object

    def emit_object(
        self, type_name: str, props: dict[str, Schema], required: set[str], mode: str
    ) -> None:
        fields: list[tuple[str, str]] = []
        for key, sub in props.items():
            rendered = self.render(sub, mode, f"{type_name}{pascal(key)}")
            fields.append((key, rendered if key in required else f"NotRequired[{rendered}]"))
        functional = any(not key.isidentifier() or keyword.iskeyword(key) for key, _ in fields)
        if functional:
            body = "".join(f"        {py_str(key)}: {annotation},\n" for key, annotation in fields)
            code = f"{type_name} = TypedDict(\n    {py_str(type_name)},\n    {{\n{body}    }},\n)\n"
        else:
            body = (
                "".join(f"    {key}: {annotation}\n" for key, annotation in fields) or "    pass\n"
            )
            code = f"class {type_name}(TypedDict):\n{body}"
        self.register(type_name, code)

    # -- type expressions ----------------------------------------------------------------------
    def render(self, schema: Any, mode: str, hint: str, top: bool = False) -> str:
        s = as_schema(schema)
        if s is None:
            return "Any"
        if "$ref" in s:
            name = ref_name(s["$ref"])
            rendered = self.component(name, mode)
            if name == OPEN_EVENT_UNION and not top:
                # A stored or delivered event may be of a type newer than this SDK: the same
                # open union as the return type of `webhooks.verify`.
                return f"{rendered} | UnknownWebhookEvent"
            return rendered
        types = types_of(s)
        nullable = "null" in types
        parts: list[str] = []
        props, required, is_object = self.object_parts(s)
        if "enum" in s:
            values: list[Any] = s["enum"]
            literals = [self.literal(v) for v in values if v is not None]
            if literals:
                parts.append(f"Literal[{', '.join(literals)}]")
            nullable = nullable or None in values
        elif "anyOf" in s or "oneOf" in s:
            members: list[Any] = s.get("anyOf") or s.get("oneOf") or []
            for i, member in enumerate(members):
                parts.append(self.render(member, mode, f"{hint}Variant{i + 1}"))
        elif is_object:
            self.emit_object(hint, props, required, mode)
            parts.append(hint)
        else:
            for t in (t for t in types if t != "null"):
                parts.append(self.scalar(t, s, mode, hint))
        if nullable:
            parts.append("None")
        unique = list(dict.fromkeys(parts))
        if not unique:
            return "Any"
        if len(unique) == 1:
            return unique[0]
        return f"Union[{', '.join(unique)}]" if top else " | ".join(unique)

    @staticmethod
    def literal(value: Any) -> str:
        if isinstance(value, bool | int | float | str):
            return repr(value) if not isinstance(value, str) else py_str(value)
        raise GenError(f"unsupported enum value {value!r}")

    def scalar(self, t: str, s: Schema, mode: str, hint: str) -> str:
        if t == "string":
            if s.get("format") == "date-time":
                return "datetime" if mode == "output" else "datetime | str"
            return "str"
        if t == "integer":
            return "int"
        if t == "number":
            return "float"
        if t == "boolean":
            return "bool"
        if t == "array":
            return f"list[{self.render(s.get('items'), mode, f'{hint}Item')}]"
        if t == "object":
            additional = s.get("additionalProperties")
            if isinstance(additional, dict) and additional:
                return f"dict[str, {self.render(additional, mode, f'{hint}Value')}]"
            return "dict[str, Any]"
        raise GenError(f"{hint}: unsupported type {t}")

    # -- operation parameters ------------------------------------------------------------------
    def params(self, op: Op) -> None:
        name = f"{pascal(op.python_name)}Params"
        if op.params_in == "body":
            body = op.body_schema
            if isinstance(body, dict) and "$ref" in body:
                target = self.component(ref_name(body["$ref"]), "input")
                self.register(name, f"{name} = {target}\n")
            else:
                props, required, is_object = self.object_parts(body)
                if not is_object:
                    raise GenError(f"{op.operation_id}: a request body that is not an object")
                self.emit_object(name, props, required, "input")
        elif op.params_in == "query":
            props = {str(p["name"]): p.get("schema", {}) for p in op.query_params}
            required = {str(p["name"]) for p in op.query_params if p.get("required")}
            self.emit_object(name, props, required, "input")


def emit_types(model: Model, pinned: dict[str, str]) -> str:
    gen = TypeGen(model)
    for name in sorted(model.output_refs):
        gen.component(name, "output")
    for name in sorted(model.input_refs):
        gen.component(name, "input")
    for op in model.operations:
        gen.params(op)
    # UnknownWebhookEvent comes first: the typed dicts that refer to it are evaluated at definition.
    body = (
        UNKNOWN_EVENT.strip("\n")
        + "\n\n\n"
        + "\n\n".join(block.rstrip("\n") + "\n" for block in gen.blocks)
    )

    typing_names = [
        n
        for n in ("Any", "Literal", "NotRequired", "TypedDict", "Union")
        if re.search(rf"\b{n}\b", body)
    ]
    imports = ""
    if re.search(r"\bdatetime\b", body):
        imports += "from datetime import datetime\n"
    imports += f"from typing import {', '.join(typing_names)}\n"
    docstring = '"""Typed dicts of the API: component schemas (wire names) and the parameters of each operation."""'
    return f"{header(pinned)}{docstring}\n\n{imports}\n\n{body}"


# ---------------------------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------------------------


def load_pinned() -> tuple[Document, dict[str, str]]:
    data = DOC_PATH.read_bytes()
    pinned: dict[str, str] = {}
    for line in PINNED_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            key, _, value = line.partition("=")
            pinned[key] = value
    digest = hashlib.sha256(data).hexdigest()
    if pinned.get("sha256") != digest:
        raise GenError(
            f"openapi/openapi.json does not match openapi/PINNED (sha256 {digest}, pinned "
            f"{pinned.get('sha256')}); re-pin it with scripts/pin_openapi.py"
        )
    if "tag" not in pinned:
        raise GenError("openapi/PINNED has no tag line")
    return Document(json.loads(data)), pinned


def generate() -> dict[Path, str]:
    document, pinned = load_pinned()
    model = build_model(document)
    return {
        OUT_DIR / "operations.py": emit_operations(model, pinned),
        OUT_DIR / "shapes.py": emit_shapes(model, pinned),
        OUT_DIR / "types.py": emit_types(model, pinned),
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="gen.py", description="Generate src/reatch/_generated/.")
    parser.add_argument(
        "--check", action="store_true", help="exit 1 if a generated file drifted; write nothing"
    )
    args = parser.parse_args(argv)
    try:
        outputs = generate()
    except GenError as err:
        print(f"gen.py: {err}", file=sys.stderr)
        return 1
    if args.check:
        drifted = [
            path
            for path, text in outputs.items()
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if drifted:
            names = ", ".join(str(path.relative_to(ROOT)) for path in drifted)
            print(
                f"gen.py: generated files drifted: {names}; run `python scripts/gen.py`",
                file=sys.stderr,
            )
            return 1
        return 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8")
    print(f"generated {len(outputs)} modules into {OUT_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
