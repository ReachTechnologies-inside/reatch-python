# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""The sync derivation (scripts/unasync.py): its rewrite rules and its drift check."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parent.parent
HEADER = "# Generated from _async by scripts/unasync.py. Do not edit."
LICENCE = "# SPDX-License-Identifier: MIT\n# Copyright (c) 2026 re@ch\n"


def _load_unasync() -> ModuleType:
    spec = importlib.util.spec_from_file_location("reatch_unasync", ROOT / "scripts" / "unasync.py")
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["reatch_unasync"] = module
    spec.loader.exec_module(module)
    return module


def _copy_tree(tmp_path: Path) -> Path:
    ignore = shutil.ignore_patterns("__pycache__")
    for name in ("scripts", "src/reatch/_async", "src/reatch/_sync", "tests/_async", "tests/_sync"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=ignore)
    return tmp_path


def _unasync(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(root / "scripts" / "unasync.py"), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _snapshot(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): path.read_text(encoding="utf-8")
        for base in ("src/reatch/_sync", "tests/_sync")
        for path in sorted((root / base).rglob("*.py"))
    }


@pytest.mark.parametrize(
    ("source", "derived"),
    [
        ("class AsyncPager(Generic[T]): ...", "class Page(Generic[T]): ..."),
        ("page: AsyncPage[T]", "page: Page[T]"),
        ("async def f(self) -> None:", "def f(self) -> None:"),
        ("async with client:", "with client:"),
        ("async for item in pager:", "for item in pager:"),
        ("x = await call()", "x = call()"),
        ("async def __aenter__(self)", "def __enter__(self)"),
        ("async def __aexit__(self)", "def __exit__(self)"),
        ("def __aiter__(self)", "def __iter__(self)"),
        ("async def __anext__(self)", "def __next__(self)"),
        ("raise StopAsyncIteration", "raise StopIteration"),
        (
            "from collections.abc import AsyncIterable, AsyncIterator",
            "from collections.abc import Iterable, Iterator",
        ),
        ("await self._http.aclose()", "self._http.close()"),
        ("await asyncio.sleep(seconds)", "time.sleep(seconds)"),
        ("import asyncio", "import time"),
        ("from reatch._async._core import request", "from reatch._sync._core import request"),
        ("http = httpx.AsyncClient()", "http = httpx.Client()"),
        ("class AsyncEmailsResource:", "class EmailsResource:"),
        # Whole tokens only.
        (
            "test_async_only, Asyncio, aclosed, my_async, awaited",
            "test_async_only, Asyncio, aclosed, my_async, awaited",
        ),
    ],
)
def test_rewrite_rules(source: str, derived: str) -> None:
    assert _load_unasync().rewrite(source + "\n") == derived + "\n"


def test_anyio_marks_dropped() -> None:
    source = "@pytest.mark.anyio\nasync def test_x() -> None:\n    @pytest.mark.anyio\n    pass\n"
    assert _load_unasync().rewrite(source) == "def test_x() -> None:\n    pass\n"


def test_header_after_licence() -> None:
    derived = _load_unasync().derive(LICENCE + '"""Doc."""\n')
    assert derived == LICENCE + HEADER + '\n"""Doc."""\n'


def test_check_passes_on_tree() -> None:
    result = _unasync(ROOT, "--check")
    assert result.returncode == 0, result.stderr


def test_check_fails_after_editing_derived_file(tmp_path: Path) -> None:
    root = _copy_tree(tmp_path)
    target = root / "src" / "reatch" / "_sync" / "_core.py"
    target.write_text(target.read_text(encoding="utf-8") + "# drift\n", encoding="utf-8")
    before = _snapshot(root)
    result = _unasync(root, "--check")
    assert result.returncode == 1
    assert "src/reatch/_sync/_core.py" in result.stderr
    assert _snapshot(root) == before  # --check never writes


def test_check_fails_on_missing_derived_file(tmp_path: Path) -> None:
    root = _copy_tree(tmp_path)
    (root / "tests" / "_sync" / "test_core.py").unlink()
    result = _unasync(root, "--check")
    assert result.returncode == 1
    assert "tests/_sync/test_core.py" in result.stderr


def test_check_fails_on_orphan_derived_file(tmp_path: Path) -> None:
    root = _copy_tree(tmp_path)
    orphan = root / "src" / "reatch" / "_sync" / "_gone.py"
    orphan.write_text(LICENCE + HEADER + "\n", encoding="utf-8")
    result = _unasync(root, "--check")
    assert result.returncode == 1
    assert "src/reatch/_sync/_gone.py" in result.stderr


def test_write_restores_derived_files_and_keeps_hand_written_ones(tmp_path: Path) -> None:
    root = _copy_tree(tmp_path)
    expected = _snapshot(root)
    (root / "src" / "reatch" / "_sync" / "_client.py").write_text("# stale\n", encoding="utf-8")
    (root / "tests" / "_sync" / "test_pagination.py").unlink()
    result = _unasync(root)
    assert result.returncode == 0, result.stderr
    assert _snapshot(root) == expected
    for hand_written in (
        "src/reatch/_sync/_transport.py",
        "src/reatch/_sync/_pagination.py",
        "tests/_sync/test_sync_only.py",
    ):
        assert HEADER not in (root / hand_written).read_text(encoding="utf-8")
    assert _unasync(root, "--check").returncode == 0
