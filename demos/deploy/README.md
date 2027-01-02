# Guest demos server

morsor, brdzai (its web app and its terminal client) and Rovester demos on one VM: `compose.yaml` runs them behind Caddy, which
routes by hostname and gets the HTTPS certificates. The demos keep everything in memory, so
the server holds no data worth backing up: these files and `.env` are all there is.

| Hostname                         | Container      |
|----------------------------------|----------------|
| `morsor-demo.carlschuyler.com`   | `morsor:8080`  |
| `brdzai-demo.carlschuyler.com`   | `brdzai:8080`  |
| `brdzai-term-demo.carlschuyler.com` | `brdzai-terminal:7681` (ttyd, from brdzai's image) |
| `rovester-demo.carlschuyler.com` | `rovester:8000`|

## Setting up a server

1. Create an Ubuntu LTS VM (4 GB) with your SSH public key. In its firewall allow only 22, 80
   and 443 (TCP), and 443 UDP.

   On UpCloud, from the command line with `upctl` (`brew tap UpCloudLtd/tap && brew install
   upcloud-cli`; other platforms: https://github.com/UpCloudLtd/upcloud-cli/releases):

   ```sh
   upctl account login --with-token   # an API token made in the UpCloud console; kept in the keychain
   upctl account show                 # check it works
   upctl zone list                    # pick a zone, e.g. us-chi1
   upctl server plans                 # find the 4 GB plan's name
   upctl server create --hostname demos --zone us-chi1 --plan <plan> \
     --ssh-keys ~/.ssh/upcloud_ed25519.pub --wait
   ```

   The default OS is Ubuntu Server 24.04 LTS, which signs in by SSH key only. For another,
   pass `--os` with a template's title (`upctl storage list --public --template`).

   Its public IPv4 address: `upctl server show demos`. Then, in `~/.ssh/config`, so that
   `ssh demos` (and the commands below) reach it as root:

   ```
   Host demos
     HostName <IP>
     User root
     IdentityFile ~/.ssh/upcloud_ed25519
     IdentitiesOnly yes
     AddKeysToAgent yes
     UseKeychain yes
   ```

   Without that: `ssh -i ~/.ssh/upcloud_ed25519 root@<IP>`.
2. DNS, in the Cloudflare dashboard: **carlschuyler.com → DNS → Records → Add record**, four
   times:

   | Type | Name            | IPv4 address          | Proxy status              | TTL  |
   |------|-----------------|-----------------------|---------------------------|------|
   | A    | `morsor-demo`   | the VM's public IPv4  | **DNS only** (grey cloud) | Auto |
   | A    | `brdzai-demo`   | same                  | DNS only                  | Auto |
   | A    | `brdzai-term-demo` | same               | DNS only                  | Auto |
   | A    | `rovester-demo` | same                  | DNS only                  | Auto |

   The IP: `upctl server show demos`, or the `HostName` in `~/.ssh/config`. Optionally the
   same four names as `AAAA` records with the VM's public IPv6.

   DNS only, so browsers reach the VM directly and Caddy gets its own certificates from
   Let's Encrypt. Proxied (orange cloud) would need SSL/TLS mode **Full (strict)** to avoid
   redirect loops, and gains little here.

   Check that the names resolve before starting Caddy (it needs them for its certificates):

   ```sh
   dig +short morsor-demo.carlschuyler.com brdzai-demo.carlschuyler.com brdzai-term-demo.carlschuyler.com rovester-demo.carlschuyler.com
   ```

   Each should print the VM's IP.
3. On the VM:

   ```sh
   apt-get update && apt-get install -y docker.io docker-compose-v2
   sed -i 's/^#\?PasswordAuthentication .*/PasswordAuthentication no/' /etc/ssh/sshd_config && systemctl reload ssh
   mkdir -p /opt/demos
   ```

   Ubuntu installs `unattended-upgrades` by default, for security updates.
4. On your machine, from `demos/deploy/` in this repo (where this README is):
   `scp compose.yaml Caddyfile env.example demos:/opt/demos/`
5. On the VM, in `/opt/demos`: `cp env.example .env`, fill it in, and if the images are
   private, `docker login` to their registry. Then `docker compose up -d`.
6. Check each hostname in a browser, then point the site's `MORSOR_URL`, `BRDZAI_URL`,
   `BRDZAI_TERMINAL_URL` and `ROVESTER_URL` (Cloudflare Pages settings) at them.

### Redeploying latest demo app images

After an app's image script pushes a new image:

```sh
ssh demos 'cd /opt/demos && docker compose pull && docker compose up -d'
```
Or run `redeploy-latest-images.sh` (here): the same, and it also copies `DEMOS-CHEATSHEET.md` to `~` on
the VM, for reading while signed in there.

Adding a demo: `ADDING-A-DEMO.md`. The terminal demo's setup troubles and their fixes:
`TERMINAL-DEMO-SAGA.md`.

## Updating

After changing `compose.yaml` or `Caddyfile` here, `scp` them over first. Logs:
`ssh demos 'cd /opt/demos && docker compose logs -f --tail=100 <service>'`.


