#!/usr/bin/env python3
"""
APB Patch Fix - tiny local mirror for GamersFirst's broken patch CDN.

WHAT THE BUG IS
---------------
The APB launcher must download Patches.xml (the list of current versions)
before it will let you play. That file is served from BunnyCDN. Right now
the CDN edge most players hit serves a cached HTTP 502 error for that one
file instead of the real file. The launcher sees the error and shows:

    ERROR: Patch server is currently offline

...even though the game servers are fine and all patch *payloads*
(the actual game files) download fine.

WHAT THIS SCRIPT DOES
---------------------
1. You add one line to your hosts file (done automatically by FIX.bat):
       127.0.0.1  apb-patch-gamersfirst.b-cdn.net
   so requests for the patch host come to this script on your PC.
2. For the two broken URLs (/Patches.xml and /Patches.xml.zip) it serves
   a freshly fetched copy of the official manifest.
3. For EVERYTHING else it is a transparent pass-through: it fetches the
   file from the real BunnyCDN edge and hands it to the launcher,
   byte for byte. The launcher still verifies every file's CRC and
   signature exactly as it would without this script.
4. CLEANUP.bat removes the hosts line and stops this script.

WHAT IT DOES NOT DO
-------------------
- It does not modify any game files.
- It does not touch your account, login, or network traffic to the game
  servers (only the patch-file host is ever redirected).
- It sends nothing anywhere except the official patch CDN, and it logs
  every request to proxy.log in this folder so you can verify that.

REQUIREMENTS: Python 3 (https://www.python.org/downloads/)
"""
import http.client
import http.server
import os
import socketserver
import sys
import threading
import time
import urllib.parse
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
UPSTREAM_HOST = "apb-patch-gamersfirst.b-cdn.net"
# BunnyCDN edge IP for the host above. 1.1.1.1 and 8.8.8.8 return the same
# address, and apb.patch.gamersfirst.com is just a CNAME to this host -
# there is no separate "origin" server to point at instead.
UPSTREAM_IP = os.environ.get("APB_UPSTREAM_IP", "88.218.3.190")
LISTEN = ("127.0.0.1", int(os.environ.get("APB_FIX_PORT", "80")))
LOG_PATH = os.path.join(HERE, "proxy.log")
MANIFEST = os.path.join(HERE, "Patches.xml")

_lock = threading.Lock()


def log(msg):
    """Print a timestamped line and append it to proxy.log."""
    line = time.strftime("%H:%M:%S") + " " + msg
    print(line, flush=True)
    with _lock:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def load_manifest():
    with open(MANIFEST, "rb") as f:
        return f.read()


def make_zip():
    """The launcher also asks for Patches.xml.zip; build it from the xml."""
    data = load_manifest()
    zip_path = os.path.join(HERE, "Patches.xml.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Patches.xml", data)
    return zip_path


def header_get(headers, name):
    for k, v in headers:
        if k.lower() == name.lower():
            return v
    return None


def fetch_once(path, method="GET", headers=None, body=None):
    """One HTTP request to the BunnyCDN edge, bypassing its cached error.

    The edge caches the 502 only for the exact bare URLs. Adding a unique
    ?cb=<timestamp> makes it fetch a fresh 200/302 from origin instead.
    """
    hdrs = dict(headers or {})
    hdrs["Host"] = UPSTREAM_HOST
    hdrs["Cache-Control"] = "no-cache"
    conn = http.client.HTTPConnection(UPSTREAM_IP, 80, timeout=30)
    try:
        conn.request(method, path, body=body, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read() if method != "HEAD" else b""
        return resp.status, resp.getheaders(), data
    finally:
        conn.close()


def fetch_following(path, method="GET", headers=None, body=None):
    """Fetch with a cache-buster, following redirects manually.

    Redirects are followed here (not handed back to the launcher) so the
    launcher always receives the final file bytes directly.
    """
    sep = "&" if "?" in path else "?"
    target = path + f"{sep}cb={int(time.time())}"
    status, rhdrs, data = fetch_once(target, method, headers, body)
    hops = 0
    while status in (301, 302, 303, 307, 308) and hops < 5:
        loc = header_get(rhdrs, "Location")
        if not loc:
            break
        hops += 1
        p2 = urllib.parse.urlparse(loc)
        new_path = p2.path + ("?" + p2.query if p2.query else "")
        if "cb=" not in new_path:
            new_path += ("&" if "?" in new_path else "?") + f"cb={int(time.time())}"
        status, rhdrs, data = fetch_once(new_path, method, headers, body)
    return status, rhdrs, data


def refresh_manifest():
    """Pull the newest official manifest so this pack never goes stale.

    Silent fallback: if the fetch fails for any reason, the bundled
    Patches.xml (shipped with the fix) is used instead.
    """
    try:
        status, _, data = fetch_following("/Patches.xml")
        if status == 200 and b"<Patches>" in data:
            with open(MANIFEST, "wb") as f:
                f.write(data)
            log("manifest refreshed from CDN")
        else:
            log(f"manifest refresh skipped (HTTP {status}), using bundled copy")
    except Exception as e:
        log(f"manifest refresh failed ({e!r}), using bundled copy")


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass  # we do our own logging (see log())

    def _send(self, status, body, ctype="application/octet-stream"):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def _local_manifest(self, wants_zip):
        """Serve the fresh manifest for the two broken URLs."""
        try:
            if wants_zip:
                body = open(make_zip(), "rb").read()
                ctype = "application/zip"
            else:
                body = load_manifest()
                ctype = "text/xml"
            self._send(200, body, ctype)
            log(f"LOCAL {'zip' if wants_zip else 'xml'} -> 200 len={len(body)} path={self.path}")
        except Exception as e:
            log(f"LOCAL manifest failed: {e!r}")
            self._send(500, b"local manifest error")

    def _proxy(self):
        parsed = urllib.parse.urlparse(self.path)
        path_only = parsed.path

        # The two URLs stuck with a cached 502 on the CDN edge:
        if path_only in ("/Patches.xml", "/Patches.xml.dat"):
            return self._local_manifest(False)
        if path_only == "/Patches.xml.zip":
            return self._local_manifest(True)

        # Everything else: transparent pass-through to the real CDN.
        body_in = None
        if self.command in ("POST", "PUT"):
            n = int(self.headers.get("Content-Length") or 0)
            body_in = self.rfile.read(n) if n else None
        hdrs = {k: v for k, v in self.headers.items()
                if k.lower() not in ("host", "connection")}
        try:
            status, rhdrs, data = fetch_following(self.path, self.command, hdrs, body_in)
            ctype = header_get(rhdrs, "Content-Type") or "application/octet-stream"
            self._send(status, data if self.command != "HEAD" else b"", ctype)
            log(f"PROXY {self.command} {self.path} -> {status} len={len(data)}")
        except Exception as e:
            log(f"PROXY {self.command} {self.path} FAILED: {e!r}")
            self._send(502, b"Bad Gateway (local proxy)")

    do_GET = _proxy
    do_HEAD = _proxy
    do_POST = _proxy
    do_PUT = _proxy


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    refresh_manifest()      # get the newest manifest (falls back to bundled)
    make_zip()
    srv = Server(LISTEN, Handler)
    log(f"listening on {LISTEN[0]}:{LISTEN[1]} upstream={UPSTREAM_HOST} ({UPSTREAM_IP})")
    log("KEEP THIS WINDOW OPEN while APB patches. Close it when done.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
