---
name: publish-snapshot
description: Prepare one of the portfolio's project repos for its public copy in the carlschuyler GitHub org, and publish a snapshot of it - harden the tree, bring the README and docs up to the public rules, then publish one commit with publish-snapshot. Use when the user asks to publish, republish or snapshot a project repo, or to make one ready for the public.
---

# Publish a snapshot

Each project keeps its private repo. The public copy is `carlschuyler/<repo>`: one commit per
publish, made by `publish-snapshot` (in `~/Yew/cschuyle-bin`; `publish-snapshot --help`) from
the repo's committed `.publish` file. Private history never reaches it.

Do only the steps the user asked for. Commit, push, publish and change GitHub settings only
with the user's go-ahead for that specific step.

## 1. Harden the tree

Work through `HARDEN-BEFORE-PUBLICIZING.md` (in this repo) on the project. The snapshot carries
the tree, not the history, so the history items (3, 5, 6) shrink to: the tree at the published
commit, plus rotating any secret that was ever committed. Report findings; fix only what the
user agrees to.

- `LICENSE`: MIT, `Copyright (c) <years> Carlton Schuyler`. License field in the build file.
- `THIRD-PARTY-NOTICES.md` when the tree bundles others' code or data.
- `.publish`: `remote git@github.com:carlschuyler/<repo>.git`, then one `exclude` per path
  that stays private (usually `AGENTS.md`, `CLAUDE.md`, `ROADMAP.md`).
- My name and handles stay out of every published file: code, tests, examples, configs and
  docs alike. That means `cschuyle` (my username, and so part of my bucket, account and host
  names, e.g. `cschuyle-trippypix`), `carl`, `Carlton Schuyler`, `schuyler`, `dragnon` and my
  email addresses. Use placeholders: `my-bucket`, a neutral region such as `eu-west-1`, users
  `alice` and `bob`, `you@example.com`. Find them with
  `git grep -n -i -E 'cschuyle|carl|schuyler|dragnon' -- ':!cschuyle-private'`.
  Exceptions: the copyright line in `LICENSE`, and copyright, trademark or authorship notices
  the project shows its users (e.g. "Photos © Carlton Schuyler").
- `cschuyle-private/`: a folder for anything else that stays private (runbooks with real
  account names, hosts, policies). `publish-snapshot` never publishes it, in any repo. When such
  a document is needed publicly, move it there and write a generic version in `docs/`: how the
  project is designed to run and how to set it up, with placeholders instead of anything that
  could be exploited.

## 2. README and docs

There is one README: the private repo's README is the public one, so it follows these rules.

**README.md** is short, for engineers and technical managers: not too technical.

- **What it is**: what it does and for whom, in a few sentences. A screenshot if the project
  has a UI (if the portfolio has an image of it, it's in this repo at
  `static/img/projects/<slug>.webp`; copy it into the project's `docs/`). A link to the live demo if there is one.
- Optional, short: **Motivation**, **History**, **Fun facts**.
- A row of badges under the title (shields.io): license, main language and version, main
  framework or platform, live demo. A CI status badge only if the public repo runs CI. Nothing
  that tracks visitors.
- Links to the docs below, one line each. No setup, commands or internals in the README itself.

**docs/** holds everything else, one topic per file, linked from the README.

- `docs/DEVELOPERS.md` (always): running it locally, tests, configuration, how it deploys
  (generically: the platform and the steps, not my hosts or credentials).
- Others as the project needs (e.g. `docs/ARCHITECTURE.md`, `docs/API.md`, `docs/DATA.md`).

**Both** are written for strangers: no assumed context. No private references: no private repos,
code names of other projects, local paths (`../<repo>-prod`), hostnames, IPs or ports of real
machines, or private links (claude.ai artifacts, private docs). Links to other projects go to
their public copies or their sites. Exception: Morsor, the family name of the related projects,
may appear (e.g. `MORSOR_GUEST_KEY`, the demo suite's shared key).

## 3. Publish

1. The user commits (or asks you to commit) the changes in the private repo.
2. `publish-snapshot --dry-run` in the project; show the user the file list, the commit, the
   version and the drafted release notes.
3. With the go-ahead, `publish-snapshot`. It takes the version from the commit's
   `release-v<version>` tag (or makes one), tags the commit `RELEASE-<version>`, opens the notes
   drafted from the commit subjects in the user's editor, and puts them at the top of
   `RELEASE_NOTES.md` (public copy, and a commit here) and in a GitHub Release. The user reviews
   the notes: nothing private in them. It pushes nothing here; the user pushes the notes commit
   and tags (`git push --follow-tags`).
4. First publish only, each with the go-ahead: create `carlschuyler/<repo>` beforehand
   (`gh repo create carlschuyler/<repo> --private --disable-wiki --description "..."`); after
   reviewing it, make it public and turn on secret scanning, push protection, Dependabot alerts
   and private vulnerability reporting (commands in `HARDEN-BEFORE-PUBLICIZING.md` item 9).
5. Add `repo: https://github.com/carlschuyler/<repo>` to the project's entry in
   `data/portfolio.yaml`.
