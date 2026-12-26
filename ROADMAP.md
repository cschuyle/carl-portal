# Roadmap

- **Focus the CV, facet by facet:** visitors pick one or more facets (`data/facets.yaml`:
  backend, data and search, AI, ...) as chips on the CV page, and the CV narrows to them:
  bullets on other facets hidden, roles with nothing on them collapsed to a one-line header
  (so the timeline stays whole), matching skills highlighted. The choice lives in the URL
  (`cv.html?focus=ai,backend`), so a focused CV can be linked and shared; no browser storage.
  - Abbreviated / full as a toggle on the same page (`?view=full`); `full-cv.html` becomes a
    redirect to it, so old links keep working.
  - Without JavaScript: the full CV, unfiltered.
  - Print / PDF prints the view as focused; the chips and nav don't print.
  - Content: facet tags on every role and bullet in `data/cv.yaml`, and more of it where a
    facet is thin (e.g. an "Independent projects" entry from the portfolio), drafts marked
    DRAFT / TODO for review (release builds refuse them).
- **Full CV close to the European standard (Europass) format:** the full CV laid out in the
  Europass CV's sections and order, from the same `data/cv.yaml`: personal information; work
  experience (dates, employer, place, role, then activities); education and training (dates,
  institution, qualification); language skills with CEFR levels (A1–C2) per language for
  understanding, speaking and writing; digital and other skills; other sections as needed
  (projects, references). Still faceted and printable; the abbreviated CV stays as it is.
  Some of this is new content (e.g. CEFR levels for each language): drafts marked DRAFT /
  TODO for review.
- **SEO for carlschuyler.com**
- **Release tags and notes for the repos published before publish-snapshot made them**
  (polyglit, morsor, rovester, trippypix): tag each published commit `release-v<version>` (if it
  has none) and `RELEASE-<version>`, write its `RELEASE_NOTES.md`, and rewrite the public copy's
  history to match, then GitHub Releases. The rewrite needs a force-push of the public repo
  (`--force-with-lease`, against the expected commit).
- **More content on portfolio items**
  - Architecture diagrams
  - History, reasoning, decisions ...
  - More screenshots
  - Roadmap
- **New theme: Polyglot and amateur linguist** (after morsor, brdzai and Rovester are open to
  guests): *The Little Prince* in translation, with its languages and dialects. The
  le-petit-prince card may move here from "A collector of lists and information".
- **Smoke test for the whole demo suite:** one command, run on demand, that checks every
  guest demo end to end as a visitor would: each `/go/<app>` link opens the app signed in
  as a guest (allowing for free demos waking up), the canned data is there, a guest edit
  gets "Not available in the demo, sorry!", and apps that share a guest (brdzai through
  morsor) work together.
- **New theme: Natural language processing**, including old-school symbolic NLP without
  LLMs: rules, grammars, parsers, tokenizers and stemmers.
- **Start the demo suite at any app:** a visitor can begin at morsor, brdzai or Rovester, not
  only at morsor. Starting a session anywhere starts (wakes) and seeds the morsor demo for that
  session, so its data is there for whichever app they use, and the apps share that one guest
  session. brdzai already depends on the morsor demo; Rovester has no link to morsor yet, so it
  stands alone for now.
