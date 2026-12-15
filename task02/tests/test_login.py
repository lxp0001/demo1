from __future__ import annotations

import http.cookiejar
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path


TASK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK_ROOT / "backend"))
sys.path.insert(0, str(TASK_ROOT / "frontend"))

from app import LoginHandler, LoginServer  # noqa: E402
from server import FrontendHandler, FrontendServer  # noqa: E402


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: object,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> None:
        return None


class LoginFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.api_server = LoginServer(("127.0.0.1", 0), LoginHandler)
        cls.frontend_server = FrontendServer(
            ("127.0.0.1", 0), FrontendHandler
        )
        cls.api_thread = threading.Thread(
            target=cls.api_server.serve_forever, daemon=True
        )
        cls.frontend_thread = threading.Thread(
            target=cls.frontend_server.serve_forever, daemon=True
        )
        cls.api_thread.start()
        cls.frontend_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.api_server.server_port}"
        cls.frontend_url = (
            f"http://127.0.0.1:{cls.frontend_server.server_port}"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.api_server.shutdown()
        cls.frontend_server.shutdown()
        cls.api_server.server_close()
        cls.frontend_server.server_close()
        cls.api_thread.join(timeout=2)
        cls.frontend_thread.join(timeout=2)

    def make_client(
        self, follow_redirects: bool = True
    ) -> urllib.request.OpenerDirector:
        cookie_jar = http.cookiejar.CookieJar()
        handlers: list[urllib.request.BaseHandler] = [
            urllib.request.HTTPCookieProcessor(cookie_jar)
        ]
        if not follow_redirects:
            handlers.append(NoRedirectHandler())
        return urllib.request.build_opener(*handlers)

    def assert_redirects_to_login(
        self, client: urllib.request.OpenerDirector
    ) -> None:
        try:
            client.open(f"{self.frontend_url}/app", timeout=3)
        except urllib.error.HTTPError as response:
            self.assertEqual(response.code, 303)
            self.assertEqual(response.headers.get("Location"), "/")
            response.close()
        else:
            self.fail("未登录访问 /app 应返回 303 登录重定向")

    def request_json(
        self,
        client: urllib.request.OpenerDirector,
        path: str,
        payload: dict[str, str] | None = None,
        method: str | None = None,
    ) -> tuple[int, dict[str, object]]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=data, headers=headers, method=method
        )
        try:
            response = client.open(request, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            body = json.loads(response.read().decode("utf-8"))
            return response.status, body

    def test_login_success_reads_user_and_protected_page(self) -> None:
        client = self.make_client()
        status, body = self.request_json(
            client, "/api/login", {"username": "test", "password": "123456"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["user"], {"username": "test"})

        status, body = self.request_json(client, "/api/me")
        self.assertEqual(status, 200)
        self.assertEqual(body["user"], {"username": "test"})

        with client.open(f"{self.frontend_url}/app", timeout=3) as page:
            self.assertEqual(page.status, 200)
            self.assertIn("受保护页面", page.read().decode("utf-8"))

    def test_bad_credentials_use_same_message(self) -> None:
        wrong_password_status, wrong_password_body = self.request_json(
            self.make_client(),
            "/api/login",
            {"username": "test", "password": "wrong"},
        )
        unknown_user_status, unknown_user_body = self.request_json(
            self.make_client(),
            "/api/login",
            {"username": "unknown", "password": "wrong"},
        )
        self.assertEqual(wrong_password_status, 401)
        self.assertEqual(unknown_user_status, 401)
        self.assertEqual(wrong_password_body, unknown_user_body)
        self.assertEqual(wrong_password_body["error"], "用户名或密码错误")

    def test_empty_credentials_are_rejected(self) -> None:
        status, body = self.request_json(
            self.make_client(), "/api/login", {"username": "", "password": ""}
        )
        self.assertEqual(status, 400)
        self.assertEqual(body["error"], "请输入用户名和密码")

    def test_unauthenticated_access_is_denied(self) -> None:
        client = self.make_client(follow_redirects=False)
        status, body = self.request_json(client, "/api/me")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "请先登录")
        self.assert_redirects_to_login(client)

    def test_logout_invalidates_session(self) -> None:
        client = self.make_client(follow_redirects=False)
        status, _ = self.request_json(
            client, "/api/login", {"username": "test", "password": "123456"}
        )
        self.assertEqual(status, 200)

        status, _ = self.request_json(client, "/api/logout", method="POST")
        self.assertEqual(status, 200)

        status, body = self.request_json(client, "/api/me")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "请先登录")
        self.assert_redirects_to_login(client)

    def test_frontend_origin_preflight_is_allowed(self) -> None:
        request = urllib.request.Request(
            f"{self.base_url}/api/login",
            headers={
                "Origin": "http://127.0.0.1:20003",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
            method="OPTIONS",
        )
        with self.make_client().open(request, timeout=3) as response:
            self.assertEqual(response.status, 204)
            self.assertEqual(
                response.headers["Access-Control-Allow-Origin"],
                "http://127.0.0.1:20003",
            )
            self.assertEqual(
                response.headers["Access-Control-Allow-Credentials"], "true"
            )


if __name__ == "__main__":
    unittest.main()
