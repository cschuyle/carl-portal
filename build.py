"""Build the static site from content/, data/, templates/ and static/ into public/.

Usage:
  uv run build.py            build into public/
  uv run build.py --check    exit 1 if public/ differs from a fresh build
  uv run build.py --release  build, but fail on DRAFT / TODO content
"""

from __future__ import annotations

import argparse
import datetime as dt
import filecmp
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"
OUT = ROOT / "public"

FULL_MARK = re.compile(r"\[\[full:\s?(.*?)\]\]", re.DOTALL)
TODO_MARK = re.compile(r"\bTODO\b")


class BuildError(Exception):
    pass


# --- Markdown -----------------------------------------------------------------

def md_block(text: str) -> Markup:
    return Markup(markdown.markdown(text, extensions=["extra", "smarty"]))


def md_inline(text: str) -> Markup:
    html = markdown.markdown(text, extensions=["extra", "smarty"]).strip()
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[3:-4]
    return Markup(html)


def full_marks(text: str, view: str) -> str:
    """Resolve [[full: ...]] inline markers for the given view."""
    if view == "full":
        return FULL_MARK.sub(r'<span class="detail">\1</span>', text)
    return FULL_MARK.sub("", text)


def split_front_matter(text: str) -> tuple[dict, str]:
    if text.startswith("---\n"):
        end = text.index("\n---\n", 4)
        return yaml.safe_load(text[4:end]) or {}, text[end + 5 :]
    return {}, text


# --- Data normalisation and validation ----------------------------------------

def as_item(x) -> dict:
    """A string or {text, detail, facets} -> dict."""
    if isinstance(x, str):
        return {"text": x, "detail": False, "facets": []}
    if not isinstance(x, dict) or "text" not in x:
        raise BuildError(f"expected text or {{text: ...}}, got {x!r}")
    return {"detail": False, "facets": [], **x}


def normalise_cv(cv: dict) -> dict:
    for key in ("title", "email", "roles", "education"):
        if key not in cv:
            raise BuildError(f"cv.yaml: missing '{key}'")
    cv["about"] = [as_item(a) for a in cv.get("about", [])]
    cv["projects"] = [as_item(p) for p in cv.get("projects", [])]
    cv["fun_facts"] = [as_item(f) for f in cv.get("fun_facts", [])]
    cv["languages"] = [as_item(x) for x in cv.get("languages", [])]
    cv["certifications"] = [as_item(x) for x in cv.get("certifications", [])]
    for g in cv.setdefault("skills", []):
        g.setdefault("facets", [])
    cv.setdefault("opt_in_facets", [])
    for d in cv.setdefault("directions", []):
        d.setdefault("facets", [])
    for role in cv["roles"]:
        for key in ("org", "title", "dates"):
            if key not in role:
                raise BuildError(f"cv.yaml: role {role.get('org', '?')!r} missing '{key}'")
        for key, default in (("detail", False), ("facets", []), ("note", None),
                             ("location", None)):
            role.setdefault(key, default)
        blocks = []
        for b in role.get("blocks", []):
            if isinstance(b, dict) and "bullets" in b:
                blocks.append({"bullets": [as_item(x) for x in b["bullets"]],
                               "detail": b.get("detail", False),
                               "facets": b.get("facets", [])})
            else:
                blocks.append(as_item(b))
        role["blocks"] = blocks
    return cv


def used_facets(cv: dict) -> list[tuple[str, str]]:
    """(where, facet) pairs for every facet referenced in the CV."""
    out = []
    for i, a in enumerate(cv["about"]):
        out += [(f"about[{i}]", f) for f in a["facets"]]
    for role in cv["roles"]:
        where = f"role {role['org']}"
        out += [(where, f) for f in role["facets"]]
        for b in role["blocks"]:
            out += [(where, f) for f in b["facets"]]
            for x in b.get("bullets", []):
                out += [(where, f) for f in x["facets"]]
    for d in cv["directions"]:
        out += [(f"directions {d['label']}", f) for f in d["facets"]]
    for x in cv["languages"]:
        out += [("languages", f) for f in x["facets"]]
    for x in cv["certifications"]:
        out += [("certifications", f) for f in x["facets"]]
    for g in cv["skills"]:
        out += [(f"skills {g['label']}", f) for f in g["facets"]]
    out += [("opt_in_facets", f) for f in cv["opt_in_facets"]]
    for p in cv["projects"]:
        out += [("projects", f) for f in p["facets"]]
    return out


def validate_facets(pairs: list[tuple[str, str]], facets: dict) -> None:
    unknown = [f"{where}: {f}" for where, f in pairs if f not in facets]
    if unknown:
        raise BuildError("unknown facets (add to facets.yaml): " + ", ".join(unknown))


STATUSES = {"live", "demo", "source-only", "coming"}


