# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Derive the sync code from the async source: `src/reatch/_async/` → `src/reatch/_sync/` and
`tests/_async/` → `tests/_sync/`.

Every `.py` file of the two `_async` trees is rewritten into its `_sync` twin, except the
hand-written `_transport.py` and `_pagination.py`. The rewrite is a fixed list of whole-token
replacements; `@pytest.mark.anyio` lines are dropped; the derived file carries a header line after
the licence lines. Files are never deleted.

    python scripts/unasync.py           write the derived files
    python scripts/unasync.py --check   exit 1 if a derived file is missing or differs from the
                                        rewrite of its source, or if a `_sync` file carries the
                                        header but has no `_async` source
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREES = (
    (ROOT / "src" / "reatch" / "_async", ROOT / "src" / "reatch" / "_sync"),
    (ROOT / "tests" / "_async", ROOT / "tests" / "_sync"),
)
HAND_WRITTEN = frozenset({"_transport.py", "_pagination.py"})
HEADER = "# Generated from _async by scripts/unasync.py. Do not edit."
LICENCE = "# SPDX-License-Identifier: MIT\n# Copyright (c) 2026 re@ch\n"
DROPPED_LINE = "@pytest.mark.anyio"

# In this order. Each source is matched as a whole token (a word boundary at each end that is a
# word character).
_REPLACEMENTS = (
    ("AsyncPager", "Page"),
    ("AsyncPage", "Page"),
    ("async def", "def"),
    ("async with", "with"),
    ("async for", "for"),
    ("await ", ""),
    ("__aenter__", "__enter__"),
    ("__aexit__", "__exit__"),
    ("__aiter__", "__iter__"),
    ("__anext__", "__next__"),
    ("StopAsyncIteration", "StopIteration"),
    ("AsyncIterator", "Iterator"),
    ("AsyncIterable", "Iterable"),
    ("aclose", "close"),
    ("asyncio.sleep", "time.sleep"),
    ("import asyncio", "import time"),
    ("_async", "_sync"),
)
_ASYNC_NAME = re.compile(r"\bAsync([A-Z]\w*)")


def _token(text: str) -> re.Pattern[str]:
    start = r"\b" if re.match(r"\w", text) else ""
    end = r"\b" if re.search(r"\w$", text) else ""
    return re.compile(start + re.escape(text) + end)


_RULES = tuple((_token(source), target) for source, target in _REPLACEMENTS)


def rewrite(text: str) -> str:
    """The sync form of async source `text` (without the header)."""
    lines = text.splitlines(keepends=True)
    text = "".join(line for line in lines if line.strip() != DROPPED_LINE)
    for pattern, target in _RULES:
        text = pattern.sub(target, text)
    return _ASYNC_NAME.sub(r"\1", text)


def derive(text: str) -> str:
    """The derived file: the rewrite with the header line after the licence lines."""
    body = rewrite(text)
    if body.startswith(LICENCE):
        return LICENCE + HEADER + "\n" + body[len(LICENCE) :]
    return HEADER + "\n" + body


def _is_derived(path: Path) -> bool:
    with path.open(encoding="utf-8") as file:
        head = [file.readline() for _ in range(3)]
    return HEADER + "\n" in head


def _plan() -> dict[Path, str]:
    """Every derived file and its expected content."""
    outputs: dict[Path, str] = {}
    for source_dir, target_dir in TREES:
        for source in sorted(source_dir.rglob("*.py")):
            if source.name in HAND_WRITTEN or "__pycache__" in source.parts:
                continue
            target = target_dir / source.relative_to(source_dir)
            outputs[target] = derive(source.read_text(encoding="utf-8"))
    return outputs


def _orphans(outputs: dict[Path, str]) -> list[Path]:
    return [
        path
        for _, target_dir in TREES
        if target_dir.is_dir()
        for path in sorted(target_dir.rglob("*.py"))
        if path not in outputs and "__pycache__" not in path.parts and _is_derived(path)
    ]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="unasync.py", description="Derive the sync code.")
    parser.add_argument("--check", action="store_true", help="fail on drift, write nothing")
    args = parser.parse_args(argv)
    outputs = _plan()

    if args.check:
        drifted = [
            path
            for path, content in outputs.items()
            if not path.is_file() or path.read_text(encoding="utf-8") != content
        ]
        orphans = _orphans(outputs)
        for path in drifted:
            print(
                f"drift: {path.relative_to(ROOT)} differs from its _async source", file=sys.stderr
            )
        for path in orphans:
            print(f"orphan: {path.relative_to(ROOT)} has no _async source", file=sys.stderr)
        if drifted or orphans:
            print("run `python scripts/unasync.py` (and delete orphans)", file=sys.stderr)
            return 1
        print(f"{len(outputs)} derived files up to date")
        return 0

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
    for path in _orphans(outputs):
        print(f"orphan: {path.relative_to(ROOT)} has no _async source", file=sys.stderr)
    print(f"derived {len(outputs)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
