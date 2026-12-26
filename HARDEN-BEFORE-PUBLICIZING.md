# Harden before publicizing

Checklist for making a project repo public.

## 1. License

Decided: MIT for every repo (copyright line: `Copyright (c) <years> Carlton Schuyler`).

- `LICENSE` at the root of each repo, with the copyright line.
- License field in build files (`pyproject.toml`, `package.json`, Gradle POM metadata).
- Assets not made by me (screenshots, fonts, icons, sample data) may carry their own terms: list them in `NOTICE` or a credits file.

## 2. Dependency licenses

- Python: `uvx pip-licenses`. JS: `npx license-checker --summary`. Gradle: `com.github.jk1.dependency-license-report` plugin.
- Flag GPL/AGPL, no-license, and vendored code missing its notice.
- Copied-in code (StackOverflow is CC BY-SA, other repos).

## 3. History scan

- Secrets: `gitleaks detect` and `trufflehog git file://. --only-verified` across all branches and tags, not just HEAD.
- PII and profanity: grep full history (`git log -p --all | grep -iE '…'`) for my email, phone, home address, family names, internal hostnames/IPs, swear words.
- Commit metadata: author emails, commit messages, branch and tag names.
- Large/binary blobs: `git rev-list --objects --all` + `git cat-file --batch-check` to find stray DB dumps, `.env`, backups, screenshots.

## 4. Production attack surface

- Deploy scripts: hostnames, SSH users/ports, NAS paths, tunnel/zone IDs, admin URLs.
- Dockerfiles, compose files, reverse-proxy configs: internal ports, admin endpoints protected only by obscurity.
- Auth bypasses or debug flags disabled only by a production env var.

## 5. Rotate any secret ever committed

Even if scrubbed. Once public, assume the history has been cloned.

## 6. Publish fresh rather than flipping private to public

Squash to a new single-commit repo, or rewrite with `git filter-repo`. GitHub keeps orphaned commits, PR refs and forks reachable by SHA after a rewrite. Make the repo public only after the rewrite.

## 7. GitHub-side content

Issues, PRs, PR comments, wiki, Releases (attached binaries), Actions logs and artifacts, Packages/GHCR images, repo secret/variable names. Only secret values stay hidden once public.

## 8. Harden CI before it's public

Fork PRs can trigger workflows; `pull_request_target` plus self-hosted runners is a classic way in. No self-hosted runners on public repos, minimal `permissions:`, pin actions to SHAs.

## 9. Repo settings

Secret scanning + push protection, Dependabot alerts, branch protection on main, private vulnerability reporting. `SECURITY.md` with a contact alias, not personal email.

    gh repo edit carlschuyler/REPO --visibility public --accept-visibility-change-consequences
    gh api -X PATCH repos/carlschuyler/REPO \
      -f 'security_and_analysis[secret_scanning][status]=enabled' \
      -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'
    gh api -X PUT repos/carlschuyler/REPO/vulnerability-alerts
    gh api -X PUT repos/carlschuyler/REPO/private-vulnerability-reporting

## 10. Commit identity going forward

`user.email` = GitHub noreply address; enable "Block command line pushes that expose my email".

## 11. Dependency CVEs

Lockfiles show what's exploitable. `npm audit` / `pip-audit`; patch first.

## 12. Prevent future leaks

gitleaks pre-commit hook or CI step in each repo; review `.gitignore`.

## 13. Content naming other people

Data files, fixtures, CV/portfolio content naming employers, clients or real people: confirm I'm allowed to publish it.

## 14. Docs

README per repo: personal project, its state, whether contributions are taken. Check README and portal don't link to private repos (they'll 404).
