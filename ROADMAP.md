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
