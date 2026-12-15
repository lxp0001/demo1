from __future__ import annotations

import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit


TASK_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(TASK_ROOT / "backend"))

from app import BACKEND_PORT, SESSION_COOKIE, get_username_for_session  # noqa: E402


class FrontendHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, directory=str(FRONTEND_ROOT), **kwargs)

    def end_headers(self) -> None:
        backend_connect_sources = (
            f"http://127.0.0.1:{BACKEND_PORT} http://localhost:{BACKEND_PORT}"
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            f"connect-src 'self' {backend_connect_sources}; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'",
        )
        super().end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return super().log_message(format, *args)

    def _has_valid_session(self) -> bool:
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            return False
        morsel = cookies.get(SESSION_COOKIE)
        return get_username_for_session(morsel.value if morsel else None) is not None

    def _redirect_to_login(self) -> None:
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_config(self) -> None:
        body = f"window.APP_CONFIG = {json.dumps({'apiPort': BACKEND_PORT})};".encode(
            "utf-8"
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path in {"/app", "/app.html"}:
            if not self._has_valid_session():
                self._redirect_to_login()
                return
            self.path = "/app.html"
        elif path == "/config.js":
            self._send_config()
            return
        else:
            static_paths = {
                "/": "/login.html",
                "/login.html": "/login.html",
                "/styles.css": "/styles.css",
                "/login.js": "/login.js",
                "/app.js": "/app.js",
            }
            mapped_path = static_paths.get(path)
            if mapped_path is None:
                self.send_error(404, "页面不存在")
                return
            self.path = mapped_path
        super().do_GET()


class FrontendServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
