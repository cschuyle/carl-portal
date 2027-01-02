import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_md_inline_strips_single_paragraph():
    assert build.md_inline("**x**") == "<strong>x</strong>"


def test_unknown_facet_rejected():
    with pytest.raises(build.BuildError, match="role X: nope"):
        build.validate_facets([("role X", "nope"), ("role X", "ai")], {"ai": "AI"})


def test_find_drafts():
    data = {"a": [{"draft": True, "x": "ok"}, "fine"], "b": "TODO: fill in", "c": "Todos"}
    assert build.find_drafts(data) == ["/a[0]", "/b"]


def test_front_matter():
    meta, body = build.split_front_matter("---\ntitle: Hi\n---\nbody\n")
    assert meta == {"title": "Hi"} and body == "body\n"


def test_build_views(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    abbrev = (out / "cv.html").read_text()
    full = (out / "full-cv.html").read_text()
    assert "Overstock.com" not in abbrev and "Overstock.com" in full
    assert "30+ years" not in abbrev and "30+ years" in full
    assert (out / "_headers").exists() and (out / "index.html").exists()


def test_cv_pages_and_toggles(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    for page in ("cv.html", "cv-languages.html", "cv-aspirations.html",
                 "cv-languages-aspirations.html", "full-cv.html"):
        assert '<article class="prose sheet">' in (out / page).read_text()
    langs = (out / "cv-languages.html").read_text()
    # each toggle links to the page with it switched
    assert re.findall(r'<a class="chip" href="([^"]+)" role="switch" aria-checked="(\w+)"',
                      langs) == [("cv.html", "true"), ("cv-languages-aspirations.html", "false")]
    assert 'href="resume-languages.pdf"' in langs
    full = (out / "full-cv.html").read_text()
    assert 'href="full-cv.pdf"' in full and 'class="cv-focus"' not in full
    assert (out / "resume-aspirations.pdf").read_bytes().startswith(b"%PDF")


def test_toc_entities_not_double_escaped(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    home = (out / "about.html").read_text()
    assert "Languages &hellip; Created by Humans</a>" in home
    assert "&amp;hellip;" not in home


def project(**kw):
    return {"slug": "a", "name": "A", "tagline": "t", "summary": "s", "status": "live", **kw}


def test_portfolio_duplicate_slug_rejected():
    with pytest.raises(build.BuildError, match="duplicate slug 'a'"):
        build.normalise_portfolio({"projects": [project(), project()]})


def test_portfolio_bad_status_and_missing_image_rejected():
    with pytest.raises(build.BuildError, match="status must be one of"):
        build.normalise_portfolio({"projects": [project(status="wip")]})
    with pytest.raises(build.BuildError, match="image not found"):
        build.normalise_portfolio({"projects": [project(image="img/nope.webp")]})


def test_portfolio_page(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    page = (out / "index.html").read_text()
    assert 'id="snooze-news"' in page and 'id="le-petit-prince"' in page
    assert (out / "img/projects/snooze-news.webp").exists()
    assert 'href="index.html" aria-current="page">Portfolio' in page
    assert not (out / "portfolio.html").exists()
    assert "/portfolio.html  /  301" in (out / "_redirects").read_text()
    assert 'href="go/snooze-news"' in page
    assert 'href="go/gnfj"' in page
    assert 'href="go/morsor"' in page
    assert 'href="go/brdzai"' in page
    assert 'href="go/brdzai-terminal"' in page
    assert 'href="go/rovester"' in page
    assert '<section class="mag-theme" id="collector" data-tab-panel>' in page
    # One tab per section, in order.
    tabs = re.search(r'<nav class="tabs"[^>]*>(.*?)</nav>', page, re.DOTALL).group(1)
    assert re.findall(r'href="#([^"]+)"', tabs) == re.findall(r'<section class="mag-theme" id="([^"]+)"', page)
    assert page.index('id="collector"') < page.index('id="le-petit-prince"') < page.index('id="practical"')
    # A theme's outro comes after its cards.
    assert page.index('id="gnfj"') < page.index('class="mag-outro"') < page.index('<strong>Gom Jobber')
    # Images alternate sides down the page.
    sides = re.findall(r'<figure class="mag-img (left|right)">', page)
    assert sides[:3] == ["left", "right", "left"]


def test_themes_group_cards_in_order():
    data = {"themes": [{"slug": "x", "title": "X", "intro": "i"}, {"slug": "y", "title": "Y", "intro": "i"}]}
    projects = build.normalise_portfolio({"projects": [project(slug="a", theme="y"),
                                                       project(slug="b", theme="y")]})
    themes = build.normalise_themes(data, projects)
    assert [t["slug"] for t in themes] == ["x", "y"]
    assert themes[0]["projects"] == [] and [p["slug"] for p in themes[1]["projects"]] == ["a", "b"]


def test_themes_rejects_unknown_theme_and_missing_fields():
    data = {"themes": [{"slug": "x", "title": "X", "intro": "i"}]}
    with pytest.raises(build.BuildError, match="'a' theme must be one of x"):
        build.normalise_themes(data, build.normalise_portfolio({"projects": [project(theme="z")]}))
    with pytest.raises(build.BuildError, match="theme 'x' missing 'intro'"):
        build.normalise_themes({"themes": [{"slug": "x", "title": "X"}]}, [])


def test_asset_urls_change_with_contents(tmp_path, monkeypatch):
    (tmp_path / "a.css").write_text("x")
    monkeypatch.setattr(build, "STATIC", tmp_path)
    first = build.asset("a.css")
    assert re.fullmatch(r"a\.css\?v=[0-9a-f]{10}", first)
    (tmp_path / "a.css").write_text("y")
    assert build.asset("a.css") != first


def card(slug, **kw):
    return build.normalise_portfolio({"projects": [project(slug=slug, **kw)]})[0]


def test_map_ready_nodes_take_their_card():
    m = build.normalise_map({"nodes": [{"slug": "a"}]}, [card("a", url="https://a.example")])
    n = m["nodes"][0]
    assert n["ready"] and n["name"] == "A" and n["tagline"] == "t"
    assert n["links"] == [{"text": "Visit a.example", "href": "https://a.example"}]


def test_map_node_image_replaces_the_cards():
    m = build.normalise_map({"nodes": [{"slug": "a", "image": "img/map/moocho.svg"}]}, 
                            [card("a", image="img/projects/gnfj.webp")])
    assert m["nodes"][0]["image"] == "img/map/moocho.svg"
    m = build.normalise_map({"nodes": [{"slug": "a"}]}, [card("a", image="img/projects/gnfj.webp")])
    assert m["nodes"][0]["image"] == "img/projects/gnfj.webp"


def test_map_node_without_card_needs_its_own_text():
    with pytest.raises(build.BuildError, match="'b' has no portfolio card, so needs 'tagline'"):
        build.normalise_map({"nodes": [{"slug": "b", "name": "B"}]}, [])
    m = build.normalise_map({"nodes": [{"slug": "b", "name": "B", "tagline": "t", "summary": "s",
                                        "image": "img/map/moocho.svg"}]}, [])
    assert m["nodes"][0]["ready"] is False and m["nodes"][0]["links"] == []


def test_map_rejects_missing_cards_and_bad_links():
    with pytest.raises(build.BuildError, match="cards missing from the map: a"):
        build.normalise_map({"nodes": []}, [card("a")])
    with pytest.raises(build.BuildError, match=r"links\[0\] to: unknown node 'z'"):
        build.normalise_map({"nodes": [{"slug": "a"}],
                             "links": [{"from": "a", "to": "z", "label": "x", "inverse": "y"}]},
                            [card("a")])
    with pytest.raises(build.BuildError, match=r"links\[0\] missing 'inverse'"):
        build.normalise_map({"nodes": [{"slug": "a"}],
                             "links": [{"from": "a", "to": "a", "label": "x"}]}, [card("a")])


def test_map_node_positions():
    cards = [card("a"), card("b")]
    m = build.normalise_map({"nodes": [{"slug": "a", "at": [0, 0.5]}, {"slug": "b", "at": [1, 1]}]}, cards)
    assert m["nodes"][0]["at"] == [0, 0.5]
    with pytest.raises(build.BuildError, match="nodes without 'at'.*: b"):
        build.normalise_map({"nodes": [{"slug": "a", "at": [0, 0]}, {"slug": "b"}]}, cards)
    with pytest.raises(build.BuildError, match="'a' at must be"):
        build.normalise_map({"nodes": [{"slug": "a", "at": [0, 2]}]}, cards)


def test_map_node_color():
    m = build.normalise_map({"nodes": [{"slug": "a", "color": "#22c55e"}]}, [card("a")])
    assert m["nodes"][0]["color"] == "#22c55e"
    with pytest.raises(build.BuildError, match="'a' color must be #rrggbb"):
        build.normalise_map({"nodes": [{"slug": "a", "color": "green"}]}, [card("a")])


def test_map_node_described_by_a_theme():
    node = {"slug": "b", "theme": "x", "name": "B", "tagline": "t", "summary": "s",
            "image": "img/map/moocho.svg"}
    n = build.normalise_map({"nodes": [node]}, [], [{"slug": "x"}])["nodes"][0]
    assert n["ready"] and n["anchor"] == "x" and n["links"] == []
    with pytest.raises(build.BuildError, match="'b' theme: not in portfolio.yaml: 'x'"):
        build.normalise_map({"nodes": [node]}, [])


def test_map_page(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    page = (out / "map.html").read_text()
    assert 'href="map.html" aria-current="page"' in page
    assert '<section class="map-item" id="morsor">' in page            # the list without JS
    assert "Not quite ready; stay tuned!" in page
    assert '<a href="https://github.com/carlschuyler/morsor" target="_blank" rel="noopener">Source</a>' in page
    assert 'id="map-data">{' in page and "map.js?v=" in page
    assert (out / "img/map/moocho.svg").exists()


def _tour_map():
    return {"nodes": [{"slug": "a", "name": "A", "dot": None, "ready": True,
                       "links": [{"text": "Try it as a guest", "href": "go/a"}]},
                      {"slug": "b", "name": "B", "dot": None, "ready": False, "links": []}],
            "links": []}


def test_tour_step_takes_name_and_links_from_card():
    tour = build.normalise_tour({"title": "t", "intro": "i",
                                 "steps": [{"app": "a", "title": "s", "body": "b"}]}, _tour_map())
    assert tour["steps"][0]["name"] == "A"
    assert tour["steps"][0]["links"] == [{"text": "Try it as a guest", "href": "go/a"}]
    assert tour["steps"][0]["try"] is None and tour["draft"] is False


@pytest.mark.parametrize("app, match", [("zz", "not on the map"), ("b", "nothing to open")])
def test_tour_step_app_must_be_ready_node(app, match):
    with pytest.raises(build.BuildError, match=match):
        build.normalise_tour({"title": "t", "intro": "i",
                              "steps": [{"app": app, "title": "s", "body": "b"}]}, _tour_map())


def test_tour_page(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    tour = (out / "tour.html").read_text()
    assert 'href="go/rovester"' in tour and 'href="map.html#rovester"' in tour
    assert 'href="tour.html" aria-current="page">Guided Tour' in tour
    assert 'href="tour.html">Guided Tour' in (out / "map.html").read_text()


def cv_set(tmp_path):
    """A small CV set: every file the site needs."""
    src = tmp_path / "set"
    src.mkdir()
    for name in build.CV_FILES:
        (src / name).write_bytes(b"%PDF-1.7 x" if name.endswith(".pdf")
                                 else f"<h1>{name}</h1>".encode())
    return src


def test_cv_files_checked(tmp_path):
    src = cv_set(tmp_path)
    build.check_cv_files(src)
    (src / "resume.pdf").write_bytes(b"<html>")
    (src / "full-cv.html").write_text("<h1>F</h1><SCRIPT>x</SCRIPT>")
    (src / "resume-languages.html").unlink()
    with pytest.raises(build.BuildError) as e:
        build.check_cv_files(src)
    assert "resume-languages.html: missing" in str(e.value)
    assert "resume.pdf: not a PDF" in str(e.value)
    assert "full-cv.html: has a <script> or <style>" in str(e.value)


def test_fetch_cv_from_a_folder_and_refuses_a_bad_file(tmp_path):
    spec = importlib.util.spec_from_file_location("fetch_cv", ROOT / "scripts" / "fetch-cv.py")
    fetch_cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fetch_cv)
    src, dest = cv_set(tmp_path), tmp_path / "data" / "cv"
    dest.mkdir(parents=True)
    (dest / "stale.pdf").write_bytes(b"old")
    fetch_cv.fetch(lambda n: (src / n).read_bytes(), dest)
    assert sorted(f.name for f in dest.iterdir()) == sorted(build.CV_FILES)
    (src / "cv.html").write_bytes(b"x")  # not a file the site takes: ignored
    (src / "resume.html").write_text("<p>no heading</p>")
    with pytest.raises(SystemExit, match="resume.html: has no <h1>"):
        fetch_cv.fetch(lambda n: (src / n).read_bytes(), dest)
    assert (dest / "resume.html").read_text() == "<h1>resume.html</h1>"  # untouched


def test_publish_cv_versions_by_content(tmp_path):
    spec = importlib.util.spec_from_file_location("publish_cv",
                                                  ROOT / "scripts" / "publish-cv.py")
    publish_cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(publish_cv)
    files = publish_cv.read_set(cv_set(tmp_path))
    puts = []

    class S3:
        def put_object(self, **kw):
            puts.append(kw)

    base = publish_cv.upload(files, "b", "cv", S3())
    assert base == f"cv/{publish_cv.version(files)}"
    assert sorted(p["Key"] for p in puts) == sorted(f"{base}/{n}" for n in build.CV_FILES)
    assert {p["ContentType"] for p in puts} == {"application/pdf", "text/html; charset=utf-8"}
    changed = {**files, "resume.html": b"<h1>new</h1>"}
    assert publish_cv.version(changed) != publish_cv.version(files)


def test_guest_link_reads_try_the_demo_for_demos():
    card = {"guest": "go/a", "url": None, "demo": None, "repo": None}
    assert build.card_links({**card, "status": "demo"})[0]["text"] == "Try the Demo"
    assert build.card_links({**card, "status": "live"})[0]["text"] == "Try it as a guest"


def test_a_card_can_have_several_guest_links():
    card = {"slug": "a", "guest": None, "url": None, "demo": None, "repo": "https://r", "status": "demo",
            "guests": [{"label": "Try the Web App", "path": "go/a"}, {"label": "Try the Terminal App", "path": "go/a-t"}]}
    assert build.card_links(card) == [{"text": "Try the Web App", "href": "go/a"},
                                      {"text": "Try the Terminal App", "href": "go/a-t"},
                                      {"text": "Source", "href": "https://r"}]
    with pytest.raises(build.BuildError, match="both 'guest' and 'guests'"):
        build.guest_links({**card, "guest": "go/a"})
    with pytest.raises(build.BuildError, match=r"guests\[0\] needs 'label' and 'path'"):
        build.guest_links({**card, "guests": [{"label": "x"}]})


def test_search_index(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    docs = {d["id"]: d for d in json.loads((out / "search-index.json").read_text())}
    snooze = docs["app:snooze-news"]
    assert snooze["url"] == "index.html#snooze-news"
    assert snooze["repo"] == "pnit" and "spaCy" in snooze["keywords"]
    assert "<" not in snooze["text"]
    # A section's bold names are keywords: the tools listed in the operational toolkit.
    assert "ici" in docs["section:operations"]["keywords"].split()
    pages = ("index.html#", "map.html#", "about.html#", "full-cv.html#")
    assert all(d["url"].startswith(pages) for d in docs.values())


def test_search_index_has_about_and_resume_sections(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    docs = json.loads((out / "search-index.json").read_text())
    about = [d for d in docs if d["kind"] == "About me"]
    resume = [d for d in docs if d["kind"] == "Resume"]
    assert about and resume
    # Each resume entry links to a heading that exists on the page.
    cv = (out / "full-cv.html").read_text()
    for d in resume:
        assert d["url"].startswith("full-cv.html#") and f'id="{d["url"].split("#")[1]}"' in cv


def test_add_heading_ids_unique_and_keeps_existing():
    html = '<h2>Skills</h2><h3><strong>Dev</strong>, Acme</h3><h2>Skills</h2><h2 id="x">X</h2>'
    assert re.findall(r'id="([^"]+)"', build.add_heading_ids(html)) == [
        "skills", "dev-acme", "skills-2", "x"]


def test_project_name_takes_inline_markdown_and_dot():
    p = build.normalise_portfolio({"projects": [project(name="*Le Petit Prince* in X")]})[0]
    assert p["name"] == "Le Petit Prince in X"
    assert p["name_html"] == "<em>Le Petit Prince</em> in X"
    g = build.normalise_portfolio({"projects": [project(name="gnfj.", dot="#ec6a35")]})[0]
    assert g["name_html"] == 'gnfj<span style="color: #ec6a35">.</span>'


def test_canonical_urls_and_sitemap(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    assert '<link rel="canonical" href="https://carlschuyler.com/">' in (out / "index.html").read_text()
    assert 'href="https://carlschuyler.com/about.html"' in (out / "about.html").read_text()
    sitemap = (out / "sitemap.xml").read_text()
    assert "<loc>https://carlschuyler.com/</loc>" in sitemap and "cv" not in sitemap


def test_resume_kept_out_of_search(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    headers = (out / "_headers").read_text()
    for page, _ in build.CV_VERSIONS.values():
        assert '<meta name="robots" content="noindex">' in (out / page).read_text()
    for name in build.CV_VERSIONS:
        assert f"/{name}.pdf\n  X-Robots-Tag: noindex" in headers
    assert "noindex" not in (out / "index.html").read_text()


def test_about_has_one_h1(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    assert (out / "about.html").read_text().count("<h1") == 1


def test_every_cv_version_has_its_own_title(tmp_path):
    assert set(build.CV_TITLES) == set(build.CV_VERSIONS)
    out = tmp_path / "public"
    build.build(out)
    titles = {re.search(r"<title>(.*?)</title>", (out / page).read_text()).group(1)
              for page, _ in build.CV_VERSIONS.values()}
    assert len(titles) == len(build.CV_VERSIONS)


def test_structured_data(tmp_path):
    out = tmp_path / "public"
    build.build(out)

    def jsonld(page):
        m = re.search(r'<script type="application/ld\+json">(.*?)</script>', (out / page).read_text())
        return json.loads(m.group(1)) if m else None

    person = jsonld("about.html")
    assert person["@type"] == "Person" and person["name"] == "Carlton Schuyler"
    apps = [i["item"] for i in jsonld("index.html")["itemListElement"]]
    snooze = next(a for a in apps if a["name"] == "Snooze News")
    assert snooze["sameAs"] == "https://github.com/carlschuyler/pnit"
    assert all(a["url"].startswith("https://") for a in apps)
    assert jsonld("cv.html") is None


def test_link_previews(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    assert (out / "img/share.png").exists()
    for page in ("index.html", "about.html", "map.html", "tour.html", "cv.html"):
        html = (out / page).read_text()
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        desc = re.search(r'<meta name="description" content="(.*?)">', html).group(1)
        assert desc and html.count('name="description"') == 1
        assert f'<meta property="og:title" content="{title}">' in html
        assert f'<meta property="og:description" content="{desc}">' in html
        assert re.search(r'<meta property="og:image" content="https://carlschuyler.com/img/share\.png\?v=\w+">', html)
        assert '<meta name="twitter:card" content="summary_large_image">' in html
    assert '<meta property="og:url" content="https://carlschuyler.com/map.html">' in (out / "map.html").read_text()


def test_open_to_crawlers(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    for page in ("index.html", "about.html", "map.html", "tour.html"):
        assert "noindex" not in (out / page).read_text()
    headers = (out / "_headers").read_text()
    assert "/*\n  X-Robots-Tag" not in headers
    robots = (out / "robots.txt").read_text()
    assert "Disallow: /go/" in robots and "Disallow: /\n" not in robots
    assert "Sitemap: https://carlschuyler.com/sitemap.xml" in robots
