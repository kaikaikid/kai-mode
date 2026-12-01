"""Local read-only review UI server for Hindsight.

Serves ui/index.html on 127.0.0.1:8889 and proxies /api/* to the
Hindsight API on 127.0.0.1:8888 (no CORS on the API side, so the browser
must not talk to it cross-origin directly).
"""
import http.server
import urllib.error
import urllib.request
from pathlib import Path

PORT = 8889
API_BASE = "http://127.0.0.1:8888"
UI_DIR = Path(__file__).resolve().parent / "ui"


class Handler(http.server.BaseHTTPRequestHandler):
    def _file(self, name: str, ctype: str) -> None:
        path = UI_DIR / name
        if not path.is_file():
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _proxy(self) -> None:
        target = API_BASE + "/v1/default/" + self.path[len("/api/"):]
        body = None
        if self.command == "POST":
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
        req = urllib.request.Request(
            target, data=body, method=self.command,
            headers={"Content-Type": self.headers.get("Content-Type", "application/json")},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except urllib.error.HTTPError as exc:
            data = exc.read()
            self.send_response(exc.code)
            self.send_header("Content-Type", exc.headers.get("Content-Type", "application/json"))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:  # noqa: BLE001 - surface any proxy failure to the page
            msg = str(exc).encode()
            self.send_response(502)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)

    def do_GET(self) -> None:
        if self.path.startswith("/api/"):
            self._proxy()
        elif self.path in ("/", "/index.html"):
            self._file("index.html", "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path.startswith("/api/"):
            self._proxy()
        else:
            self.send_error(404)

    def log_message(self, fmt: str, *args) -> None:
        print("[ui] " + fmt % args)


if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"review UI on http://127.0.0.1:{PORT}")
    server.serve_forever()
