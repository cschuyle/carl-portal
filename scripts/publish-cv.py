#!/usr/bin/env python3
"""Publish a CV set (the files docs/cv-for-this-site.md names) from a folder to S3.

Usage:
  scripts/publish-cv.py <folder> --bucket B [--prefix cv] [--profile P]

Uploads to s3://<bucket>/<prefix>/<version>/, the version a digest of the files (the same set is
the same version; a changed one, a new URL), and prints the URL to fetch it from
(make fetch-cv URL=...). Files under a version never change, so they're cached for a year. The
bucket must allow public read of <prefix>/*. Needs boto3 (make publish-cv brings it).
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from build import CV_FILES, cv_file_problem

TYPES = {".html": "text/html; charset=utf-8", ".pdf": "application/pdf"}
CACHE = "public, max-age=31536000, immutable"


def read_set(folder: Path) -> dict[str, bytes]:
    """The set's files, checked as the build checks them."""
    files, problems = {}, []
    for name in CV_FILES:
        f = folder / name
        files[name] = f.read_bytes() if f.is_file() else b""
        if problem := (cv_file_problem(name, files[name]) if f.is_file() else "missing"):
            problems.append(f"{name}: {problem}")
    if problems:
        raise SystemExit("publish-cv: " + "; ".join(problems))
    return files


def version(files: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode() + b"\0" + hashlib.sha256(files[name]).digest())
    return h.hexdigest()[:12]


def upload(files: dict[str, bytes], bucket: str, prefix: str, client) -> str:
    """Upload the set; its key prefix (<prefix>/<version>)."""
    base = f"{prefix.strip('/')}/{version(files)}".lstrip("/")
    for i, (name, data) in enumerate(files.items(), 1):
        print(f"\r{i}/{len(files)} uploaded", end="", file=sys.stderr)
        client.put_object(Bucket=bucket, Key=f"{base}/{name}", Body=data,
                          ContentType=TYPES[Path(name).suffix], CacheControl=CACHE)
    print(file=sys.stderr)
    return base


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--prefix", default="cv", help="default: %(default)s")
    ap.add_argument("--profile", help="the AWS profile (default: boto3's: $AWS_PROFILE, ...)")
    args = ap.parse_args(argv)
    files = read_set(args.folder)
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        client = boto3.Session(profile_name=args.profile).client("s3")
        base = upload(files, args.bucket, args.prefix, client)
    except (BotoCoreError, ClientError) as e:
        print(f"publish-cv: S3: {e}", file=sys.stderr)
        return 1
    print(f"https://{args.bucket}.s3.{client.meta.region_name}.amazonaws.com/{base}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
