"""Build the static site from content/, data/, templates/ and static/ into public/.

Usage:
  uv run build.py            build into public/
  uv run build.py --check    exit 1 if public/ differs from a fresh build
  uv run build.py --release  build, but fail on DRAFT / TODO content

The CV pages wrap the CV's versions vendored in data/cv/ (an HTML fragment and a PDF each, as
docs/cv-for-this-site.md asks): `make fetch-cv` replaces them.
"""

from __future__ import annotations

import argparse
import datetime as dt
import filecmp
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unicodedata
from html import unescape
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"
OUT = ROOT / "public"
SITE = "https://carlschuyler.com"  # the one host search engines should see
SITEMAP = ["index.html", "about.html", "map.html", "tour.html"]  # the CV stays out of search
CV_SET = DATA / "cv"  # the published CV set, vendored (make fetch-cv)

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


def name_html(name: str, dot: str | None) -> Markup:
    """A project's name (inline Markdown, e.g. *italics*) as HTML, its trailing . in `dot`'s
    colour when it has one, as on the app's logo."""
    html = str(md_inline(name))
    if dot and html.endswith("."):
        html = html[:-1] + f'<span style="color: {escape(dot)}">.</span>'
    return Markup(html)


def name_text(name: str) -> str:
    """A project's name as plain text, for where markup can't go (labels, search)."""
    return unescape(re.sub(r"<[^>]+>", "", str(md_inline(name))))


def split_front_matter(text: str) -> tuple[dict, str]:
    if text.startswith("---\n"):
        end = text.index("\n---\n", 4)
        return yaml.safe_load(text[4:end]) or {}, text[end + 5 :]
    return {}, text


# --- Data normalisation and validation ----------------------------------------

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
                             ("draft", False), ("keywords", [])):
            p.setdefault(key, default)
        p["guest_links"] = guest_links(p)
        p["name_html"] = name_html(p["name"], p["dot"])
        p["name"] = name_text(p["name"])
    return projects


def normalise_themes(data: dict, projects: list[dict]) -> list[dict]:
    """portfolio.yaml's themes, in order, each with its cards. Every card is on one theme."""
    themes, seen = [], set()
    for t in data.get("themes") or []:
        for key in ("slug", "title", "intro"):
            if not t.get(key):
                raise BuildError(f"portfolio.yaml: theme {t.get('slug', '?')!r} missing '{key}'")
        if t["slug"] in seen:
            raise BuildError(f"portfolio.yaml: duplicate theme {t['slug']!r}")
        seen.add(t["slug"])
        themes.append({"keywords": [], "outro": None, **t, "projects": []})
    by_slug = {t["slug"]: t for t in themes}
    for p in projects:
        if p.get("theme") not in by_slug:
            raise BuildError(f"portfolio.yaml: {p['slug']!r} theme must be one of "
                             + ", ".join(by_slug))
        by_slug[p["theme"]]["projects"].append(p)
    return themes


def guest_links(p: dict) -> list[dict]:
    """A card's guest links, {text, href}: its one `guest` path, or its `guests` (each a label and
    a path), for an app with more than one demo."""
    guests = p.get("guests") or []
    if guests and p["guest"]:
        raise BuildError(f"portfolio.yaml: {p['slug']!r} has both 'guest' and 'guests'")
    for i, g in enumerate(guests):
        if not isinstance(g, dict) or not g.get("label") or not g.get("path"):
            raise BuildError(f"portfolio.yaml: {p['slug']!r} guests[{i}] needs 'label' and 'path'")
    if p["guest"]:
        text = "Try the Demo" if p["status"] == "demo" else "Try it as a guest"
        return [{"text": text, "href": p["guest"]}]
    return [{"text": g["label"], "href": g["path"]} for g in guests]


def card_links(p: dict) -> list[dict]:
    """A card's outbound links, primary first, as on its portfolio card."""
    links = list(p["guest_links"] if "guest_links" in p else guest_links(p))
    if p["url"]:
        links.append({"text": "Visit " + p["url"].replace("https://", ""), "href": p["url"]})
    if p["demo"]:
        links.append({"text": "Try the demo", "href": p["demo"]})
    if p["repo"]:
        links.append({"text": "Source", "href": p["repo"]})
    return links


