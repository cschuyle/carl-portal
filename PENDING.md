# Pending: repos the portfolio mentions that aren't public yet

The development and operational toolkits on the portfolio page describe tools from three repos
that have no public copy in the `carlschuyler` GitHub org. Each such tool carries a "soon" pill
(`<span class="badge badge-soon">soon</span>` in `data/portfolio.yaml`); remove it once the
tool's repo is published.

| Repo | Where it is now | Tracked files | `LICENSE` | `.publish` |
|---|---|---|---|---|
| cschuyle-bin | private, `cschuyle/cschuyle-bin` | 79 | no | no |
| machine-setup | private, `cschuyle/machine-setup` | 68 | no | no |
| machine-rc | private, `cschuyle/machine-rc` | 15 | no | no |

All three: gitleaks finds nothing in the working tree. History needn't be scanned:
`publish-snapshot` publishes a tree, not history. Follow `HARDEN-BEFORE-PUBLICIZING.md` for
the rest (MIT `LICENSE`, repo settings).

## cschuyle-bin: publish only what the page mentions

Mentioned on the page: `ici`, `publish-snapshot`, `code-quality`, `bash-cc`, `dus`, `space`,
`ddf`, `config-get`, `tarsync`, `verify-exfat-filenames`, `spread-dir`, `pdfmultigrep`,
`flight-itinerary-formatter`, `stressian`, `mkpass`, `brief-whois`, and the "small line
filters": `split-lines`, `unshuffle-lines`, `cut-first`, `just-the-meat`.

Also needed with them:

- `stressian.py`: `stressian` runs it.
- `ici-test`, `publish-snapshot-test`: their tests.
- `split-lines-test-data/`: presumably `split-lines`'s test data.
- `space` runs `dus`; `ddf` uses `config-get` when present; `spread-dir` uses `dus` when present.
  All three are in the list above.

None of the mentioned scripts contains private paths, IPs or a personal email address.

Leave out whatever the page doesn't mention, and in any case: `AGENTS.md`, `CLAUDE.md`,
`ROADMAP.md`, `.cursor/`, `.idea/`, `README-gitlab-scripts.md`, `gitlab-repo-overseer`,
`reponalysis`, `ssh-to`, `mount-mint-synology`, `ls-shared-folders.sh`.

Blockers:

1. `publish-snapshot` only excludes. Publishing ~20 of 79 files means ~35 `exclude` lines, and
   every new script is public unless someone remembers to exclude it. An `include` directive
   (publish only what's listed) would make private the default.
2. `README.md` documents every script, private ones included (e.g. `ssh-to`'s
   `DRAGNON_<NAME>_IP`, `mount-mint-synology`). `publish-snapshot` can't edit a file on its way
   out, so the public copy needs its own README, or the README is split.

Unknown: what `test-data/`, `test-source-1/` and `test-source-2/` are for. No script names them.

## machine-setup: private details in tracked files

- `docs/wsl.md`: two LAN addresses and the share name.
- `docs/synology.md`: `/volume1/...` home paths and a cron line.
- `profiles/my-data-client.*`: names the private `dragnon-config` repo and the Synology
  IP/port/password variables (names only, no values).
- `gar/gar`, `gar/AGENTS.md`: mention the `dragnon` role and `DRAGNON_SYNOLOGY_IP`. Names
  only; probably fine.
- `docs/mac.md`, `docs/linux.md`: personal setup notes; read before publishing.

## machine-rc: the most exposed

- `README.md` (line 38) and `rc.sh` (line 56): personal email address.
- `platform/synology.sh`: aliases that show the NAS folder layout.
- `platform/mac.sh` (line 29): a hardcoded home-directory path.
- `shared.sh`: sources the private `dragnon-config` repo (path only).

A snapshot can only leave whole files out, so scrubbing these means editing the private repo
(or excluding the files).

## Decisions open

1. cschuyle-bin: add `include` to `publish-snapshot`, or a `.publish` of excludes?
2. cschuyle-bin's README: a separate public README, or split the existing one?
3. machine-setup and machine-rc: scrub and publish whole, or exclude the files above?
4. `test-data/`, `test-source-1/`, `test-source-2/`: which tests use them?
