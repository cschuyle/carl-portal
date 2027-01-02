# Roadmap

- **SEO for carlschuyler.com**: findable both by my name and by the apps' names. Steps 1–8
  done; the site is open to crawlers (this repo stays private, so the hardening checklist
  doesn't gate it). The resume stays out of search results.
  1. One host: 301 carl-portal.pages.dev to carlschuyler.com, and `<link rel="canonical">` on
     every page (`/` for the portfolio, not `/index.html`).
  2. Lift the block: drop the noindex `X-Robots-Tag` (`static/_headers`) and robots meta tags
     (`templates/base.html`) for the pages that should be found. `robots.txt` allows crawling,
     disallows `/go/`, and names the sitemap.
  3. Resume out of search: every CV page keeps a `noindex` meta tag (crawlable, so the tag is
     seen; not blocked in `robots.txt`), and the PDFs get `X-Robots-Tag: noindex`. No CV page in
     the sitemap.
  4. `build.py` writes `sitemap.xml`: portfolio, About, map, tour.
  5. Titles and descriptions written for searches: my name (Carlton "Carl" Schuyler, one form
     throughout) with what I do on About and the portfolio; the app names and what they do in
     the portfolio and map descriptions.
  6. Structured data, generated from the YAML: schema.org `Person` on About (name, job,
     GitHub, LinkedIn), `SoftwareApplication` per portfolio card.
  7. Link previews: Open Graph and Twitter Card tags, a site share image, the card images for
     cards.
  8. About's headings: one h1; its `#` sections become h2, `##` h3.
  9. After opening: verify in Google Search Console and Bing Webmaster Tools, submit the
     sitemap; link the site from the GitHub profile and org, LinkedIn, and each public repo's
     README.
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
- **The share image on About, clickable**: the link-preview image (`design/share-image/`),
  shown on my bio page with its parts linked, e.g. each app icon to its card or demo.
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
- **Retire the `cschuyle/cschuyle` profile README** (shown on github.com/cschuyle): its
  content clashes with this site. First peruse it for material worth absorbing into this site
  and elsewhere (bio, work specialties, API and data outlook, collections, the tech-stack
  journey, `TRAVELS.md`), then replace it with a pointer here.
- **A new way to explain the Moocho family of apps** (Morsor, brdzai, Rovester; hence moocho.me): they tie together
  the sources of information out there into one coherent story around me. Open Library, TMDB
  and the rest are great, but moocho.me makes them personal.
- **Walk through and polish the guided tour**, as a visitor would, step by step.
- **Images for the apps that lack them:** Morsor, brdzai and Rovester have no card image.
- **Demo server memory:** the `mem_limit`s in `demos/deploy/compose.yaml` (morsor 1200m,
  brdzai 1000m, Rovester 512m) are starting guesses, not measurements. Check with
  `docker stats` once guests have used each demo, and adjust.
- **Move more from Render to UpCloud, to cut costs:** first list the Render services with
  their plans and costs (production morsor, brdzai, Rovester, gnfj, pnit; gnfj's Postgres and
  the shared one). Move stateless or nearly stateless services first, onto the demos VM if
  memory allows, or a second VM; pnit (spaCy, GLiNER, PyTorch) likely needs its own. Postgres
  last, self-hosted in compose or UpCloud's managed Postgres, and only once off-machine backups
  (`pg_dump`) and a tested restore are in place; then `pg_dump` and restore per app, with a
  short write freeze. Port Render-specific settings (e.g. gnfj's `FORWARDED_ALLOW_IPS`: behind
  Caddy, each app must trust its forwarded headers, as morsor had to) and custom domains.
- **Add recipes**
- **A demo of the brdzai terminal app**, in a terminal emulator in the web page: its own
  `go/brdzai-terminal`, beside the web app's `go/brdzai`, and both on the brdzai card. ttyd, in its
  own container on the demos VM with its own hostname behind Caddy (e.g.
  `brdzai-term-demo.carlschuyler.com`), serves the page (xterm.js) and starts the real native
  `brdzai` binary for each visitor, signed in as a guest (`BRDZAI_TOKEN`) against the brdzai demo.
  It runs only `brdzai`, never a shell. It needs a cap on sessions at once, an idle timeout, and
  memory and CPU limits per session (the demos VM's `mem_limit`s are still guesses). Pictures:
  brdzai gets a setting that forces iTerm2-style images, which xterm.js's image add-on can draw.
  Check that the add-on handles `doNotMoveCursor`. The card's "The demo is the web app" changes.
  Guest token: as for the web app, `go/brdzai-terminal` (a Cloudflare function) signs a one-time
  guest link with `MORSOR_GUEST_KEY` and redirects to the ttyd hostname with it in the URL; ttyd's
  `--url-arg` hands it to a startup script that trades it with the brdzai demo for a token, then
  runs `brdzai`. The key stays in Cloudflare; only visitors through the go page get in. brdzai's
  `/login/guest` answers with a cookie and a redirect, so it likely needs a form that returns the
  token itself.