def normalise_map(data: dict, projects: list[dict], themes: list[dict] = ()) -> dict:
    """map.yaml -> {nodes, links}. A node whose slug has a portfolio card is ready and takes its
    text from the card; any other node carries its own, and is ready only if it names the portfolio
    theme that describes it. Every card must be on the map."""
    cards = {p["slug"]: p for p in projects}
    nodes, seen = [], set()
    for n in data.get("nodes") or []:
        slug = n.get("slug")
        if not slug:
            raise BuildError(f"map.yaml: node without a slug: {n!r}")
        if slug in seen:
            raise BuildError(f"map.yaml: duplicate slug {slug!r}")
        seen.add(slug)
        card = cards.get(slug)
        src = card or n
        theme = None if card else n.get("theme")
        if theme and theme not in {t["slug"] for t in themes}:
            raise BuildError(f"map.yaml: {slug!r} theme: not in portfolio.yaml: {theme!r}")
        if not card:
            for key in ("name", "tagline", "summary", "image"):
                if not n.get(key):
                    raise BuildError(f"map.yaml: {slug!r} has no portfolio card, so needs '{key}'")
        image = n.get("image") or src.get("image")
        if image and not (STATIC / image).is_file():
            raise BuildError(f"map.yaml: {slug!r} image not found: static/{image}")
        at = n.get("at")
        if at is not None and not (isinstance(at, list) and len(at) == 2 and all(
                isinstance(v, (int, float)) and 0 <= v <= 1 for v in at)):
            raise BuildError(f"map.yaml: {slug!r} at must be [x, y], each from 0 to 1: {at!r}")
        color = n.get("color")
        if color and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(color)):
            raise BuildError(f"map.yaml: {slug!r} color must be #rrggbb, in quotes: {color!r}")
        nodes.append({"slug": slug, "name": name_text(src["name"]),
                      "name_html": src.get("name_html") or name_html(src["name"], src.get("dot")),
                      "dot": src.get("dot"), "color": color,
                      "at": n.get("at"),
                      "tagline": src["tagline"], "summary": src["summary"],
                      "stack": src.get("stack") or [], "image": image,
                      "ready": bool(card or theme), "anchor": theme or slug,
                      "links": card_links(card) if card else []})
    unplaced = [n["slug"] for n in nodes if n["at"] is None]
    if unplaced and len(unplaced) < len(nodes):
        raise BuildError("map.yaml: nodes without 'at' (set it for all or none): "
                         + ", ".join(unplaced))
    missing = [s for s in cards if s not in seen]
    if missing:
        raise BuildError("map.yaml: portfolio cards missing from the map: " + ", ".join(missing))
    links = []
    for i, li in enumerate(data.get("links") or []):
        for key in ("from", "to", "label", "inverse"):
            if not li.get(key):
                raise BuildError(f"map.yaml: links[{i}] missing '{key}'")
        for end in ("from", "to"):
            if li[end] not in seen:
                raise BuildError(f"map.yaml: links[{i}] {end}: unknown node {li[end]!r}")
        links.append({"from": li["from"], "to": li["to"], "label": li["label"],
                      "inverse": li["inverse"], "planned": bool(li.get("planned")),
                      "weak": bool(li.get("weak"))})
    return {"nodes": nodes, "links": links}


def normalise_tour(data: dict, project_map: dict) -> dict:
    """tour.yaml -> the tour, each step with its app's name and links. A step's app must be a
    map node with links, so it has something to open."""
    for key in ("title", "intro", "steps"):
        if not data.get(key):
            raise BuildError(f"tour.yaml: missing '{key}'")
    nodes = {n["slug"]: n for n in project_map["nodes"]}
    steps = []
    for i, st in enumerate(data["steps"]):
        for key in ("app", "title", "body"):
            if not st.get(key):
                raise BuildError(f"tour.yaml: steps[{i}] missing '{key}'")
        node = nodes.get(st["app"])
        if not node:
            raise BuildError(f"tour.yaml: steps[{i}] app: not on the map: {st['app']!r}")
        if not node["links"]:
            raise BuildError(f"tour.yaml: steps[{i}] app: nothing to open: {st['app']!r}")
        steps.append({"app": st["app"], "name": node["name"], "dot": node["dot"],
                      "name_html": node.get("name_html") or name_html(node["name"], node["dot"]),
                      "title": st["title"], "body": st["body"], "try": st.get("try"),
                      "links": node["links"]})
    return {"title": data["title"], "intro": data["intro"], "steps": steps,
            "outro": data.get("outro"), "draft": bool(data.get("draft"))}


