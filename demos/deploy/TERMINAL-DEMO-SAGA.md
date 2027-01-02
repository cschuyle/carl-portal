# The terminal demo saga (2 January 2027)

Getting the brdzai terminal demo to run in a browser, at `brdzai-term-demo.carlschuyler.com`. It's the
brdzai terminal client, a JVM program, run per visitor by ttyd (a browser terminal) in brdzai's own
image, behind Caddy on the demos VM. The design was fine. What took the morning was seven problems,
each hidden behind the one before it. Here they are in the order they turned up: each with what it
looked like, how it was found, what caused it, and the fix.

## 1. The image build failed on Gradle's cache lock

**Symptom.** brdzai's deploy stopped at the image build:
`Timeout waiting to lock journal cache (/root/.gradle/caches/journal-1). It is currently in use by
another process.`

**Cause.** The Dockerfile keeps Gradle's downloads in a BuildKit cache mount
(`--mount=type=cache,target=/root/.gradle`), shared by every build on the machine. Two builds used it at
the same moment, and the second gave up waiting for Gradle's lock inside it. Which other build that was
never came out.

**Fix.** `sharing=private` on the mount: a build that finds the cache in use gets its own copy, instead
of waiting or failing. The worst case is downloading again. (`locked` would make the second build wait
instead, which is the thing to avoid.) ici's `--lint` now flags cache mounts without it, and `--fix`
adds it.

## 2. ERR_SSL_PROTOCOL_ERROR: Caddy was running its old config

**Symptom.** The browser: "This site can't provide a secure connection … sent an invalid response".
`curl`: `tlsv1 alert internal error`. The other demos worked.

**Found by.** DNS resolved to the VM, so it wasn't DNS. That alert is what Caddy sends for a name it
has no certificate for. The Caddyfile on the VM did name the site, but Caddy's log never mentioned it.

**Cause.** `docker compose up -d` recreates a container only when its compose settings or image
changed. A changed Caddyfile is neither, so Caddy kept running the config it started with. And Caddy
mounts that single file, so after `scp` replaces it, the container can even keep seeing the old copy.

**Fix.** `docker compose up -d --force-recreate caddy` after every Caddyfile change. It's in the cheat
sheet.

## 3. "ttyd: executable file not found": the VM had the old image

**Symptom.** Starting the terminal service failed: `exec: "ttyd": executable file not found in $PATH`.

**Cause.** ttyd went into brdzai's image in the commit that added the demo. The VM still had the image
from before it, because `up -d` starts from the images already there and never pulls.

**Fix.** `docker compose pull`, then `up -d`. The redeploy script does both.

## 4. Let's Encrypt refused once, then gave the certificate

**Symptom.** Caddy's log: the challenge passed (`"authz_status":"valid"`), then issuing failed with
`403 … authorizations for these identifiers not valid`, and "will retry".

**Cause.** Unknown. The check had just passed, so the refusal contradicts itself: most likely a hiccup
at Let's Encrypt. Nothing was changed.

**Fix.** None needed: Caddy's retry a minute later got the certificate.

**Side note.** Within seconds of the certificate, bots were probing the name for `/.env`,
`/.git/HEAD`, `/backup.sql` and the like. New certificates go into public Certificate Transparency
logs, which scanners watch. Harmless; expect it for every new name.

## 5. 502: ttyd spun forever and never listened

**Symptom.** HTTP 502. Caddy: `dial tcp …:7681: connect: connection refused`. The container was "Up",
not restarting, and its log was empty.

**Found by.**
- `ps` inside the container: ttyd had used 3 minutes 51 seconds of CPU in about 3 minutes up. It was
  spinning at full CPU.
- `netstat -ltn`: nothing on 7681.
- The empty log mattered: ttyd prints its banner first thing, so it was stuck before even that.
- **A wrong theory, first.** Recent Docker gives containers a huge open-file limit, which makes some
  network libraries spin at startup. `ulimit -n` said 1024, a normal value. Wrong.
