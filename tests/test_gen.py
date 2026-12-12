# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The generator (scripts/gen.py) and what it produced from the pinned API document."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import typing
from datetime import datetime
from pathlib import Path

import pytest

from reatch._generated import types as generated_types
from reatch._generated.operations import OPERATIONS
from reatch._generated.shapes import SHAPES, ArrayShape, DateShape, MapShape, ObjectShape

ROOT = Path(__file__).resolve().parent.parent


def _copy_repo(tmp_path: Path) -> Path:
    for name in ("scripts", "openapi"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(
        ROOT / "src", tmp_path / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info")
    )
    return tmp_path


def _gen(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(root / "scripts" / "gen.py"), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_refuses_sha_mismatch(tmp_path: Path) -> None:
    root = _copy_repo(tmp_path)
    document = root / "openapi" / "openapi.json"
    data = bytearray(document.read_bytes())
    data[-2] = ord(" ") if data[-2] != ord(" ") else ord("\n")
    document.write_bytes(bytes(data))
    result = _gen(root)
    assert result.returncode == 1
    assert "PINNED" in result.stderr


def test_operations_cover_54() -> None:
    assert len(OPERATIONS) == 54
    download = OPERATIONS["privacy.exports.download"]
    assert download.response == "bytes"
    assert all(op.operation_id != "downloadAttachment" for op in OPERATIONS.values())
    assert all(key == op.python_name for key, op in OPERATIONS.items())


def test_python_names() -> None:
    assert OPERATIONS["domains.dns_setup.cloudflare"].sdk_method == "domains.dnsSetup.cloudflare"
    assert "webhooks.rotate_secret" in OPERATIONS
    assert OPERATIONS["api_keys.create"].sdk_method == "apiKeys.create"


def test_operation_fields() -> None:
    get = OPERATIONS["emails.get"]
    assert (get.method, get.path, get.path_params) == ("GET", "/emails/{id}", ("id",))
    assert get.params_in == "none"
    assert OPERATIONS["emails.send"].params_in == "body"
    assert OPERATIONS["emails.list"].params_in == "query"
    assert OPERATIONS["emails.cancel"].response == "json"
    attempts = OPERATIONS["webhooks.deliveries.attempts.list"]
    assert attempts.path_params == ("id", "delivery_id")


def test_unpaged_lists() -> None:
    for name in (
        "batch.send",
        "emails.attachments.list",
        "suppressions.add",
        "suppressions.remove",
    ):
        assert OPERATIONS[name].paged is False, name
    assert OPERATIONS["emails.list"].paged is True


def _shape(shape_id: str | None) -> ObjectShape:
    assert shape_id is not None
    shape = SHAPES[shape_id]
    assert isinstance(shape, ObjectShape)
    return shape


def test_shapes_dates_and_maps() -> None:
    props = _shape(OPERATIONS["emails.get"].response_shape).props
    assert isinstance(props["created_at"], DateShape)
    assert isinstance(props["tags"], MapShape)
    assert "id" not in props
    recipients = _shape(OPERATIONS["emails.recipients.list"].response_shape).props["data"]
    assert isinstance(recipients, ArrayShape)


def test_shapes_omit_plain_subtrees() -> None:
    # Neither a date-time nor a map anywhere in these: no shape.
    for name in (
        "api_keys.delete",
        "emails.attachments.list",
        "webhooks.rotate_secret",
        "emails.get",
    ):
        shape_id = OPERATIONS[name].response_shape
        assert (shape_id is None) == (name != "emails.get"), name
    assert "ApiKeyDeleted" not in SHAPES
    assert OPERATIONS["emails.list"].request_shape == "listEmails:query"
    query = _shape("listEmails:query")
    assert isinstance(query.props["tag"], MapShape)


def test_union_merges_props() -> None:
    event = _shape("WebhookEvent")
    assert isinstance(event.props["created_at"], DateShape)
    data = event.props["data"]
    assert isinstance(data, ObjectShape)
    assert isinstance(data.props["tags"], MapShape)


def test_types_from_key() -> None:
    params = generated_types.EmailsSendParams
    assert {"from", "to", "subject"} <= params.__required_keys__
    assert "scheduled_at" in params.__optional_keys__
    hints = typing.get_type_hints(params)
    assert hints["scheduled_at"] == datetime | str | None


def test_response_types_use_datetime() -> None:
    assert typing.get_type_hints(generated_types.Email)["created_at"] is datetime


def _load_gen() -> typing.Any:
    spec = importlib.util.spec_from_file_location("reatch_gen", ROOT / "scripts" / "gen.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["reatch_gen"] = module
    spec.loader.exec_module(module)
    return module


def test_schema_in_both_directions_gets_input_variant() -> None:
    """A schema in a request and a response is `<Name>` and `<Name>Input` (datetime | str)."""
    gen = _load_gen()
    thing = {
        "type": "object",
        "required": ["at", "from"],
        "properties": {
            "at": {"type": "string", "format": "date-time"},
            "from": {"type": ["string", "null"]},
            "meta": {"type": "object", "additionalProperties": {"type": "string"}},
            "kind": {"enum": ["a", "b"], "type": "string"},
        },
    }
    document = gen.Document(
        {
            "openapi": "3.1.0",
            "paths": {
                "/things": {
                    "post": {
                        "operationId": "createThing",
                        "x-reatch-sdk-method": "things.create",
                        "x-reatch-phase": 1,
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Thing"}
                                }
                            }
                        },
                        "responses": {
                            "201": {
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/Thing"}
                                    }
                                }
                            }
                        },
                    }
                }
            },
            "components": {"schemas": {"Thing": thing}},
        }
    )
    pinned = {"tag": "t", "sha256": "0"}
    namespace: dict[str, typing.Any] = {}
    exec(gen.emit_types(gen.build_model(document), pinned), namespace)
    assert typing.get_type_hints(namespace["Thing"])["at"] is datetime
    assert typing.get_type_hints(namespace["ThingInput"])["at"] == datetime | str
    assert namespace["ThingsCreateParams"] is namespace["ThingInput"]
    assert namespace["ThingInput"].__required_keys__ == {"at", "from"}
    assert namespace["ThingInput"].__optional_keys__ == {"meta", "kind"}


