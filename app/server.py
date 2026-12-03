"""Zero-dependency HTTP server: JSON API + static single-page client."""

from __future__ import annotations

import json
import mimetypes
import os
import threading
import time
from collections import defaultdict, deque
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlparse

from .service import RepathService

ROOT = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT / "web"
MAX_BODY = 64 * 1024
RATE_LIMIT = 120  # requests per window, per client
RATE_WINDOW = 60.0
#: Behind Render/Fly/nginx every visitor arrives from the proxy's address, so a
#: per-socket-IP limit would throttle all judges as one client (round-2 R-P1-7).
#: The leftmost X-Forwarded-For entry is the visitor; set REPATH_TRUST_PROXY=0 when
#: the server is exposed directly, where the header could be forged.
TRUST_PROXY = os.environ.get("REPATH_TRUST_PROXY", "1") != "0"


def client_key(
    client_address: str | None,
    forwarded_for: str | None = None,
    trust_proxy: bool | None = None,
) -> str:
    """Rate-limit bucket for one request.

    Returns the first syntactically valid address in X-Forwarded-For when the server
    is behind a trusted proxy, otherwise the socket peer. An unparseable header is
    ignored rather than used as a bucket name: otherwise a forged header would create
    unlimited fresh buckets.
    """
    trust = TRUST_PROXY if trust_proxy is None else trust_proxy
    if trust and forwarded_for:
        for candidate in forwarded_for.split(","):
            candidate = candidate.strip()
            if not candidate:
                continue
            try:
                ip_address(candidate)
            except ValueError:
                continue
            return candidate
    return client_address or "unknown"

DEMO_ITEMS = [
    "greasy pizza box",
    "clean pizza box",
    "dead AA batteries from the TV remote",
    "torn denim shorts",
    "empty shampoo bottle",
    "broken ceramic plate",
    "bagged fallen leaves",
    "milk carton",
    "old smartphone working",
    "half-used can of white paint",
    "bread bag",
]

#: Sent on every response, static assets included. The client has no inline script and
#: no third-party origin, so the policy can be this tight.
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class RateLimiter:
    def __init__(self, limit: int = RATE_LIMIT, window: float = RATE_WINDOW):
        self.limit = limit
        self.window = window
        self._hits: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            bucket = self._hits[key]
            while bucket and now - bucket[0] > self.window:
                bucket.popleft()
            if len(bucket) >= self.limit:
                return False
            bucket.append(now)
            return True


class RepathServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, service: RepathService, static_dir: Path = WEB_DIR):
        super().__init__(address, Handler)
        self.service = service
        self.static_dir = static_dir
        self.limiter = RateLimiter()


class Handler(BaseHTTPRequestHandler):
    server: RepathServer
    server_version = "Repath/1.0"

    # ------------------------------------------------------------- utilities
    def log_message(self, fmt, *args):  # keep test output and demos readable
        if os.environ.get("REPATH_QUIET") == "1":
            return
        super().log_message(fmt, *args)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, code: str, message: str) -> None:
        self._send_json(status, {"error": {"code": code, "message": message}})

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            raise ValueError("request body is empty")
        if length > MAX_BODY:
            raise ValueError("request body is too large")
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"invalid JSON: {exc}") from exc
        if not isinstance(payload, dict):
            raise ValueError("request body must be a JSON object")
        return payload

    def _serve_static(self, path: str) -> None:
        rel = path.lstrip("/") or "index.html"
        if rel.endswith("/"):
            rel += "index.html"
        target = (self.server.static_dir / rel).resolve()
        if not str(target).startswith(str(self.server.static_dir.resolve())) or not target.is_file():
            self._error(HTTPStatus.NOT_FOUND, "not_found", "no such file")
            return
        content = target.read_bytes()
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            ctype += "; charset=utf-8"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(content)

    def _rate_ok(self) -> bool:
        key = client_key(
            self.client_address[0] if self.client_address else None,
            self.headers.get("X-Forwarded-For"),
        )
        return self.server.limiter.allow(key)

    # -------------------------------------------------------------------- GET
    def do_GET(self):  # noqa: N802
        if not self._rate_ok():
            self._error(HTTPStatus.TOO_MANY_REQUESTS, "rate_limited", "too many requests, slow down")
            return
        path = urlparse(self.path).path
        try:
            if path == "/api/health":
                self._send_json(HTTPStatus.OK, {
                    "status": "ok",
                    "service": "repath",
                    "model_samples": self.server.service.model.samples_seen,
                })
            elif path == "/api/catalog":
                self._send_json(HTTPStatus.OK, self.server.service.catalog())
            elif path == "/api/stats":
                self._send_json(HTTPStatus.OK, self.server.service.stats())
            elif path == "/api/demo":
                self._send_json(HTTPStatus.OK, {"items": DEMO_ITEMS})
            elif path.startswith("/api/"):
                self._error(HTTPStatus.NOT_FOUND, "not_found", f"unknown endpoint {path}")
            else:
                self._serve_static(path)
        except Exception as exc:  # pragma: no cover - defensive
            self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "server_error", str(exc))

    # ------------------------------------------------------------------- POST
    def do_POST(self):  # noqa: N802
        if not self._rate_ok():
            self._error(HTTPStatus.TOO_MANY_REQUESTS, "rate_limited", "too many requests, slow down")
            return
        path = urlparse(self.path).path
        try:
            payload = self._read_json()
            service = self.server.service
            if path == "/api/analyze":
                result = service.analyze(
                    item=payload.get("item", ""),
                    profile=payload.get("profile") or "seoul",
                    condition=payload.get("condition") or None,
                    kg=payload.get("kg"),
                    category=payload.get("category") or None,
                )
                self._send_json(HTTPStatus.OK, result)
            elif path == "/api/batch":
                result = service.analyze_batch(
                    text=payload.get("text", ""),
                    profile=payload.get("profile") or "seoul",
                )
                self._send_json(HTTPStatus.OK, result)
            elif path == "/api/reset":
                self._send_json(HTTPStatus.OK, service.reset())
            else:
                self._error(HTTPStatus.NOT_FOUND, "not_found", f"unknown endpoint {path}")
        except ValueError as exc:
            self._error(HTTPStatus.BAD_REQUEST, "bad_request", str(exc))
        except KeyError as exc:
            self._error(HTTPStatus.BAD_REQUEST, "bad_request", f"unknown profile or category: {exc}")
        except Exception as exc:  # pragma: no cover - defensive
            self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "server_error", str(exc))


def create_server(host: str = "127.0.0.1", port: int = 8000, service: RepathService | None = None) -> RepathServer:
    service = service or RepathService()
    return RepathServer((host, port), service)


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = create_server(host, port)
    print(f"Repath is running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":  # pragma: no cover
    main()
