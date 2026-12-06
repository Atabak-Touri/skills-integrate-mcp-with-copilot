import asyncio
import copy
import json
import tempfile
import unittest
from http.cookies import SimpleCookie
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlencode, urlsplit

from src import app as app_module
from src.auth import hash_password


class ASGITestClient:
    def __init__(self, app):
        self.app = app
        self.cookies = {}

    def request(self, method, url, params=None, json_body=None):
        parsed_url = urlsplit(url)
        query = parsed_url.query
        if params:
            query = urlencode(params)
        body = b"" if json_body is None else json.dumps(json_body).encode("utf-8")
        headers = [(b"host", b"testserver")]
        if json_body is not None:
            headers.append((b"content-type", b"application/json"))
        if self.cookies:
            cookie_header = "; ".join(
                f"{name}={value}" for name, value in self.cookies.items()
            )
            headers.append((b"cookie", cookie_header.encode("ascii")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": unquote(parsed_url.path),
            "raw_path": parsed_url.path.encode("ascii"),
            "query_string": query.encode("ascii"),
            "root_path": "",
            "headers": headers,
            "client": ("testclient", 50000),
            "server": ("testserver", 80),
        }
        request_sent = False
        messages = []

        async def receive():
            nonlocal request_sent
            if request_sent:
                return {"type": "http.disconnect"}
            request_sent = True
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message):
            messages.append(message)

        asyncio.run(self.app(scope, receive, send))
        response_start = next(
            message for message in messages if message["type"] == "http.response.start"
        )
        response_body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )

        for name, value in response_start["headers"]:
            if name.lower() == b"set-cookie":
                cookie = SimpleCookie()
                cookie.load(value.decode("latin-1"))
                for cookie_name, morsel in cookie.items():
                    if morsel["max-age"] == "0" or not morsel.value:
                        self.cookies.pop(cookie_name, None)
                    else:
                        self.cookies[cookie_name] = morsel.value

        return SimpleNamespace(
            status_code=response_start["status"],
            json=lambda: json.loads(response_body),
        )

    def get(self, url):
        return self.request("GET", url)

    def post(self, url, params=None, json=None):
        return self.request("POST", url, params=params, json_body=json)

    def delete(self, url, params=None):
        return self.request("DELETE", url, params=params)


class AdminModeTests(unittest.TestCase):
    def setUp(self):
        self.original_teacher_file = app_module.TEACHERS_FILE
        self.original_activities = copy.deepcopy(app_module.activities)
        self.temp_dir = tempfile.TemporaryDirectory()
        app_module.TEACHERS_FILE = Path(self.temp_dir.name) / "teachers.json"
        app_module.TEACHERS_FILE.write_text(
            json.dumps(
                [
                    {
                        "username": "teacher",
                        "password_hash": hash_password("very-secure-password"),
                    }
                ]
            ),
            encoding="utf-8",
        )
        app_module.active_sessions.clear()
        self.client = ASGITestClient(app_module.app)

    def tearDown(self):
        app_module.TEACHERS_FILE = self.original_teacher_file
        app_module.activities.clear()
        app_module.activities.update(self.original_activities)
        app_module.active_sessions.clear()
        self.temp_dir.cleanup()

    def test_students_can_view_but_cannot_change_signups(self):
        self.assertEqual(self.client.get("/activities").status_code, 200)
        self.assertEqual(
            self.client.post(
                "/activities/Chess%20Club/signup",
                params={"email": "student@mergington.edu"},
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.delete(
                "/activities/Chess%20Club/unregister",
                params={"email": "michael@mergington.edu"},
            ).status_code,
            401,
        )

    def test_teacher_can_change_signups_until_logout(self):
        login = self.client.post(
            "/auth/session",
            json={"username": "teacher", "password": "very-secure-password"},
        )
        self.assertEqual(login.status_code, 200)

        signup = self.client.post(
            "/activities/Chess%20Club/signup",
            params={"email": "student@mergington.edu"},
        )
        self.assertEqual(signup.status_code, 200)

        logout = self.client.delete("/auth/session")
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(
            self.client.delete(
                "/activities/Chess%20Club/unregister",
                params={"email": "michael@mergington.edu"},
            ).status_code,
            401,
        )

    def test_invalid_teacher_credentials_are_rejected(self):
        response = self.client.post(
            "/auth/session",
            json={"username": "teacher", "password": "incorrect-password"},
        )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
