from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


TASK_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = TASK_ROOT / "frontend"
DEMO_USERNAME = "test"
PASSWORD_SALT = bytes.fromhex("7461736b30322d6c6f67696e2d7631")
PASSWORD_HASH = bytes.fromhex(
    "d193a10fc48e7b328866826c0497570cdef71f6f7c18b95adc83eff2c6038b4c"
)
PBKDF2_ITERATIONS = 310_000
SESSION_COOKIE = "task02_session"
SESSION_TTL_SECONDS = 60 * 60
MAX_REQUEST_BYTES = 4096
SECURE_COOKIE = os.environ.get("SECURE_COOKIE", "0") == "1"

_sessions: dict[str, tuple[str, float]] = {}
_sessions_lock = threading.Lock()


def _password_digest(password: str) -> bytes:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), PASSWORD_SALT, PBKDF2_ITERATIONS
    )


def _credentials_are_valid(username: str, password: str) -> bool:
    try:
        username_bytes = username.encode("utf-8")
        supplied_hash = _password_digest(password)
    except UnicodeEncodeError:
        return False

    username_matches = hmac.compare_digest(
        username_bytes, DEMO_USERNAME.encode("utf-8")
    )
    password_matches = hmac.compare_digest(supplied_hash, PASSWORD_HASH)
    return username_matches and password_matches


class LoginHandler(BaseHTTPRequestHandler):
    server_version = "Task02Login/1.0"

    def log_message(self, _format: str, *_args: object) -> None:
        # The demo does not need request logs. In particular, credentials are
        # never written to application logs.
        return

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        extra_headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
        )
        for name, value in extra_headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _send_json(
        self,
        status: int,
        payload: dict[str, object],
        extra_headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8", extra_headers)

    def _send_file(self, filename: str) -> None:
        file_path = FRONTEND_ROOT / filename
        try:
            body = file_path.read_bytes()
        except OSError:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "页面暂时无法打开"})
            return

        content_types = {
            ".html": "text/html; charset=utf-8",
            ".css": "text/css; charset=utf-8",
            ".js": "text/javascript; charset=utf-8",
        }
        content_type = content_types.get(file_path.suffix, "application/octet-stream")
        self._send_bytes(HTTPStatus.OK, body, content_type)

    def _read_json(self) -> tuple[dict[str, object] | None, str | None]:
        if self.headers.get_content_type() != "application/json":
            return None, "请求格式无效，请重试"

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None, "请求格式无效，请重试"

        if content_length < 0 or content_length > MAX_REQUEST_BYTES:
            return None, "请求内容过大，请重试"

        try:
            raw_body = self.rfile.read(content_length)
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None, "请求格式无效，请重试"

        if not isinstance(payload, dict):
            return None, "请求格式无效，请重试"
        return payload, None

    def _cookie_token(self) -> str | None:
        cookies = SimpleCookie()
        try:
            cookies.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        morsel = cookies.get(SESSION_COOKIE)
        return morsel.value if morsel else None

    def _current_user(self) -> str | None:
        token = self._cookie_token()
        if not token:
            return None

        now = time.time()
        with _sessions_lock:
            session = _sessions.get(token)
            if session is None:
                return None
            username, expires_at = session
            if expires_at <= now:
                _sessions.pop(token, None)
                return None
            _sessions[token] = (username, now + SESSION_TTL_SECONDS)
            return username

    def _redirect_to_login(self) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", "/")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/":
            self._send_file("login.html")
        elif path == "/app":
            if self._current_user() is None:
                self._redirect_to_login()
            else:
                self._send_file("app.html")
        elif path == "/api/me":
            username = self._current_user()
            if username is None:
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "请先登录"})
            else:
                self._send_json(HTTPStatus.OK, {"user": {"username": username}})
        elif path in {"/styles.css", "/login.js", "/app.js"}:
            self._send_file(path.lstrip("/"))
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "页面不存在"})

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/api/login":
            self._login()
        elif path == "/api/logout":
            self._logout()
        else:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "接口不存在"})

    def _login(self) -> None:
        payload, error = self._read_json()
        if payload is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": error or "请求无效"})
            return

        username = payload.get("username")
        password = payload.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            self._send_json(
                HTTPStatus.BAD_REQUEST, {"error": "请输入用户名和密码"}
            )
            return
        if not username.strip() or not password:
            self._send_json(
                HTTPStatus.BAD_REQUEST, {"error": "请输入用户名和密码"}
            )
            return

        if not _credentials_are_valid(username, password):
            self._send_json(
                HTTPStatus.UNAUTHORIZED, {"error": "用户名或密码错误"}
            )
            return

        token = secrets.token_urlsafe(32)
        with _sessions_lock:
            _sessions[token] = (DEMO_USERNAME, time.time() + SESSION_TTL_SECONDS)

        cookie_parts = [
            f"{SESSION_COOKIE}={token}",
            "Path=/",
            "HttpOnly",
            "SameSite=Lax",
            f"Max-Age={SESSION_TTL_SECONDS}",
        ]
        if SECURE_COOKIE:
            cookie_parts.append("Secure")

        self._send_json(
            HTTPStatus.OK,
            {"user": {"username": DEMO_USERNAME}},
            (("Set-Cookie", "; ".join(cookie_parts)),),
        )

    def _logout(self) -> None:
        token = self._cookie_token()
        if token:
            with _sessions_lock:
                _sessions.pop(token, None)

        expired_cookie = (
            f"{SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
        )
        if SECURE_COOKIE:
            expired_cookie += "; Secure"
        self._send_json(
            HTTPStatus.OK,
            {"message": "已退出登录"},
            (("Set-Cookie", expired_cookie),),
        )


class LoginServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = LoginServer((host, port), LoginHandler)
    print(f"登录示例已启动：http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
