# Adding a demo

How a new app becomes a guest demo on the demos VM, with a "Try it" button on carlschuyler.com. Four
parts: the app, the VM, DNS, the site. Below, `<app>` is the app's short name (e.g. `rovester`) and
`<APP>` its upper-case prefix (e.g. `ROVESTER`).

## How a visit works

1. The visitor clicks "Try it" on a portfolio card: a link to `https://carlschuyler.com/go/<app>`.
2. That's a Cloudflare Pages Function in this repo (`functions/go/<app>.js`). It makes a guest token,
   signed with a secret and good for a few minutes and one use, and redirects to the demo with it.
3. The demo, on the VM behind Caddy at `<app>-demo.carlschuyler.com`, checks the token and signs the
   visitor in as a guest.

The demos share one secret, `MORSOR_GUEST_KEY`, because they sign guests in through the morsor demo
(brdzai does) or trust the same key (Rovester does). A demo unrelated to morsor could have its own
secret instead; README's "Guest links into other apps" describes that setup.

## 1. The app

What the app needs before it can be a demo here:

- **A demo mode** (e.g. `<APP>_DEMO=true`): made-up data, kept in memory, reseeded on start. The VM
  keeps nothing, so nothing there needs a backup.
- **A guest sign-in** that checks the token: README, "What the app must do". For a token signed with
  `MORSOR_GUEST_KEY`, the app needs that key in its settings too.
- **An image in a registry**, pushed by the app's deploy (ici: `ici image`). Note the image reference,
  e.g. `docker.io/<user>/<app>:latest`.
- **Forwarded headers**, if it cares whether it's served over HTTPS. Caddy talks to it over plain HTTP
  and sends `X-Forwarded-Proto`. Morsor needed `SERVER_FORWARD_HEADERS_STRATEGY: native`, or CORS
  refused the browser's requests.

## 2. The VM: compose.yaml, Caddyfile, env

In `demos/deploy/`:

**`compose.yaml`**: a service, following the others:

```yaml
  <app>:
    image: ${<APP>_IMAGE:?set in .env}
    restart: unless-stopped
    environment:
      <APP>_DEMO: "true"
      MORSOR_GUEST_KEY: ${MORSOR_GUEST_KEY:?set in .env}
    mem_limit: 512m
```

- Add it to Caddy's `depends_on`.
- Set `mem_limit` so everything still fits in the VM's 4 GB. Check with `docker stats --no-stream`.
- A JVM app: also `JAVA_TOOL_OPTIONS: -XX:MaxRAMPercentage=75`, so its heap fits inside the limit.
- Other demos reach it by service name (`http://<app>:<port>`), not by its public hostname.

**`Caddyfile`**: a site:

```
<app>-demo.carlschuyler.com {
	encode zstd gzip
	reverse_proxy <app>:<port>
}
```

**`env.example`**: `<APP>_IMAGE=`, and any other setting the app needs.

**`README.md`**: the hostname in the table at the top, and in the DNS table and `dig` line.

## 3. DNS, in Cloudflare

Before Caddy can get a certificate, the name has to point at the VM.

1. Cloudflare dashboard → **carlschuyler.com** → **DNS** → **Records** → **Add record**:

   | Type | Name | IPv4 address | Proxy status | TTL |
   |---|---|---|---|---|
   | A | `<app>-demo` | 209.50.50.89 (`upctl server show demos`) | **DNS only** (grey cloud) | Auto |

   DNS only, so browsers reach Caddy directly and Caddy gets its own certificate. Proxied (orange
   cloud) would put Cloudflare's certificate in front and need SSL/TLS mode Full (strict).

2. Check it resolves, from your Mac:

   ```sh
   dig +short <app>-demo.carlschuyler.com
   ```

   It should print the VM's IP. Don't go on until it does: Let's Encrypt checks the name.

## 4. Start it on the VM

From `demos/deploy/` on your Mac:

```sh
scp compose.yaml Caddyfile env.example demos:/opt/demos/
ssh demos
```

On the VM:

```sh
cd /opt/demos
nano .env                                     # add <APP>_IMAGE=... and the app's other settings
docker compose pull <app>
docker compose up -d                          # starts the new service
docker compose up -d --force-recreate caddy   # Caddy reads the new Caddyfile
docker compose logs --since=5m caddy | grep -i <app>-demo | grep -i -e obtained -e error
```

Wait for "certificate obtained successfully". One failed attempt then "will retry" is normal. Then
open `https://<app>-demo.carlschuyler.com`.

If it answers 502, the service isn't listening. See the cheat sheet, "Is a service answering?".

## 5. The site

In this repo:

1. **`functions/go/<app>.js`**: copy `functions/go/rovester.js`, and change `ROVESTER_URL` to
   `<APP>_URL`. Also change the redirect's path if the app's guest sign-in isn't `/login/guest?t=`.
2. **`data/portfolio.yaml`**: on the app's card, `status: demo`, and either `guest: go/<app>` or, for
   more than one button:

   ```yaml
       guests:
         - label: Try the Web App
           path: go/<app>
   ```

3. **README**, "Guest links into other apps": a row for the app in the table.
4. **Cloudflare Pages variables**: Workers & Pages → **carl-portal** → **Settings** → **Variables and
   Secrets** → Production:

   | Name | Type | Value |
   |---|---|---|
   | `<APP>_URL` | Text | `https://<app>-demo.carlschuyler.com` (no trailing `/`) |

   `MORSOR_GUEST_KEY` is there already; it must equal the one in the VM's `.env`. Variables take
   effect on the next deployment of the site.

5. Build, test and deploy the site as usual (README, "Deploy").
6. Check the redirect. Use a GET, not `curl -I`: the function answers only GET.

   ```sh
   curl -s -o /dev/null -D - https://carlschuyler.com/go/<app>
   ```

   Expect `302`, with a `Location:` at the demo and a `t=` that changes every call. A `503` means the
   Pages variables are missing from this deployment.

7. Click the card's button on the live site, and sign in as a guest.

## Checklist

- [ ] App: demo mode, guest sign-in, image pushed
- [ ] `compose.yaml` service, Caddy `depends_on`, memory limit
- [ ] `Caddyfile` site
- [ ] `env.example`, README tables
- [ ] Cloudflare DNS A record, DNS only; `dig` answers
- [ ] Files copied to the VM, `.env` filled in, `up -d`, Caddy recreated, certificate obtained
- [ ] `functions/go/<app>.js`, portfolio card, README guest-links row
- [ ] Cloudflare Pages `<APP>_URL`; site deployed; `curl` shows 302; the button works
