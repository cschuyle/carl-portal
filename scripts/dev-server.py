#!/usr/bin/env python3
"""Local dev server: serves the repo root over HTTP, like `python3 -m http.server`, and reloads
open pages when public/ is rebuilt.

HTML pages get a small script as they're served (the files on disk are untouched). It asks
/__build once a second for a stamp of public/ (the newest modification time in it) and reloads
the page when the stamp has changed and then held still for one more check, so a reload never
lands in the middle of a build.
"""

from __future__ import annotations

import argparse
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"

RELOAD = b"""<script>
(function () {
  var shown = null, last = null;
  setInterval(function () {
    fetch("/__build", { cache: "no-store" }).then(function (r) { return r.text(); }).then(function (s) {
      if (!s) return;
      if (shown === null) shown = s;
      else if (s !== shown && s === last) location.reload();
      last = s;
    }).catch(function () {});
  }, 1000);
})();
</script>
"""


def stamp() -> str:
    """The newest modification time under public/, or "" while it's missing (mid-build)."""
    newest = 0
    for dirpath, _, files in os.walk(PUBLIC):
        for f in files:
            try:
                newest = max(newest, os.stat(os.path.join(dirpath, f)).st_mtime_ns)
            except FileNotFoundError:
                return ""
    return str(newest) if newest else ""


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        if self.path == "/__build":
            self.send_bytes(stamp().encode(), "text/plain")
            return
        path = Path(self.translate_path(self.path))
        if path.is_dir() and self.path.split("?")[0].endswith("/"):  # else the base class redirects
            path = path / "index.html"
        if path.suffix == ".html" and path.is_file():
            body = path.read_bytes()
            at = body.rfind(b"</body>")
            body = body[:at] + RELOAD + body[at:] if at >= 0 else body + RELOAD
            self.send_bytes(body, "text/html; charset=utf-8")
            return
        super().do_GET()

    def send_bytes(self, body: bytes, content_type: str) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):  # quiet, like the server it replaces
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
