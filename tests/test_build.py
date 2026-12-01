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
    home = (out / "index.html").read_text()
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
    page = (out / "portfolio.html").read_text()
    assert 'id="snooze-news"' in page and 'id="le-petit-prince"' in page
    assert (out / "img/projects/snooze-news.webp").exists()
    assert 'href="portfolio.html" aria-current="page"' in page
    assert 'href="go/snooze-news"' in page
    assert 'href="go/gnfj"' in page


def test_asset_urls_change_with_contents(tmp_path, monkeypatch):
    (tmp_path / "a.css").write_text("x")
    monkeypatch.setattr(build, "STATIC", tmp_path)
    first = build.asset("a.css")
    assert re.fullmatch(r"a\.css\?v=[0-9a-f]{10}", first)
    (tmp_path / "a.css").write_text("y")
    assert build.asset("a.css") != first
