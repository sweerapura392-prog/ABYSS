#!/usr/bin/env python3
"""Abyss website server: serves ./site and keeps privacy-friendly visit/download counters.
Standard library only.   python server.py --port 8080
Environment: SITE_URL=https://yourdomain.com  (replaces YOUR-DOMAIN in pages/sitemap)
             TRUST_PROXY=1                     (use X-Forwarded-For behind nginx/Cloudflare)"""
import argparse, hashlib, json, mimetypes, os, secrets, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).resolve().parent
SITE, DOWNLOADS, DATA = BASE / "site", BASE / "downloads", BASE / "data"
FILE = DOWNLOADS / "Abyss-Setup-1.0.0.exe"
# Big installers can't be committed through GitHub's web uploader (25 MB limit). Host the .exe on a GitHub Release
# and the server counts the click, then redirects there. Override with the DOWNLOAD_URL environment variable.
DOWNLOAD_URL = os.environ.get("DOWNLOAD_URL",
    "https://github.com/sweerapura392-prog/abyss-app/releases/download/v1.0.0/Abyss-Setup-1.0.0.exe")
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
TRUST_PROXY = os.environ.get("TRUST_PROXY") == "1"
LOCK = threading.Lock()
SALT = secrets.token_hex(16)            # rotates on restart; raw IPs are never stored
RECENT = {}                             # hashed key -> last counted time (memory only)
HIT_WINDOW, DL_WINDOW = 30 * 60, 10 * 60


def load():
    try:
        return json.loads((DATA / "stats.json").read_text())
    except Exception:
        return {"visits": 0, "downloads": 0, "since": int(time.time())}


STATS = load()


def save():
    DATA.mkdir(exist_ok=True)
    tmp = DATA / "stats.tmp"
    tmp.write_text(json.dumps(STATS))
    os.replace(tmp, DATA / "stats.json")


def count(kind, key, window):
    """Increment once per visitor per window (de-duplicates refreshes and double clicks)."""
    now = time.time()
    h = hashlib.sha256((SALT + kind + key).encode()).hexdigest()
    with LOCK:
        if len(RECENT) > 20000:
            for k in [k for k, t in RECENT.items() if now - t > 3600]:
                RECENT.pop(k, None)
        if now - RECENT.get(h, 0) < window:
            return False
        RECENT[h] = now
        STATS[kind] += 1
        save()
        return True


class H(BaseHTTPRequestHandler):
    server_version = "AbyssSite"

    def log_message(self, *a):
        pass

    def client(self):
        ip = self.client_address[0]
        if TRUST_PROXY and self.headers.get("X-Forwarded-For"):
            ip = self.headers["X-Forwarded-For"].split(",")[0].strip()
        return ip + self.headers.get("User-Agent", "")[:120]

    def send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path == "/api/hit":
            count("visits", self.client(), HIT_WINDOW)
            return self.send(204)
        self.send(404, b"Not found")

    do_HEAD = lambda self: self.do_GET()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/stats":
            with LOCK:
                body = json.dumps({"visits": STATS["visits"], "downloads": STATS["downloads"]}).encode()
            return self.send(200, body, "application/json", {"Cache-Control": "no-store"})
        if path == "/download":
            if self.command == "GET":
                count("downloads", self.client(), DL_WINDOW)
            if not FILE.exists():                      # hosted copy: count, then redirect
                if not DOWNLOAD_URL:
                    return self.send(404, b"Download not available yet.")
                return self.send(302, b"", extra={"Location": DOWNLOAD_URL, "Cache-Control": "no-store"})
            size = FILE.stat().st_size
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(size))
            self.send_header("Content-Disposition", f'attachment; filename="{FILE.name}"')
            self.end_headers()
            if self.command != "HEAD":
                with open(FILE, "rb") as fh:           # streamed in chunks: low memory use
                    while chunk := fh.read(65536):
                        self.wfile.write(chunk)
            return
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        f = (SITE / rel).resolve()
        if SITE.resolve() not in f.parents or not f.is_file():
            return self.send(404, b"Not found")
        data = f.read_bytes()
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if f.suffix in (".html", ".xml", ".txt") and SITE_URL:
            data = data.replace(b"https://YOUR-DOMAIN", SITE_URL.encode())
        cache = "no-cache" if f.suffix in (".html", ".xml", ".txt") else "public, max-age=86400"
        self.send(200, data, ctype + ("; charset=utf-8" if ctype.startswith("text") or "xml" in ctype else ""),
                  {"Cache-Control": cache})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8080)))
    a = ap.parse_args()
    print(f"Abyss site on http://{a.host}:{a.port}  (stats file: {DATA / 'stats.json'})")
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()
