import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", ROOT / "build.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_full_marks_by_view():
    text = "A. [[full: B. ]]C."
    assert build.full_marks(text, "abbrev") == "A. C."
    assert build.full_marks(text, "full") == 'A. <span class="detail">B. </span>C.'


def test_md_inline_strips_single_paragraph():
    assert build.md_inline("**x**") == "<strong>x</strong>"


def test_unknown_facet_rejected():
    with pytest.raises(build.BuildError, match="role X: nope"):
        build.validate_facets([("role X", "nope"), ("role X", "ai")], {"ai": "AI"})


def test_role_missing_field_rejected():
    cv = {"title": "t", "email": "e", "education": [], "roles": [{"org": "X", "title": "y"}]}
    with pytest.raises(build.BuildError, match="missing 'dates'"):
        build.normalise_cv(cv)


def test_normalise_cv_items_and_blocks():
    cv = {"title": "t", "email": "e", "education": [],
          "roles": [{"org": "X", "title": "y", "dates": "d",
                     "blocks": ["p", {"bullets": ["a", {"text": "b", "detail": True,
                                                         "facets": ["ai"]}]}]}]}
    role = build.normalise_cv(cv)["roles"][0]
    assert role["blocks"][0] == {"text": "p", "detail": False, "facets": []}
    assert role["blocks"][1]["bullets"][1] == {"text": "b", "detail": True, "facets": ["ai"]}
    assert build.used_facets(cv) == [("role X", "ai")]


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


def test_cv_focus_markup(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    abbrev = (out / "cv.html").read_text()
    full = (out / "full-cv.html").read_text()
    assert '<div class="cv-focus" hidden>' in abbrev  # shown by the script; without it, whole CV
    assert 'data-facet="data-search"' in abbrev
    assert 'class="cv-focus"' not in full  # the full CV is always whole
    # An untagged item inherits its role's facets; a tagged one keeps its own.
    assert '<li data-facets="data-search">Modernized and expanded full-text search' in full
    assert '<p data-facets="data-search">Correlation, filtering' in full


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
    assert 'href="go/rovester"' in page
    assert '<section class="mag-theme" id="collector">' in page
    assert page.index('id="collector"') < page.index('id="le-petit-prince"') < page.index('id="practical"')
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


def test_map_page(tmp_path):
    out = tmp_path / "public"
    build.build(out)
    page = (out / "map.html").read_text()
    assert 'href="map.html" aria-current="page"' in page
    assert '<section class="map-item" id="moocho">' in page            # the list without JS
    assert "Not quite ready; stay tuned!" in page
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


@pytest.mark.parametrize("app, match", [("zz", "not on the map"), ("b", "no portfolio card")])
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