- **A ttyd run by hand** inside the same container, on a spare port (7682) with full logging: it
  started and listened within a millisecond. So the binary was fine.
- **The same, with the demo's exact options:** hung, printing nothing.
- **Bisecting:** one run per option, each limited with `timeout 5`. Every `--client-option=key=value`
  hung; every other option was fine.

**Cause.** ttyd 1.7.7 loops forever on the `--client-option=key=value` form (the `=` form of `-t`).
Why exactly is from memory of ttyd's source, not checked against 1.7.7's code: it steps back one
argument to read the `key=value` it expects as a separate word, lands on the option itself, and reads
it again, forever.

**Fix.** Pass each as two words in `compose.yaml`: `-t`, then `titleFixed=brdzai`. Tested first by
hand on the spare port.

## 6. A blank screen with a cursor: the client was stopped by job control

**Symptom.** The terminal opened in the browser, showing only a cursor in the top left. Still blank
after a minute.

**Found by.**
- The page didn't show the "opens from a guest link" message, so the guest link had passed
  `guest-session`'s check.
- `ps`: the client's JVM had used 1 second of CPU and was idle. It had a child, still there:
  `/bin/stty -echo -icanon min 0`. That's JLine, the client's terminal library, putting the terminal
  into keystroke-at-a-time mode. It should exit at once.
- `/proc/<pid>/status` said `State: T (stopped)`, and `/proc/<pid>/wchan` said `do_signal_stop`. So
  it was stopped by a signal, not waiting for anything.

**Cause.** `guest-session` starts the client under `timeout`, for the 20-minute limit. GNU `timeout`
puts itself and its command in a new process group. The terminal's foreground group is still
`guest-session`'s, so to the terminal, the client is a background job. A background job that changes
the terminal's settings gets SIGTTOU, which stops it: that's the same rule that stops a backgrounded
`vim` in a shell. So `stty` stopped, and the client waited for it forever.

**Fix.** `timeout --foreground`, which exists for exactly this: the command keeps the terminal. First
checked that the image's `timeout` is GNU's (`/bin/coreutils`; busybox's has no `--foreground`).

**Status when this was written.** The fix is committed in brdzai (`17be832`). It takes effect with
the next brdzai image, after a deploy and then `docker compose pull && docker compose up -d
brdzai-terminal` on the VM. It hasn't been seen working end to end yet.

## 7. Closed tabs left sessions behind

**Symptom.** After closing the stuck tab and opening a new one, there were two stopped `stty`
processes: the old session was still alive.

**Cause.** When a tab closes, ttyd sends the session a hangup. A stopped process doesn't act on it
until it's continued, so the stuck session stayed, holding one of the demo's 4 session slots.

**Fix.** `docker compose restart brdzai-terminal` cleared them. With problem 6 fixed, sessions
shouldn't stop in the first place.

## What to take from it

- **`up -d` applies less than it looks like.** It doesn't pull images, and it doesn't restart Caddy
  for a Caddyfile change. Pull first; recreate Caddy after a Caddyfile change.
- **Each fix revealed the next problem.** TLS, then a missing binary, then a hang at startup, then a
  hang in the session. Every step got further in, so none of the earlier fixes was wasted.
- **Look before theorizing.** The file-limit theory cost a round trip. What found things was looking:
  `ps` (the TIME column shows a spinning process), `netstat -ltn`, and `/proc/<pid>/status` and
  `wchan`.
- **Reproduce beside the live thing.** A second ttyd on a spare port, in the same container, with
  `timeout`, tested options without touching the demo. Bisecting the options one at a time found the
  culprit in one pass.
- **An empty log is a clue.** ttyd logs its banner first, so no log meant it stuck before startup
  finished, which pointed at the options.
- **Terminal programs care about process groups.** Anything that wraps a terminal program (`timeout`,
  `nice`, a shell script) can knock it into the background. Symptom: a blank, frozen terminal, with
  processes in state `T`.