def plain(html_text: str) -> str:
    """Rendered Markdown as plain text, for the search index."""
    text = " ".join(unescape(re.sub(r"<[^>]+>", " ", html_text)).split())
    return re.sub(r" ([,.;:!?)])", r"\1", text)  # no space where a closing tag was


HEADING = re.compile(r"<h([1-6])([^>]*)>(.*?)</h\1>", re.DOTALL)


def add_heading_ids(html_text: str) -> str:
    """Give each h2 and h3 without an id one made from its text, so it can be linked to."""
    seen: set[str] = set(re.findall(r'\bid="([^"]+)"', html_text))

    def one(m: re.Match) -> str:
        level, attrs, inner = m.groups()
        if level not in "23" or "id=" in attrs:
            return m.group(0)
        ascii_text = unicodedata.normalize("NFKD", plain(inner)).encode("ascii", "ignore").decode()
        base = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-") or "section"
        slug, n = base, 2
        while slug in seen:
            slug, n = f"{base}-{n}", n + 1
        seen.add(slug)
        return f'<h{level}{attrs} id="{slug}">{inner}</h{level}>'

    return HEADING.sub(one, html_text)


def page_sections(html_text: str, page: str, kind: str, levels: str) -> list[dict]:
    """Search entries for a page of prose: one per heading at `levels` that has an id, holding
    the text up to the next such heading. Each names the heading above it as its context."""
    heads = [m for m in HEADING.finditer(html_text)
             if m.group(1) in levels and re.search(r'\bid="', m.group(2))]
    docs, parent = [], ""
    for i, m in enumerate(heads):
        level, attrs, inner = m.groups()
        slug = re.search(r'\bid="([^"]+)"', attrs).group(1)
        title = plain(inner)
        if level == levels[0]:
            parent = title
        end = heads[i + 1].start() if i + 1 < len(heads) else len(html_text)
        docs.append({"id": f"{page}#{slug}", "title": title, "kind": kind,
                     "url": f"{page}#{slug}", "repo": "", "keywords": "",
                     "dek": parent if parent != title else "",
                     "text": plain(html_text[m.end():end])})
    return docs


def search_index(themes: list[dict], project_map: dict, facets: dict) -> list[dict]:
    """What the site's search box searches: each section (its bold names, e.g. the tools it
    lists, count as keywords), each card, and each map node without a card."""
    docs = []
    for t in themes:
        docs.append({"id": f"section:{t['slug']}", "title": t["title"], "kind": "Section",
                     "url": f"index.html#{t['slug']}", "repo": "",
                     "keywords": " ".join(t["keywords"] + re.findall(
                         r"\*\*([^*]+)\*\*", t["intro"] + (t["outro"] or ""))),
                     "dek": "", "text": plain(md_block(t["intro"] + "\n\n" + (t["outro"] or "")))})
        for p in t["projects"]:
            repo = p["repo"].rstrip("/").rsplit("/", 1)[-1] if p["repo"] else ""
            docs.append({"id": f"app:{p['slug']}", "title": p["name"], "kind": "App",
                         "url": f"index.html#{p['slug']}", "repo": repo,
                         "keywords": " ".join(p["stack"] + [facets[f] for f in p["facets"]]
                                              + p["keywords"]),
                         "dek": plain(md_inline(p["tagline"])),
                         "text": plain(md_block(p["summary"]))})
    for n in project_map["nodes"]:
        if not n["ready"]:
            docs.append({"id": f"map:{n['slug']}", "title": n["name"], "kind": "On the map",
                         "url": f"map.html#{n['slug']}", "repo": "", "keywords": " ".join(n["stack"]),
                         "dek": plain(md_inline(n["tagline"])),
                         "text": plain(md_block(n["summary"]))})
    return docs


