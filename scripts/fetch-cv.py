#!/usr/bin/env python3
"""Replace data/cv/ (the CV's versions) with a set from a URL or a folder.

Usage:
  scripts/fetch-cv.py <URL>            a published set, e.g. what publish-cv.py printed
  scripts/fetch-cv.py --from <folder>  a set on disk

Takes every file docs/cv-for-this-site.md names, and checks each (as the build does) before
anything in data/cv/ changes. The build reads data/cv/ only: rebuild after fetching.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from build import CV_FILES, cv_file_problem

DEST = ROOT / "data" / "cv"


def fetch(get, dest: Path = DEST) -> None:
    """Fetch the set through get(name) -> bytes into dest, replacing what's there."""
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "cv"
        staged.mkdir()
        for name in CV_FILES:
            data = get(name)
            if problem := cv_file_problem(name, data):
                raise SystemExit(f"fetch-cv: {name}: {problem}")
            (staged / name).write_bytes(data)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(staged, dest)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("url", nargs="?", help="the published set's URL")
    src.add_argument("--from", dest="folder", type=Path, help="a set on disk")
    args = ap.parse_args(argv)
    if args.folder:
        def get(name: str) -> bytes:
            return (args.folder / name).read_bytes()
    else:
        base = args.url.rstrip("/") + "/"

        def get(name: str) -> bytes:
            with urllib.request.urlopen(base + name, timeout=60) as r:
                return r.read()
    try:
        fetch(get)
    except OSError as e:
        print(f"fetch-cv: {e}", file=sys.stderr)
        return 1
    print(f"data/cv/: {len(CV_FILES)} files; now rebuild (make build)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
