#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 re@ch
"""Pins the OpenAPI document the SDK is generated from (scripts/gen.py reads it).

    python scripts/pin_openapi.py --from <path-or-release-tag> [--tag <tag>] [--out-dir <dir>]

--from a file path copies that file byte for byte (tag `unreleased` unless --tag is given).
--from a release tag (api-v1.<n>) downloads the `openapi.json` asset of that platform release with
`gh release download` (repository PLATFORM_REPO, authenticated by PLATFORM_READ_TOKEN when set).
Writes <out-dir>/openapi.json and <out-dir>/PINNED (`tag=...` and `sha256=...` lines).
Default out-dir: openapi/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, cast

DEFAULT_REPO = "ReachTechnologies-inside/reatch-platform"
RELEASE_TAG = re.compile(r"^api-v\d+\.\d+(\.\d+)?$")
ROOT = Path(__file__).resolve().parent.parent


def download(tag: str) -> bytes:
    repo = os.environ.get("PLATFORM_REPO") or DEFAULT_REPO
    env = dict(os.environ)
    token = os.environ.get("PLATFORM_READ_TOKEN")
    if token:
        env["GH_TOKEN"] = token
    with tempfile.TemporaryDirectory(prefix="reatch-pin-") as tmp:
        subprocess.run(
            [
                "gh",
                "release",
                "download",
                tag,
                "--repo",
                repo,
                "--pattern",
                "openapi.json",
                "--dir",
                tmp,
            ],
            check=True,
            env=env,
            stdin=subprocess.DEVNULL,
        )
        return (Path(tmp) / "openapi.json").read_bytes()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="pin_openapi.py", description="Pin the OpenAPI document.")
    parser.add_argument(
        "--from", dest="source", required=True, help="a file path or a release tag (api-v1.<n>)"
    )
    parser.add_argument("--tag", help="tag to record when --from is a file (default: unreleased)")
    parser.add_argument("--out-dir", help="output directory (default: openapi/)")
    args = parser.parse_args(argv)

    source: str = args.source
    if Path(source).is_file():
        data = Path(source).read_bytes()
        tag = args.tag or "unreleased"
    elif RELEASE_TAG.match(source):
        try:
            data = download(source)
        except (subprocess.CalledProcessError, FileNotFoundError, OSError) as err:
            print(f"could not download openapi.json of {source}: {err}", file=sys.stderr)
            return 1
        tag = args.tag or source
    else:
        print(f"--from {source}: no such file and not a release tag (api-v1.<n>)", file=sys.stderr)
        return 1

    try:
        doc = json.loads(data)
    except ValueError as err:
        print(f"--from {source}: not JSON ({err})", file=sys.stderr)
        return 1
    version: object = cast("dict[str, Any]", doc).get("openapi") if isinstance(doc, dict) else None
    if not isinstance(version, str) or not version.startswith("3.1"):
        print(f"--from {source}: not an OpenAPI 3.1 document (openapi: {version})", file=sys.stderr)
        return 1

    out_dir = Path(args.out_dir).resolve() if args.out_dir else ROOT / "openapi"
    out_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(data).hexdigest()
    (out_dir / "openapi.json").write_bytes(data)
    (out_dir / "PINNED").write_text(f"tag={tag}\nsha256={digest}\n", encoding="utf-8")
    print(f"pinned {tag} (sha256 {digest}) to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