def map_json(m: dict) -> dict:
    """The map as the page's script reads it: Markdown rendered, image URLs versioned."""
    return {"nodes": [{**n, "name_html": str(n["name_html"]), "tagline": str(md_inline(n["tagline"])),
                       "summary": str(md_block(n["summary"])),
                       "image": asset(n["image"]) if n["image"] else None} for n in m["nodes"]],
            "links": m["links"]}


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


# --- The CV --------------------------------------------------------------------

CV_TITLES = {  # each version's tab title
    "resume": "Resume · Carlton Schuyler",
    "resume-languages": "Resume, with Languages · Carlton Schuyler",
    "resume-aspirations": "Resume, with Aspirations · Carlton Schuyler",
    "resume-languages-aspirations": "Resume, with Languages and Aspirations · Carlton Schuyler",
    "full-cv": "Full CV · Carlton Schuyler",
}
CV_DESCRIPTION = "Professional experience, education, and skills"
# The resume page's toggles (labels from facets.yaml), and the versions: name -> (its page, the
# toggles it has on; None for the full CV, which has none). Each version is <name>.html (an HTML
# fragment) and <name>.pdf in data/cv/.
CV_TOGGLES = ("languages", "aspirations")
CV_VERSIONS = {
    "resume": ("cv.html", ()),
    "resume-languages": ("cv-languages.html", ("languages",)),
    "resume-aspirations": ("cv-aspirations.html", ("aspirations",)),
    "resume-languages-aspirations": ("cv-languages-aspirations.html",
                                     ("languages", "aspirations")),
    "full-cv": ("full-cv.html", None),
}
CV_FULL = "full-cv"  # the version the site search indexes: it has everything
CV_FILES = [f"{name}.{ext}" for name in CV_VERSIONS for ext in ("html", "pdf")]
FORBIDDEN_HTML = re.compile(r"<\s*(script|style)\b", re.IGNORECASE)


def cv_file_problem(name: str, data: bytes) -> str | None:
    """What's wrong with one of the CV's files, if anything."""
    if name.endswith(".pdf"):
        return None if data.startswith(b"%PDF-") else "not a PDF"
    try:
        html = data.decode("utf-8")
    except UnicodeDecodeError:
        return "not UTF-8"
    if FORBIDDEN_HTML.search(html):
        return "has a <script> or <style>"
    if "<h1" not in html:
        return "has no <h1>"
    return None


def check_cv_files(src: Path) -> None:
    problems = []
    for name in CV_FILES:
        f = src / name
        problem = cv_file_problem(name, f.read_bytes()) if f.is_file() else "missing"
        if problem:
            problems.append(f"{name}: {problem}")
    if problems:
        raise BuildError(f"{src.name}/: " + "; ".join(problems)
                         + " (see docs/cv-for-this-site.md; make fetch-cv)")


def cv_pages(facets: dict) -> list[dict]:
    """Each CV page: its file, fragment and PDF, and (the resume's) toggles, each linking to the
    page with it switched."""
    by_toggles = {frozenset(on): page for page, on in CV_VERSIONS.values() if on is not None}
    pages = []
    for name, (page, on) in CV_VERSIONS.items():
        toggles = [] if on is None else [
            {"label": facets[t], "on": t in on,
             "href": by_toggles[frozenset(on) ^ {t}]} for t in CV_TOGGLES]
        pages.append({"page": page, "fragment": f"{name}.html", "pdf": f"{name}.pdf",
                      "full": on is None, "toggles": toggles})
    return pages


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
    env.filters["asset"] = asset
    return env


