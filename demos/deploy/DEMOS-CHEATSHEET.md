# demos VM cheat sheet

For reading while signed in to the demos VM (`ssh demos`: root at 209.50.50.89). The redeploy script
copies this file to `~` there; the copy in the repo (`demos/deploy/`) is the one to edit.

## Where things are

- `/opt/demos`: everything. `compose.yaml`, `Caddyfile`, `.env` (secrets and image references; only
  here, never committed). Run every `docker compose` command from here: `cd /opt/demos`.
- The demos keep their data in memory. A restart reseeds them, so there is nothing to back up.

| Hostname | Service | Port |
|---|---|---|
| `morsor-demo.carlschuyler.com` | `morsor` | 8080 |
| `brdzai-demo.carlschuyler.com` | `brdzai` | 8080 |
| `brdzai-term-demo.carlschuyler.com` | `brdzai-terminal` (ttyd, from brdzai's image) | 7681 |
| `rovester-demo.carlschuyler.com` | `rovester` | 8000 |
| all of the above, HTTPS | `caddy` | 80, 443 |

## Everyday

```sh
cd /opt/demos
docker compose ps                          # what's running, since when
docker compose pull && docker compose up -d                  # newest images, restart what changed
docker compose pull brdzai && docker compose up -d brdzai brdzai-terminal   # just one app's image
docker compose logs -f --tail=100 brdzai   # follow one service's log (Ctrl-C to stop)
docker compose restart brdzai-terminal     # restart one service (same image, same config)
docker stats --no-stream                   # memory and CPU per container
```

`up -d` never pulls: after an app pushes a new image, `pull` first, or you restart the old one.

## After changing compose.yaml or Caddyfile

Edit them in the repo, then from `demos/deploy/` on your Mac:

```sh
scp compose.yaml Caddyfile demos:/opt/demos/
```

Then here:

```sh
docker compose up -d                          # applies compose.yaml changes
docker compose up -d --force-recreate caddy   # applies Caddyfile changes
```

Caddy must be recreated: `up -d` doesn't restart it when only the Caddyfile changed, and its mount of
that one file can keep showing it the old copy after `scp` replaces it.

## Certificates

Caddy gets them from Let's Encrypt by itself, once a hostname's DNS points here and the Caddyfile
names it.

```sh
docker compose logs --since=10m caddy | grep -i -e obtained -e error   # certificate progress
```

- "certificate obtained successfully": done.
- One failed attempt followed by "will retry" is normal; it retries every minute.
- A browser showing `ERR_SSL_PROTOCOL_ERROR` means Caddy has no certificate for that name. Usually
  it's running an old Caddyfile: recreate it as above.

## Is a service answering?

From inside Caddy's container, the way Caddy reaches it:

```sh
docker compose exec caddy wget -qO- http://brdzai-terminal:7681/ | head -c 200; echo
```

HTML back: it answers. "Connection refused": it isn't listening, even if `ps` says it's up.

Inside a container:

```sh
docker compose exec brdzai-terminal sh -c "ps -o pid,time,args; netstat -ltn"
```

The TIME column is CPU used. A process using about as much CPU as it has been up is spinning.

## The terminal demo (brdzai-terminal)

- One session per visitor, at most 4 at once, 20 minutes each.
- Each session runs the brdzai terminal client in its own JVM, started by ttyd through
  `/app/cli/guest-session`. Opening the page without a guest link shows a message and ends.
- A session stuck or left behind holds one of the 4 slots. `docker compose restart brdzai-terminal`
  ends them all.
- Stuck sessions: `for p in $(pgrep stty); do grep State /proc/$p/status; done` inside the container.
  `T (stopped)` is what the blank-screen bug looked like (see `TERMINAL-DEMO-SAGA.md`).

## Noise in the logs

Right after a new certificate, bots probe the name for `/.env`, `/.git/HEAD`, `/wp-admin/...` and the
like. New certificates are published in public logs, and scanners watch them. It's harmless: the apps
have no such files. Ignore it.

## Housekeeping

```sh
docker image prune -f      # remove images no container uses (old versions after pulls)
df -h /                    # disk space
```

Ubuntu installs security updates by itself (`unattended-upgrades`). Reboot when it asks
(`cat /var/run/reboot-required` exists): `reboot`; the containers come back by themselves.

## More

In the repo, `demos/deploy/`: `README.md` (setting up a server), `ADDING-A-DEMO.md`,
`TERMINAL-DEMO-SAGA.md`.
