# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Check what the built distributions ship.

- the wheel holds `reatch/**` (every file of `src/reatch`, `py.typed` included) and
  `reatch-<version>.dist-info/**` with the licence, nothing else (no tests, scripts, conformance
  harness or API document);
- the sdist holds `reatch-<version>/` with `src/reatch/**`, `README.md`, `LICENSE`,
  `pyproject.toml` and `PKG-INFO`, plus the `.gitignore` hatchling always adds.

The version is the one of `src/reatch/_version.py`. Exits 1 and lists every extra or missing
file; exits 2 on a usage error.

    python scripts/check_dist.py dist/*
"""

from __future__ import annotations

import re
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "reatch"
SDIST_TOP_LEVEL = frozenset({"README.md", "LICENSE", "pyproject.toml", "PKG-INFO", ".gitignore"})


def version() -> str:
    text = (PACKAGE / "_version.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"', text, re.MULTILINE)
    if match is None:
        raise SystemExit("check_dist: no __version__ in src/reatch/_version.py")
    return match.group(1)


def package_files() -> set[str]:
    """The files of `src/reatch`, relative to `src` (`reatch/__init__.py`, ...)."""
    return {
        path.relative_to(PACKAGE.parent).as_posix()
        for path in PACKAGE.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }


def check_wheel(path: Path, ver: str) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        names = {name for name in archive.namelist() if not name.endswith("/")}
    dist_info = f"reatch-{ver}.dist-info/"
    expected = package_files()
    problems = [
        f"{path.name}: extra {name}"
        for name in sorted(names)
        if name not in expected and not name.startswith(dist_info)
    ]
    required = expected | {f"{dist_info}METADATA", f"{dist_info}licenses/LICENSE"}
    problems += [f"{path.name}: missing {name}" for name in sorted(required - names)]
    return problems


def check_sdist(path: Path, ver: str) -> list[str]:
    top = f"reatch-{ver}/"
    with tarfile.open(path) as archive:
        members = archive.getmembers()
    names = {member.name for member in members if not member.isdir()}
    expected = {f"{top}src/{name}" for name in package_files()}
    expected_top = {f"{top}{name}" for name in SDIST_TOP_LEVEL}
    problems = [f"{path.name}: extra {name}" for name in sorted(names - expected - expected_top)]
    problems += [
        f"{path.name}: {member.name} is not a regular file"
        for member in members
        if not member.isdir() and not member.isfile()
    ]
    required = expected | (expected_top - {f"{top}.gitignore"})
    problems += [f"{path.name}: missing {name}" for name in sorted(required - names)]
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python scripts/check_dist.py DIST [DIST ...]", file=sys.stderr)
        return 2
    ver = version()
    problems: list[str] = []
    for arg in argv:
        path = Path(arg)
        if path.name.endswith(".whl"):
            problems += check_wheel(path, ver)
        elif path.name.endswith(".tar.gz"):
            problems += check_sdist(path, ver)
        else:
            print(f"check_dist: {arg} is neither a wheel nor an sdist", file=sys.stderr)
            return 2
    for problem in problems:
        print(problem)
    if not problems:
        print(f"{len(argv)} distributions of reatch {ver}: contents as expected.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
