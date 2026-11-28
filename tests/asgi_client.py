"""외부 라이브러리(httpx) 없이 ASGI 앱을 직접 호출하는 최소 테스트 클라이언트.

과제 제약상 의존성을 제한하므로 TestClient(httpx 필요) 대신 사용한다.
- 리다이렉트를 따라가지 않는다 → 303 + Location 을 그대로 검증할 수 있다.
- Set-Cookie 를 기억했다가 다음 요청에 Cookie 로 보낸다 → 세션 로그인 흐름을 테스트할 수 있다.
"""

import asyncio
from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit


@dataclass(frozen=True)
class Response:
    status: int
    headers: dict[str, str]
    set_cookies: tuple[str, ...]
    text: str

    @property
    def location(self) -> str:
        return self.headers.get("location", "")


class Client:
    def __init__(self, app) -> None:
        self.app = app
        self.cookies: dict[str, str] = {}

    def get(self, url: str) -> Response:
        return self._request("GET", url)

    def post(self, url: str, form: dict | None = None) -> Response:
        return self._request("POST", url, form)

    def login(self, username: str, password: str) -> Response:
        return self.post("/login", {"username": username, "password": password})

    def _request(self, method: str, url: str, form: dict | None = None) -> Response:
        response = asyncio.run(self._call(method, url, form))
        self._store_cookies(response.set_cookies)
        return response

    def _store_cookies(self, set_cookies: tuple[str, ...]) -> None:
        for header in set_cookies:
            name, _, rest = header.partition("=")
            value = rest.split(";", 1)[0]
            expired = "max-age=0" in header.lower() or "expires=thu, 01 jan 1970" in header.lower()
            if expired or value in ("", "null"):
                self.cookies.pop(name, None)
            else:
                self.cookies[name] = value

    async def _call(self, method: str, url: str, form: dict | None) -> Response:
        parts = urlsplit(url)
        body = urlencode(form or {}).encode()
        headers = [(b"host", b"testserver")]
        if self.cookies:
            cookie = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
            headers.append((b"cookie", cookie.encode()))
        if method == "POST":
            headers += [
                (b"content-type", b"application/x-www-form-urlencoded"),
                (b"content-length", str(len(body)).encode()),
            ]
        scope = {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": method, "scheme": "http", "path": parts.path,
            "raw_path": parts.path.encode(), "query_string": parts.query.encode(),
            "headers": headers, "client": ("127.0.0.1", 1234),
            "server": ("testserver", 80), "root_path": "",
        }
        messages = [{"type": "http.request", "body": body, "more_body": False}]
        result: dict = {"headers": {}, "cookies": [], "body": b""}

        async def receive():
            return messages.pop(0) if messages else {"type": "http.disconnect"}

        async def send(message):
            if message["type"] == "http.response.start":
                result["status"] = message["status"]
                for key, value in message["headers"]:
                    if key.lower() == b"set-cookie":
                        result["cookies"].append(value.decode())
                    else:
                        result["headers"][key.decode()] = value.decode()
            elif message["type"] == "http.response.body":
                result["body"] += message.get("body", b"")

        await self.app(scope, receive, send)
        return Response(
            result["status"], result["headers"], tuple(result["cookies"]),
            result["body"].decode(),
        )
