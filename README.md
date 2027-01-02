# Public-facing Me Portal

Static site built by `build.py` (Python, Jinja2, Markdown, YAML) into `public/`.

## Layout

- `content/home.md` — the About page's prose (`about.html`); the landing page (`index.html`) is the
  portfolio (Markdown with front matter)
- `data/cv/` — the CV's five versions (an HTML fragment and a PDF each), written elsewhere as
  `docs/cv-for-this-site.md` asks; the CV pages (`cv.html`, `cv-languages.html`, ...,
  `full-cv.html`) wrap them, and their PDFs are copied into `public/`. `make fetch-cv` replaces
  them (`FROM=<folder>` or `URL=<published set>`); `make publish-cv` puts a set on S3
- `data/facets.yaml` — the portfolio's focus vocabulary
- `data/map.yaml` — the project map (`map.html`): projects and how they relate; one without a
  portfolio card shows as "not quite ready"
- `data/tour.yaml` — the guided tour (`tour.html`): one story told step by step through the apps
- `templates/` — Jinja2 page templates
- `static/` — copied verbatim into `public/` (CSS, JS, `_headers`, `robots.txt`)
- `public/` — generated; committed; the deployed site
- `functions/` — Cloudflare Pages Functions (server-side routes), e.g. `functions/go/snooze-news.js`
- `lib/` — code shared by the functions (`guest-token.js`)

## Development

```
make dev       # ./run-dev.sh: build, serve http://127.0.0.1:8765/public/, rebuild and reload on change
make build     # uv run build.py
make check     # fail if public/ is stale
make test      # unit tests (pytest, and Node for functions/ and lib/)
make lint      # ruff
```

`uv run build.py --release` fails if any content is marked `draft: true` or contains `TODO`.

## Deploy

```
deploy/cloudflare.sh
```

Runs tests and lint, then a release build that must match the committed `public/` (no draft/TODO
content). Refuses uncommitted changes or a branch behind origin. Tags the commit
`release-v<version>`, pushes the tag and the branch; Cloudflare Pages deploys from GitHub
(build command empty, build output directory `public`). `make hooks` installs a pre-commit hook
that rejects commits while `public/` is stale.

Site: https://carlschuyler.com/ (the Pages project's own address, https://carl-portal.pages.dev/,
redirects there).

### One host: carl-portal.pages.dev redirects to carlschuyler.com

So search engines see one copy of the site (the pages' canonical links name carlschuyler.com
too). It's an account-level Bulk Redirect in Cloudflare, not part of this repo:

1. Cloudflare dashboard, the account (not the zone) → **Bulk Redirects** → **Create Bulk
   Redirect List**, content type Redirect. Its name takes letters, digits and underscores only
   (e.g. `pages_dev_to_domain`). One entry:
   - Source URL `carl-portal.pages.dev`, target URL `https://carlschuyler.com`, status **301**
   - Ticked: **Preserve query string**, **Subpath matching**, **Preserve path suffix** (so
     `/map.html#moocho` and `/go/brdzai` land on the same page)
   - Not ticked: **Include subdomains**, so preview deployments
     (`<hash>.carl-portal.pages.dev`) still work
2. **Bulk Redirects** → **Create Bulk Redirect Rule** on that list, enabled. The rule's name is
   only a label (hyphens are fine).
3. Check: `curl -sI https://carl-portal.pages.dev/map.html | grep -iE '^(HTTP|location)'`
   shows `301` and `location: https://carlschuyler.com/map.html`.

## GitHub org profile

The `carlschuyler` GitHub org's profile page (https://github.com/carlschuyler) points visitors
to this site. It comes from the public repo `carlschuyler/.github` (file `profile/README.md`),
checked out alongside this one as `../carlschuyler-github`. Change it there if this site's URL
changes.

## Guest links into other apps

A portfolio card can offer "Try it as a guest": a link to `/go/<app>` on this site, served by a Pages
Function that redirects into the app with a short-lived signed token. No shared key ever appears in a
page or a URL; a copied link expires in 60 seconds and works once. Anyone who can reach this site can
still get in as a guest: the token proves the visit came through here, not who the visitor is.

Currently:

| App         | Function                        | Variables                                      |
|-------------|---------------------------------|------------------------------------------------|
| Snooze News | `functions/go/snooze-news.js`   | `SNOOZE_NEWS_GUEST_SECRET`, `SNOOZE_NEWS_URL`  |
| gnfj        | `functions/go/gnfj.js`          | `GNFJ_GUEST_SECRET`, `GNFJ_URL` (`https://gnfj.com`) |
| Morsor   | `functions/go/morsor.js`        | `MORSOR_GUEST_KEY`, `MORSOR_URL` (`https://morsor-demo.onrender.com`); its token lasts 5 minutes, as the demo may be waking up |
| brdzai      | `functions/go/brdzai.js`        | `MORSOR_GUEST_KEY` (morsor's: brdzai signs guests in through the morsor demo), `BRDZAI_URL` (the brdzai demo's URL); 5 minutes, as for morsor |
| brdzai terminal | `functions/go/brdzai-terminal.js` | `MORSOR_GUEST_KEY` (as for brdzai), `BRDZAI_TERMINAL_URL` (the brdzai terminal demo's URL, `https://brdzai-term-demo.carlschuyler.com`); 5 minutes, as for brdzai |
| Rovester    | `functions/go/rovester.js`      | `MORSOR_GUEST_KEY` (one key for the demo suite), `ROVESTER_URL` (`https://rovester-demo.onrender.com`); 5 minutes, as for morsor |

### Setup (per app)

1. Generate a shared secret:

   ```
   openssl rand -base64 32
   ```

   Use the string as-is (its UTF-8 bytes are the HMAC key; don't base64-decode it). Keep it out of the
   repo, the pages and client-side JS.

2. In Cloudflare: Workers & Pages → carl-portal → Settings → Variables and Secrets, for Production
   (and Preview, if wanted):

   | Name                       | Type   | Value                                  |
   |----------------------------|--------|----------------------------------------|
   | `SNOOZE_NEWS_GUEST_SECRET` | Secret | the string from step 1                 |
   | `SNOOZE_NEWS_URL`          | Text   | `https://snooze.news` (no trailing `/`) |

   Without them the route answers 503 ("Guest access isn't available right now"). Variables take effect
   on the next deployment.

3. Give the app the same secret in its own configuration (see "What the app must do" below).

4. After deploying, check:

   ```
   curl -s -o /dev/null -D - https://carlschuyler.com/go/snooze-news
   ```

   Expect `302`, `Cache-Control: no-store`, and a `Location: https://snooze.news/login/guest?t=...`
   whose `t=` differs on every call. A `503` means the variables are missing from this deployment.
   Use a GET as above, not `curl -I`: the function answers only GET, so a HEAD request falls through
   to the static site and answers 200, which proves nothing.

To add another app: copy `functions/go/snooze-news.js` to `functions/go/<app>.js` with its own pair of
variables, set them as in step 2, and add `guest: go/<app>` to its card in `data/portfolio.yaml`.

Rotating a secret: change it here and in the app at the same time; tokens in flight (60 s at most)
fail.

### What the app must do

The redirect goes to `<APP_URL>/login/guest?t=<payload>.<sig>`, built per click (`lib/guest-token.js`):

- `payload` = base64url of the JSON `{"exp": <unix seconds, now + 60>, "nonce": "<16 random bytes, base64url>"}`
- `sig` = base64url of HMAC-SHA256(key = UTF-8 bytes of the secret, data = ASCII bytes of `payload`)
- base64url is RFC 4648 §5 (`-` and `_`), with `=` padding stripped

Nothing about the visitor is sent. The app must:

1. Hold the same secret, in its server-side configuration only.
2. Recompute `sig` over `payload` and compare in constant time; reject on mismatch.
3. Decode `payload` and reject if `exp` is in the past (allow a few seconds of clock skew).
4. Reject a `nonce` it has seen before (remember nonces at least until their `exp` passes).
5. Then sign the visitor in as a guest (Snooze News asks for their name first), and drop any older
   guest entry point (e.g. a fixed `?guest=<key>` link).

#### Testing the app's token check

**Who this is for:** whoever builds the app's side (the code behind `/login/guest`). Nothing to do on
this site: `tests/guest-token.test.js` already checks that the portal produces exactly this token.

**What to do:** add a unit test to the app's token check, using this known-good token. It was made by the
portal's code and checked independently, so if the app's check disagrees, the app's check is wrong.

| Input                | Value                                                       |
|----------------------|-------------------------------------------------------------|
| secret               | `test-secret`                                               |
| token (the `t=` value) | `eyJleHAiOjE3NjcyMjU2MDAsIm5vbmNlIjoiQUFBQUFBQUFBQUFBQUFBQUFBQUFBQSJ9.ILk6ePKVRHKiAs_XP_8vnyePDyGcDSfNnjRfIFK8CU0` |
| claims inside it     | `{"exp":1767225600,"nonce":"AAAAAAAAAAAAAAAAAAAAAA"}`; `exp` is 2026-01-01 00:00:00 UTC |

The test should assert:

1. With the clock set before `exp` (e.g. `1767225500`), the token is accepted.
2. With the clock after `exp` plus the allowed skew, it's rejected as expired.
3. With any one character of the token changed, it's rejected. Include the last character: it carries
   2 unused bits, so a check that base64-decodes `sig` before comparing can miss that change. Compare
   the encoded strings (recompute `sig`, base64url it, compare in constant time).
4. With a secret other than `test-secret`, it's rejected.
5. Accepted the first time, rejected the second (same nonce).

The test needs the app's check to take the current time as an input (or a clock it can fake), since this
token's `exp` is in the past.