def normalise_portfolio(data: dict) -> list[dict]:
    projects = data.get("projects") or []
    seen = set()
    for p in projects:
        for key in ("slug", "name", "tagline", "summary", "status"):
            if not p.get(key):
                raise BuildError(f"portfolio.yaml: {p.get('slug', '?')!r} missing '{key}'")
        if p["slug"] in seen:
            raise BuildError(f"portfolio.yaml: duplicate slug {p['slug']!r}")
        seen.add(p["slug"])
        if p["status"] not in STATUSES:
            raise BuildError(f"portfolio.yaml: {p['slug']!r} status must be one of "
                             + ", ".join(sorted(STATUSES)))
        if p.get("image") and not (STATIC / p["image"]).is_file():
            raise BuildError(f"portfolio.yaml: {p['slug']!r} image not found: static/{p['image']}")
        for key, default in (("stack", []), ("facets", []), ("url", None), ("demo", None),
                             ("repo", None), ("guest", None), ("image", None), ("dot", None),
                             ("draft", False)):
            p.setdefault(key, default)
    return projects


def find_drafts(obj, path: str = "") -> list[str]:
    """Paths of draft: true entries and strings containing TODO."""
    found = []
    if isinstance(obj, dict):
        if obj.get("draft") is True:
            found.append(path or "/")
        for k, v in obj.items():
            found += find_drafts(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found += find_drafts(v, f"{path}[{i}]")
    elif isinstance(obj, str) and TODO_MARK.search(obj):
        found.append(path)
    return found


# --- Dates ----------------------------------------------------------------------

def human_date(d: dt.date) -> str:
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def updated_date(path: Path) -> dt.date:
    """Last commit date of path, or today if it has uncommitted changes or git is unavailable."""
    rel = str(path.relative_to(ROOT))
    try:
        dirty = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
        if not dirty:
            out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", rel], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.strip()
            if out:
                return dt.date.fromisoformat(out)
    except (OSError, subprocess.CalledProcessError):
        pass
    return dt.date.today()


# --- Build -----------------------------------------------------------------------

def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        try:
            return yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise BuildError(f"{path.relative_to(ROOT)}: {e}") from None


def asset(path: str) -> str:
    """A static/ file's URL with a short hash of its contents: a changed file gets a new URL, so
    browsers don't keep showing a cached old copy."""
    digest = hashlib.sha256((STATIC / path).read_bytes()).hexdigest()[:10]
    return f"{path}?v={digest}"


def make_env() -> Environment:
    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True,
                      undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True,
                      keep_trailing_newline=True)
    env.filters["md"] = md_block
    env.filters["mdi"] = md_inline
    env.filters["full_marks"] = full_marks
    env.filters["asset"] = asset
    return env


def build(out: Path, release: bool = False) -> None:
    facets = load_yaml(DATA / "facets.yaml")
    cv = normalise_cv(load_yaml(DATA / "cv.yaml"))
    projects = normalise_portfolio(load_yaml(DATA / "portfolio.yaml"))
    validate_facets(used_facets(cv) + [(f"portfolio {p['slug']}", f) for p in projects
                                       for f in p["facets"]], facets)

    home_meta, home_md = split_front_matter((CONTENT / "home.md").read_text(encoding="utf-8"))

    if release:
        drafts = find_drafts(cv) + [f"portfolio{d}" for d in find_drafts(projects)]
        drafts += [f"content/home.md: {line}" for line in home_md.splitlines()
                   if TODO_MARK.search(line)]
        if drafts:
            raise BuildError("release build has DRAFT/TODO content:\n  " + "\n  ".join(drafts))

    # The CV's focus chips: facets the CV uses, in facets.yaml's order.
    cv_used = {f for _, f in used_facets(cv)}
    cv_facets = {k: v for k, v in facets.items() if k in cv_used}

    env = make_env()
    common = {"year": dt.date.today().year, "root": ""}

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out)

    md = markdown.Markdown(extensions=["extra", "smarty", "toc"],
                           extension_configs={"toc": {"toc_depth": "1-2"}})
    home_html = md.convert(home_md)
    pages = {
        "index.html": env.get_template("home.html").render(
            **common, page="home", meta=home_meta, body=Markup(home_html),
            toc=md.toc_tokens),
        "portfolio.html": env.get_template("portfolio.html").render(
            **common, page="portfolio", projects=projects, facets=facets),
        "cv.html": env.get_template("cv.html").render(
            **common, page="cv", cv=cv, view="abbrev", cv_facets=cv_facets,
            updated=human_date(updated_date(DATA / "cv.yaml"))),
        "full-cv.html": env.get_template("cv.html").render(
            **common, page="cv", cv=cv, view="full", cv_facets=cv_facets,
            updated=human_date(updated_date(DATA / "cv.yaml"))),
    }
    for name, html in pages.items():
        (out / name).write_text(html, encoding="utf-8")


def same_tree(a: Path, b: Path) -> bool:
    cmp = filecmp.dircmp(a, b)
    if cmp.left_only or cmp.right_only or cmp.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(a, b, cmp.common_files, shallow=False)
    if mismatch or errors:
        return False
    return all(same_tree(a / d, b / d) for d in cmp.common_dirs)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="verify public/ is up to date")
    ap.add_argument("--release", action="store_true", help="fail on DRAFT/TODO content")
    args = ap.parse_args(argv)
    try:
        if args.check:
            with tempfile.TemporaryDirectory() as tmp:
                fresh = Path(tmp) / "public"
                build(fresh, release=args.release)
                if not OUT.exists() or not same_tree(fresh, OUT):
                    print("public/ is out of date: run `uv run build.py`", file=sys.stderr)
                    return 1
            return 0
        build(OUT, release=args.release)
    except BuildError as e:
        print(f"build: {e}", file=sys.stderr)
        return 1
    print(f"built {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
