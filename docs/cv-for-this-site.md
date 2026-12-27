# The CV this site shows: what to make

For whoever (or whatever tool) writes the CV's versions. The site only shows them: it doesn't
write or change their content.

## The five versions

| Version                        | What it is                                                     |
|--------------------------------|----------------------------------------------------------------|
| `resume`                       | The resume: the default CV page                                |
| `resume-languages`             | The resume, plus human languages                               |
| `resume-aspirations`           | The resume, plus aspirations (interests, directions to grow)   |
| `resume-languages-aspirations` | The resume, plus both                                          |
| `full-cv`                      | The full CV: the whole career, with detail; a CV, not a resume |

The page's two toggles, "Languages (human)" and "Aspirations and other fluff", switch between
the four resumes. What each version says is up to its writer: the site doesn't check that
`resume-languages` is `resume` plus languages.

## Public-facing

Everything here is published for anyone to read, so give no more personal detail than a
stranger needs: no phone number, no mailing address (an email address and links are enough).
Anything else that could be misused (a date of birth, an ID number, a photo) stays out too.

## Ten files

Each version is two files, named exactly as here:

- `<version>.html`: its content as an HTML fragment
- `<version>.pdf`: the same content as a PDF to download, US letter size

So: `resume.html`, `resume.pdf`, `resume-languages.html`, `resume-languages.pdf`,
`resume-aspirations.html`, `resume-aspirations.pdf`, `resume-languages-aspirations.html`,
`resume-languages-aspirations.pdf`, `full-cv.html`, `full-cv.pdf`.

## The HTML

- UTF-8, a fragment: what goes inside the page's content area, with no `<html>`, `<head>` or
  `<body>`. The site supplies the page, the title, the navigation and the styles.
- One `<h1>` (the name) first. Then sections as `<h2>`, entries (a role, a school) as `<h3>`, and
  `<p>`, `<ul>`/`<li>`, `<strong>`, `<em>`, `<a href>`.
- No `<script>` or `<style>`, no `style` or `class` attributes needed: the site's stylesheet
  styles the elements above (it knows these classes, if wanted: `cv-contact` on the contact
  line's `<p>`, `role-meta` on a role's dates line, `role` on a role's `<section>`).
- On screen the site lays it out as letter-size pages, moving whole elements (a paragraph, a
  list, a role's section) to the next page: keep each entry together in one element.

## Delivery

All ten in one folder, then either:

- `make fetch-cv FROM=<folder>` here, or
- `make publish-cv FROM=<folder> BUCKET=<bucket>` to put them on S3 (it prints their URL), and
  `make fetch-cv URL=<that URL>`.

Then `make build` and commit `data/cv/` and `public/`. Either way the files are checked first
(all ten there; the HTML has an `<h1>` and no `<script>` or `<style>`; the PDFs are PDFs), and
nothing changes if one fails.
