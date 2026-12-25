"""Trust Console, steps 2 and 3: a one-page web app using only the standard library.

Run it:  python -m assistant.web
Then open http://127.0.0.1:8000 in your browser.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from .trust_console import ATTACKS, run_trace

PAGE = Path(__file__).with_name("trust_console.html")
HOST, PORT = "127.0.0.1", 8000


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, kind: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/attacks":
            self._send(200, json.dumps(ATTACKS).encode(), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        if self.path != "/api/run":
            self._send(404, b"not found", "text/plain")
            return
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            trace = run_trace(
                str(data.get("message", "")),
                data.get("customer_id") or None,
                data.get("leads") or [],
                bool(data.get("manager_says_yes")),
            )
        except (ValueError, TypeError, KeyError) as problem:
            self._send(400, json.dumps({"error": str(problem)}).encode(), "application/json")
            return
        self._send(200, json.dumps(trace).encode(), "application/json")

    def log_message(self, *args) -> None:  # keep the terminal quiet
        pass


if __name__ == "__main__":
    print(f"Trust Console running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    HTTPServer((HOST, PORT), Handler).serve_forever()