def build(out: Path, release: bool = False) -> None:
    facets = load_yaml(DATA / "facets.yaml")
    check_cv_files(CV_SET)
    portfolio = load_yaml(DATA / "portfolio.yaml")
    projects = normalise_portfolio(portfolio)
    themes = normalise_themes(portfolio, projects)
    validate_facets([(f"portfolio {p['slug']}", f) for p in projects for f in p["facets"]],
                    facets)
    project_map = normalise_map(load_yaml(DATA / "map.yaml"), projects, themes)
    tour_data = load_yaml(DATA / "tour.yaml")
    tour = normalise_tour(tour_data, project_map)

    home_meta, home_md = split_front_matter((CONTENT / "home.md").read_text(encoding="utf-8"))

    if release:
        drafts = [f"portfolio{d}" for d in find_drafts(projects)]
        drafts += [f"tour{d}" for d in find_drafts(tour_data)]
        drafts += [f"content/home.md: {line}" for line in home_md.splitlines()
                   if TODO_MARK.search(line)]
        if drafts:
            raise BuildError("release build has DRAFT/TODO content:\n  " + "\n  ".join(drafts))

    env = make_env()
    common = {"year": dt.date.today().year, "root": "", "site": SITE}

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out)

    md = markdown.Markdown(extensions=["extra", "smarty", "toc"],
                           extension_configs={"toc": {"toc_depth": "2-3"}})
    home_html = md.convert(home_md)
    pages = {
        "about.html": env.get_template("home.html").render(
            **common, page="about", canonical=page_url("about.html"), jsonld=person_jsonld(),
            meta=home_meta, body=Markup(home_html),
            toc=md.toc_tokens),
        "index.html": env.get_template("portfolio.html").render(
            **common, page="portfolio", canonical=page_url("index.html"),
            jsonld=portfolio_jsonld([p for t in themes for p in t["projects"]]), themes=themes, facets=facets),
        "map.html": env.get_template("map.html").render(
            **common, page="map", canonical=page_url("map.html"), project_map=project_map, map_data=map_json(project_map)),
        "tour.html": env.get_template("tour.html").render(
            **common, page="tour", canonical=page_url("tour.html"), tour=tour),
    }
    for cv in cv_pages(facets):
        pages[cv["page"]] = env.get_template("cv.html").render(
            **common, page="cv", canonical=page_url(cv["page"]), cv=cv, title=CV_TITLES[cv["fragment"].removesuffix(".html")], description=CV_DESCRIPTION,
            fragment=Markup(add_heading_ids((CV_SET / cv["fragment"]).read_text(encoding="utf-8"))))
        shutil.copyfile(CV_SET / cv["pdf"], out / cv["pdf"])
    for name, page_html in pages.items():
        (out / name).write_text(page_html, encoding="utf-8")
    (out / "search-index.json").write_text(
        json.dumps(search_index(themes, project_map, facets)
                   + page_sections(home_html, "about.html", "About me", "23")
                   + page_sections(add_heading_ids(
                       (CV_SET / f"{CV_FULL}.html").read_text(encoding="utf-8")),
                       CV_VERSIONS[CV_FULL][0], "Resume", "23"),
                   ensure_ascii=False),
        encoding="utf-8")
    (out / "sitemap.xml").write_text(sitemap_xml(SITEMAP), encoding="utf-8")


def page_url(name: str) -> str:
    """A page's canonical URL: the portfolio is the site's root."""
    return f"{SITE}/" if name == "index.html" else f"{SITE}/{name}"


PERSON = {  # schema.org: who the site is about, for search engines
    "@type": "Person",
    "name": "Carlton Schuyler",
    "alternateName": "Carl Schuyler",
    "jobTitle": "Software Engineer",
    "url": f"{SITE}/",
    "sameAs": ["https://github.com/carlschuyler", "https://linkedin.com/in/cschuyle"],
}


def person_jsonld() -> dict:
    return {"@context": "https://schema.org", **PERSON}


def portfolio_jsonld(projects: list[dict]) -> dict:
    """The portfolio's cards as a schema.org list of applications, each by PERSON."""
    items = []
    for i, p in enumerate(projects, 1):
        app = {"@type": "SoftwareApplication", "name": p["name"],
               "description": plain(md_inline(p["tagline"])),
               "url": p["url"] or f"{SITE}/#{p['slug']}",
               "applicationCategory": "WebApplication", "operatingSystem": "Web",
               "author": {"@type": "Person", "name": PERSON["name"], "url": PERSON["url"]}}
        if p["repo"]:
            app["sameAs"] = p["repo"]
        items.append({"@type": "ListItem", "position": i, "item": app})
    return {"@context": "https://schema.org", "@type": "ItemList",
            "name": "Apps by Carlton Schuyler", "itemListElement": items}


def sitemap_xml(names: list[str]) -> str:
    urls = "".join(f"  <url><loc>{page_url(n)}</loc></url>\n" for n in names)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{urls}</urlset>\n")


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
