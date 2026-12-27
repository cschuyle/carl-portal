# Roadmap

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
- **Retire the `cschuyle/cschuyle` profile README** (shown on github.com/cschuyle): its
  content clashes with this site. First peruse it for material worth absorbing into this site
  and elsewhere (bio, work specialties, API and data outlook, collections, the tech-stack
  journey, `TRAVELS.md`), then replace it with a pointer here.
