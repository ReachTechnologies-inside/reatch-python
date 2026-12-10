# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Type-check the python examples of README.md against the installed `reatch` package.

Every fenced `python` block becomes its own module in a temporary directory and is checked with
`mypy --strict` and `pyright` (strict), for Python 3.11, the oldest supported version. Each block
stands alone: it has its own imports. Django is replaced by stub declarations of the few names
the examples use (written next to them), so the result is the same with or without Django
installed (the checks job of CI installs none). Errors are reported at their README line.

Exits 1 when a checker reports an error or the README has no python block.

    python scripts/check_readme.py [README]     default: README.md of the repository
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FENCE = re.compile(r"^```python\s*$")
EXAMPLE = re.compile(r"(?:[^\s:]*/)?example_(\d+)\.py(?::(\d+))?")

# The Django names the examples use, as Django defines them (`HttpRequest.headers` is a
# case-insensitive mapping of str to str).
DJANGO_STUBS = {
    "django/__init__.pyi": "",
    "django/http/__init__.pyi": """\
from collections.abc import Mapping

class HttpRequest:
    body: bytes
    headers: Mapping[str, str]

class HttpResponse:
    status_code: int
    def __init__(
        self, content: str | bytes = ..., content_type: str | None = ..., status: int | None = ...
    ) -> None: ...
""",
    "django/views/__init__.pyi": "",
    "django/views/decorators/__init__.pyi": "",
    "django/views/decorators/csrf.pyi": """\
from collections.abc import Callable
from typing import Any, TypeVar

_F = TypeVar("_F", bound=Callable[..., Any])

def csrf_exempt(view_func: _F) -> _F: ...
""",
    "django/core/__init__.pyi": "",
    "django/core/mail/__init__.pyi": """\
from collections.abc import Sequence

def send_mail(
    subject: str,
    message: str,
    from_email: str | None,
    recipient_list: Sequence[str],
    *,
    fail_silently: bool = ...,
    html_message: str | None = ...,
) -> int: ...
""",
}


def examples(readme: Path) -> list[tuple[int, str]]:
    """(README line of the first code line, code) of every fenced python block."""
    blocks: list[tuple[int, str]] = []
    lines = readme.read_text(encoding="utf-8").splitlines()
    index = 0
    while index < len(lines):
        if FENCE.match(lines[index]):
            start = index + 1
            end = start
            while end < len(lines) and lines[end].strip() != "```":
                end += 1
            blocks.append((start + 1, "\n".join(lines[start:end]) + "\n"))
            index = end
        index += 1
    return blocks


def _run(name: str, command: list[str], cwd: Path, starts: list[int], readme: str) -> bool:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)

    def to_readme(match: re.Match[str]) -> str:
        start = starts[int(match.group(1)) - 1]
        line = match.group(2)
        return f"{readme}:{start + int(line) - 1 if line else start}"

    output = EXAMPLE.sub(to_readme, (result.stdout + result.stderr).strip())
    print(f"{name}: {'ok' if result.returncode == 0 else 'FAILED'}")
    if result.returncode != 0:
        print(output)
    return result.returncode == 0


def main(argv: list[str]) -> int:
    readme = Path(argv[0]) if argv else ROOT / "README.md"
    blocks = examples(readme)
    if not blocks:
        print(f"{readme.name} has no python example.")
        return 1
    with tempfile.TemporaryDirectory(prefix="reatch-readme-") as tmp:
        work = Path(tmp)
        files: list[str] = []
        for number, (_, code) in enumerate(blocks, start=1):
            name = f"example_{number:02d}.py"
            (work / name).write_text(code, encoding="utf-8")
            files.append(name)
        for relative, content in DJANGO_STUBS.items():
            stub = work / relative
            stub.parent.mkdir(parents=True, exist_ok=True)
            stub.write_text(content, encoding="utf-8")
        (work / "mypy.ini").write_text(
            "[mypy]\nstrict = True\npython_version = 3.11\n", encoding="utf-8"
        )
        (work / "pyrightconfig.json").write_text(
            json.dumps({"include": files, "typeCheckingMode": "strict", "pythonVersion": "3.11"}),
            encoding="utf-8",
        )
        starts = [start for start, _ in blocks]
        mypy = [sys.executable, "-m", "mypy", "--config-file", "mypy.ini", "--cache-dir"]
        mypy += [str(work / ".mypy_cache"), *files]
        pyright = [sys.executable, "-m", "pyright", "--pythonpath", sys.executable, "-p", "."]
        mypy_ok = _run("mypy", mypy, work, starts, readme.name)
        pyright_ok = _run("pyright", pyright, work, starts, readme.name)
    if not (mypy_ok and pyright_ok):
        return 1
    print(f"{readme.name}: {len(blocks)} python examples typecheck (mypy, pyright: strict).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
