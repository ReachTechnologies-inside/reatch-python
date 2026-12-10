# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""What ships: the sdist and wheel contents (scripts/check_dist.py), the README examples
(scripts/check_readme.py) and the version marker release-please bumps."""

from __future__ import annotations

import io
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = ROOT / "src" / "reatch" / "_version.py"


def _script(name: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / name), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _version() -> str:
    namespace: dict[str, object] = {}
    exec(VERSION_FILE.read_text(encoding="utf-8"), namespace)
    version = namespace["__version__"]
    assert isinstance(version, str)
    return version


def test_dist_contents(tmp_path: Path) -> None:
    # --no-isolation: the pinned hatchling of requirements-dev.txt, no download.
    build = subprocess.run(
        [sys.executable, "-m", "build", "--no-isolation", "--outdir", str(tmp_path), str(ROOT)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert build.returncode == 0, build.stdout + build.stderr
    dists = sorted(tmp_path.iterdir())
    assert [path.name for path in dists] == [
        f"reatch-{_version()}-py3-none-any.whl",
        f"reatch-{_version()}.tar.gz",
    ]
    result = _script("check_dist.py", *map(str, dists))
    assert result.returncode == 0, result.stdout + result.stderr


def test_check_dist_lists_extras(tmp_path: Path) -> None:
    version = _version()
    wheel = tmp_path / f"reatch-{version}-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for path in sorted((ROOT / "src" / "reatch").rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                name = path.relative_to(ROOT / "src").as_posix()
                archive.writestr(name, path.read_bytes())
        archive.writestr(f"reatch-{version}.dist-info/METADATA", "Name: reatch\n")
        archive.writestr(f"reatch-{version}.dist-info/licenses/LICENSE", "MIT\n")
        archive.writestr("tests/test_x.py", "")
        archive.writestr("reatch/conformance/harness.py", "")
    sdist = tmp_path / f"reatch-{version}.tar.gz"
    with tarfile.open(sdist, "w:gz") as archive:
        for name in ("PKG-INFO", "README.md", "LICENSE", "pyproject.toml", "src/reatch/py.typed"):
            _add(archive, f"reatch-{version}/{name}")
        _add(archive, f"reatch-{version}/openapi/openapi.json")

    result = _script("check_dist.py", str(wheel), str(sdist))

    assert result.returncode == 1
    assert "tests/test_x.py" in result.stdout
    assert "reatch/conformance/harness.py" in result.stdout
    assert f"reatch-{version}/openapi/openapi.json" in result.stdout
    assert "README.md" not in result.stdout


def _add(archive: tarfile.TarFile, name: str) -> None:
    info = tarfile.TarInfo(name)
    info.size = 0
    archive.addfile(info, io.BytesIO(b""))


def test_readme_examples_typecheck() -> None:
    result = _script("check_readme.py")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "python examples" in result.stdout


def test_check_readme_reports_a_wrong_example(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        '# x\n\n```python\nimport reatch\n\nreatch.Emails.send({"to": 1})\n```\n',
        encoding="utf-8",
    )
    result = _script("check_readme.py", str(readme))
    assert result.returncode == 1
    assert "mypy" in result.stdout
    assert "pyright" in result.stdout


def test_release_please_marks_the_version() -> None:
    # release-please (release.yml) bumps the line that carries this marker; pyproject.toml reads
    # the version from this file (dynamic), so it needs no bump of its own.
    lines = VERSION_FILE.read_text(encoding="utf-8").splitlines()
    marked = [line for line in lines if line.endswith("# x-release-please-version")]
    assert marked == [f'__version__ = "{_version()}"  # x-release-please-version']