def test_event_union_has_17() -> None:
    members = typing.get_args(generated_types.WebhookEvent)
    assert len(members) == 17
    assert all(typing.is_typeddict(member) for member in members)
    assert generated_types.UnknownWebhookEvent.__required_keys__ == {
        "id",
        "object",
        "type",
        "api_version",
        "livemode",
        "created_at",
        "data",
    }


def test_check_passes_on_clean_tree() -> None:
    result = _gen(ROOT, "--check")
    assert result.returncode == 0, result.stderr


def test_check_detects_drift(tmp_path: Path) -> None:
    root = _copy_repo(tmp_path)
    target = root / "src" / "reatch" / "_generated" / "operations.py"
    target.write_text(target.read_text(encoding="utf-8") + "# drift\n", encoding="utf-8")
    before = target.read_text(encoding="utf-8")
    result = _gen(root, "--check")
    assert result.returncode == 1
    assert "operations.py" in result.stderr
    assert target.read_text(encoding="utf-8") == before  # --check never writes


def test_generation_is_idempotent(tmp_path: Path) -> None:
    root = _copy_repo(tmp_path)
    assert _gen(root).returncode == 0
    assert _gen(root, "--check").returncode == 0
    for name in ("operations", "shapes", "types"):
        assert (root / "src/reatch/_generated" / f"{name}.py").read_text(encoding="utf-8") == (
            ROOT / "src/reatch/_generated" / f"{name}.py"
        ).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["operations", "shapes", "types"])
def test_generated_files_start_with_licence_header(name: str) -> None:
    text = (ROOT / "src/reatch/_generated" / f"{name}.py").read_text(encoding="utf-8")
    assert text.startswith("# SPDX-License-Identifier: MIT\n# Copyright (c) 2026 re@ch\n")
