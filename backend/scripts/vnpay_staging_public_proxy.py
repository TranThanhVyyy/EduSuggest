"""Strict Reverse Proxy for EduSuggest VNPay Sandbox Staging Cloudflare Tunnel.

Security guarantees:
- Exposes ONLY:
    1) Exact `GET /api/payments/vnpay/ipn` -> `http://127.0.0.1:8003/api/payments/vnpay/ipn`
    2) Staging Frontend public pages & static assets (`GET`/`HEAD`) -> `http://127.0.0.1:5176`
- Hard-blocks (HTTP 403) ALL other `/api/*` endpoints (Admin, Mock Payment, Auth, Workflows, etc.),
  `/docs`, `/redoc`, `/openapi.json`, `/private*`, `/storage*`, `/admin*`, `/provider*`, `/reviewer*`.
- Never touches Production (5173/8000) or PostgreSQL (5432).
"""
from __future__ import annotations

import argparse
import http.server
import json
import socketserver
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

STAGING_FRONTEND_ORIGIN = "http://127.0.0.1:5176"
STAGING_BACKEND_ORIGIN = "http://127.0.0.1:8003"
ALLOWED_IPN_PATH = "/api/payments/vnpay/ipn"

BLOCKED_PREFIXES = (
    "/api/",
    "/api",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/private",
    "/storage",
    "/admin",
    "/provider",
    "/reviewer",
    "/expert",
)

HOP_BY_HOP_HEADERS = frozenset(
    {
        "connection",
        "keep-alive",
        "proxy-authenticate",
        "proxy-authorization",
        "te",
        "trailers",
        "transfer-encoding",
        "upgrade",
    }
)


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_handler(log_path: Path | None, *, frontend_origin: str, backend_origin: str):
    frontend_host = urllib.parse.urlsplit(frontend_origin).netloc
    backend_host = urllib.parse.urlsplit(backend_origin).netloc
    def log_event(decision: str, method: str, path_only: str, status: int) -> None:
        if not log_path:
            return
        log_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "decision": decision,
            "method": method,
            "path": path_only,
            "status": status,
        }
        with log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    class StrictStagingProxyHandler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            return

        def _send_forbidden(self, path_only: str, reason: str) -> None:
            body = json.dumps(
                {
                    "detail": "Blocked by EduSuggest VNPay Staging Public Proxy",
                    "reason": reason,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            self.send_response(403)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-EduSuggest-Proxy", "vnpay-staging-strict")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            log_event(f"DENY_403:{reason}", self.command, path_only, 403)

        def _forward(self, upstream_url: str, upstream_host: str, decision: str, path_only: str) -> None:
            headers = {
                "Host": upstream_host,
                "User-Agent": self.headers.get("User-Agent", "EduSuggest-Staging-Proxy/1.0"),
                "Accept": self.headers.get("Accept", "*/*"),
            }
            for h in ("X-Forwarded-For", "CF-Connecting-IP", "X-Real-IP"):
                val = self.headers.get(h)
                if val:
                    headers[h] = val

            req = urllib.request.Request(upstream_url, headers=headers, method=self.command)
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    status = resp.status
                    resp_body = b"" if self.command == "HEAD" else resp.read()
                    resp_headers = resp.headers
            except urllib.error.HTTPError as err:
                status = err.code
                resp_body = b"" if self.command == "HEAD" else err.read()
                resp_headers = err.headers
            except Exception as exc:
                body = json.dumps({"detail": f"Upstream unavailable: {type(exc).__name__}"}).encode("utf-8")
                self.send_response(502)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)
                log_event(f"{decision}:502", self.command, path_only, 502)
                return

            self.send_response(status)
            for k, v in resp_headers.items():
                lk = k.lower()
                if lk in HOP_BY_HOP_HEADERS or lk == "content-length":
                    continue
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(resp_body)))
            self.send_header("X-EduSuggest-Proxy", "vnpay-staging-strict")
            self.end_headers()
            if self.command != "HEAD" and resp_body:
                self.wfile.write(resp_body)
            log_event(decision, self.command, path_only, status)

        def _handle(self) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path_only = parsed.path or "/"

            # 1. Exact VNPay IPN endpoint (GET only) -> Staging Backend 8003
            if path_only == ALLOWED_IPN_PATH:
                if self.command != "GET":
                    self._send_forbidden(path_only, "ipn_get_only")
                    return
                qs = f"?{parsed.query}" if parsed.query else ""
                self._forward(
                    f"{backend_origin}{ALLOWED_IPN_PATH}{qs}",
                    backend_host,
                    "ALLOW_IPN",
                    path_only,
                )
                return

            # 2. Hard-block all other API / Swagger / Admin / Private routes
            lower_path = path_only.lower()
            for prefix in BLOCKED_PREFIXES:
                if lower_path == prefix or lower_path.startswith(prefix if prefix.endswith("/") else prefix + "/"):
                    self._send_forbidden(path_only, "restricted_route")
                    return
                if lower_path.startswith("/openapi"):
                    self._send_forbidden(path_only, "restricted_route")
                    return

            # 3. Public Staging Website (GET/HEAD only) -> Staging Frontend 5176
            if self.command not in ("GET", "HEAD"):
                self._send_forbidden(path_only, "readonly_website_only")
                return

            qs = f"?{parsed.query}" if parsed.query else ""
            self._forward(
                f"{frontend_origin}{path_only}{qs}",
                frontend_host,
                "ALLOW_WEB",
                path_only,
            )

        def do_GET(self) -> None:
            self._handle()

        def do_HEAD(self) -> None:
            self._handle()

        def do_POST(self) -> None:
            self._handle()

        def do_PUT(self) -> None:
            self._handle()

        def do_PATCH(self) -> None:
            self._handle()

        def do_DELETE(self) -> None:
            self._handle()

        def do_OPTIONS(self) -> None:
            self._handle()

    return StrictStagingProxyHandler


def main() -> None:
    parser = argparse.ArgumentParser(description="EduSuggest VNPay Strict Public Reverse Proxy")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8088)
    parser.add_argument("--frontend-origin", default=STAGING_FRONTEND_ORIGIN)
    parser.add_argument("--backend-origin", default=STAGING_BACKEND_ORIGIN)
    parser.add_argument("--log-file", default="")
    args = parser.parse_args()

    log_path = Path(args.log_file) if args.log_file else None
    server = ThreadingHTTPServer(
        (args.host, args.port),
        make_handler(
            log_path,
            frontend_origin=args.frontend_origin.rstrip("/"),
            backend_origin=args.backend_origin.rstrip("/"),
        ),
    )
    print(f"[EduSuggest Strict Proxy] Listening on http://{args.host}:{args.port}", flush=True)
    print(f"  ALLOW GET {ALLOWED_IPN_PATH} -> {args.backend_origin}", flush=True)
    print(f"  ALLOW GET/HEAD public web -> {args.frontend_origin}", flush=True)
    print("  DENY 403 all other /api/*, /docs, /openapi.json, /admin, /provider, /reviewer, /private", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
