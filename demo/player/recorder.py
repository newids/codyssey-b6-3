"""시연 동작을 실제 앱에 보내고, 화면·서버 처리·DB 변화를 단계(step)로 기록한다.

프로그램(탭) → 장(chapter) → 동작(cmd) → 단계(step) 순서로 쌓는다.
링크와 폼은 "지금 화면의 HTML 에 실제로 있을 때만" 누를 수 있다. 화면에 없는 버튼을 누르는 시연은 만들 수 없다.
"""

import base64
import html
import re
from dataclasses import dataclass, field
from urllib.parse import urlencode

from sqlalchemy import text

from app.models.share import ShareStatus
from app_env import ROOT, Client, app, clock, engine, reset_database
from stages import build_stages
from tracer import Tracer

OPS = ("auth", "rule", "db", "resp", "page")
DEFAULT_TAGS = {"auth": "인증 검사", "rule": "규칙 검사", "db": "DB 처리", "resp": "응답"}
MAX_REDIRECTS = 5
SNAPSHOT_QUERIES = {
    "u": "SELECT id, display_name, username FROM users ORDER BY id",
    "m": "SELECT m.id, m.title, u.display_name FROM memos m JOIN users u ON u.id = m.author_id ORDER BY m.id",
    "s": "SELECT s.id, m.title, a.display_name, b.display_name, s.status FROM shares s "
         "JOIN memos m ON m.id = s.memo_id JOIN users a ON a.id = s.sender_id "
         "JOIN users b ON b.id = s.receiver_id ORDER BY s.id",
}


@dataclass
class Window:
    label: str
    client: Client = field(default_factory=lambda: Client(app))
    page: int = -1
    url: str = ""


@dataclass(frozen=True)
class Exchange:
    """요청 1건(+ 브라우저가 자동으로 따라간 리다이렉트)의 결과."""

    request: dict
    stages: list[dict]
    before: dict
    after: dict
    body: str
    url: str


def snapshot() -> dict:
    with engine.connect() as conn:
        return {key: [list(row) for row in conn.execute(text(sql))] for key, sql in SNAPSHOT_QUERIES.items()}


def label_status(rows: dict) -> dict:
    shares = [[*r[:4], ShareStatus(r[4]).label, r[4].lower()] for r in rows["s"]]
    return {**rows, "s": shares}


def diff(before: dict, after: dict) -> dict:
    """바뀐 행에 표시를 붙인다. 지워진 행도 한 번은 보여 줘야 무엇이 사라졌는지 알 수 있다."""
    marks = {}
    merged = {}
    for key in after:
        old, new = {r[0]: r for r in before[key]}, {r[0]: r for r in after[key]}
        merged[key] = [new.get(i, old.get(i)) for i in sorted({*old, *new})]
        for i, row in {**old, **new}.items():
            if i not in new:
                marks[f"{key}{i}"] = "del"
            elif i not in old:
                marks[f"{key}{i}"] = "add"
            elif old[i] != row:
                marks[f"{key}{i}"] = ShareStatus(old[i][4]).label if key == "s" else "chg"
    return {**merged, "marks": marks}


def page_message(body: str) -> str:
    """터미널에 보여 줄 핵심 문구: 플래시 → 오류 제목·설명 순서로 찾는다."""
    found = re.search(r'class="flash[^"]*"[^>]*>(.*?)</p>', body, re.S)
    if found:
        return html.unescape(found[1])
    found = re.search(r"<h1>(.*?)</h1>\s*<p>(.*?)</p>", body, re.S)
    return html.unescape(f"{found[1]}\n{found[2]}") if found else ""


class Recorder:
    def __init__(self) -> None:
        self.pages: list[str] = []
        self.programs: list[dict] = []
        self.windows: dict[str, Window] = {}

    # ---- 구성 ----
    def program(self, pid: str, name: str, windows: dict[str, str]) -> None:
        reset_database()
        self.windows = {key: Window(label) for key, label in windows.items()}
        self.programs.append({"id": pid, "name": name, "wins": windows, "chapters": []})

    def chapter(self, cid: str, label: str, title: str, desc: str, check: str) -> None:
        self.programs[-1]["chapters"].append(
            {"id": cid, "label": label, "title": title, "desc": desc, "check": check, "cmds": []})

    # ---- 동작 ----
    def visit(self, who: str, url: str, line: str, **say) -> None:
        """주소창에 URL 을 직접 입력한다."""
        self._act(who, "GET", url, line, {"addr": url}, [["addr", "주소 직접 입력"]], say)

    def click(self, who: str, url: str, line: str, **say) -> None:
        """화면에 있는 링크를 누른다."""
        self._require(who, f'href="{html.escape(url)}"')
        selector = f'main a[href="{url}"], a[href="{url}"]'
        self._act(who, "GET", url, line, {"click": selector}, [["view", "클릭", selector]], say)

    def submit(self, who: str, url: str, line: str, fields: dict | None = None, **say) -> None:
        """화면에 있는 폼을 채우고 제출한다. 숨은 필드(next 등)는 화면의 값을 그대로 보낸다."""
        form = self._find_form(who, url)
        hidden = dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"', form))
        data = {**{k: html.unescape(v) for k, v in hidden.items()}, **(fields or {})}
        method = "POST" if 'method="post"' in form else "GET"
        target = f'form[action="{url}"]'
        button = f"{target} button[type=submit]"
        view = {"click": button, "fill": {f'{target} [name="{k}"]': v for k, v in (fields or {}).items()}}
        at = [["view", "입력", target]] if fields else [["view", "클릭", button]]
        query = f"?{urlencode(data)}" if method == "GET" else ""
        self._act(who, method, url + query, line, view, at, say, data if method == "POST" else None)

    def curl(self, who: str | None, method: str, url: str, line: str, *, forge: int | None = None, **say) -> None:
        """화면을 거치지 않고 서버에 직접 요청한다."""
        client = Client(app)
        shown = ""
        if who:
            client.cookies = dict(self.windows[who].client.cookies)
            shown = f" -b {who}.cookie"
        if forge is not None:
            client.cookies["session"] = self._forge(client.cookies["session"], forge)
            shown = f" -b 'session=(user_id를 {forge}로 고친 쿠키)'"
        command = f"curl -iL{' -X POST' if method == 'POST' else ''}{shown} localhost:8000{url}"
        exchange = self._exchange(client, method, url, {} if method == "POST" else None)
        steps = [self._step("input", say["input"], {"term": [command, ""]}, [["view", "직접 요청"]], exchange)]
        chain = [exchange.request, *exchange.request["follow"]]
        output = "\n".join(f"HTTP/1.1 {r['status']}" + (f"  Location: {r['to']}" if r.get("to") else "") for r in chain)
        output += f"\n\n{page_message(exchange.body)}"
        steps += self._server_steps(say, {"term": [command, ""]}, exchange)
        if "page" in say:
            steps.append(self._step("page", say["page"], {"term": [command, output]},
                                    [["view", say["page"][2]]], exchange))
        self._add(who, line, steps)

    def code(self, path: str, marker: str, count: int, line: str, layer: int, cap: str, why: str,
             hot: tuple[str, ...] = (), *, comments: bool = True) -> None:
        """실제 소스에서 marker 가 있는 줄부터 count 줄을 보여 준다. hot: 강조할 줄에 들어 있는 글자.

        comments=False 면 주석 줄을 뺀다. 줄 번호는 원본 그대로라 빠진 곳을 알 수 있다.
        """
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
        start = next(i for i, source in enumerate(lines) if marker in source)
        excerpt = [
            [number, source] for number, source in enumerate(lines[start:start + count], start + 1)
            if comments or not source.lstrip().startswith("#")
        ]
        for needle in hot:
            if not any(needle in source for _, source in excerpt):
                raise ValueError(f"{path}: 강조할 코드가 발췌 범위에 없습니다: {needle}")
        marked = [number for number, source in excerpt if any(needle in source for needle in hot)]
        view = {"code": {"path": path, "lines": excerpt, "hot": marked}}
        step = {"op": "code", "cap": cap, "why": why, "view": view, "layer": layer,
                "at": [["view", "여기를 보세요", ".hot"]], "db": label_status(snapshot())}
        self._add(None, line, [step])

    # ---- 내부 ----
    def _act(self, who, method, url, line, view, at, say, data=None) -> None:
        window = self.windows[who]
        before = {"page": window.page, "url": window.url}
        exchange = self._exchange(window.client, method, url, data)
        window.page, window.url = self._page(exchange.body), exchange.url
        after = {"page": window.page, "url": window.url}
        steps = [self._step("input", say["input"], {**before, **view}, at, exchange)]
        steps += self._server_steps(say, before, exchange)
        cap, why, *spots = say["page"]
        steps.append(self._step("page", (cap, why), after, [["view", tag, sel] for sel, tag in spots], exchange))
        self._add(who, line, steps)

    def _server_steps(self, say: dict, view: dict, exchange: Exchange) -> list[dict]:
        unknown = set(say) - {"input", *OPS}
        if unknown:
            raise ValueError(f"알 수 없는 단계: {unknown}")
        steps = []
        for op in OPS[:-1]:
            if op in say:
                tag = say[op][2] if len(say[op]) > 2 else DEFAULT_TAGS[op]
                at = [[op, tag]] + ([["data", "바뀐 데이터"]] if op == "db" and exchange.before != exchange.after else [])
                steps.append(self._step(op, say[op], view, at, exchange))
        return steps

    @staticmethod
    def _step(op: str, words: tuple, view: dict, at: list, exchange: Exchange) -> dict:
        if op == "db":
            rows = diff(exchange.before, exchange.after)
        else:
            rows = exchange.after if op in ("resp", "page") else exchange.before
        return {"op": op, "cap": words[0], "why": words[1], "view": view, "at": at,
                "req": exchange.request, "stages": exchange.stages, "db": label_status(rows)}

    def _exchange(self, client: Client, method: str, url: str, data: dict | None) -> Exchange:
        clock.tick()
        before, cookie = snapshot(), client.cookies.get("session")
        trace = Tracer()
        with trace.watch():
            response = client.post(url, data) if method == "POST" else client.get(url)
        request = {"m": method, "url": url, "status": response.status, "to": response.location, "follow": []}
        stages = build_stages(trace, cookie, response.status)
        while response.location:
            if len(request["follow"]) >= MAX_REDIRECTS:
                raise RuntimeError(f"리다이렉트가 끝나지 않습니다: {url}")
            target = response.location
            response = client.get(target)
            request["follow"].append({"url": target, "status": response.status, "to": response.location})
        last = request["follow"][-1]["url"] if request["follow"] else url
        return Exchange(request, stages, before, snapshot(), response.text, last)

    def _add(self, who: str | None, line: str, steps: list[dict]) -> None:
        self.programs[-1]["chapters"][-1]["cmds"].append({"who": who, "line": line, "steps": steps})

    def _page(self, body: str) -> int:
        inner = re.search(r"<body>(.*)</body>", body, re.S)[1].strip()
        inner = re.sub(r"\s+autofocus|\s+onsubmit=\"[^\"]*\"", "", inner)
        if inner not in self.pages:
            self.pages.append(inner)
        return self.pages.index(inner)

    def _require(self, who: str, needle: str) -> None:
        page = self.windows[who].page
        if page < 0 or needle not in self.pages[page]:
            raise ValueError(f"{who} 화면({self.windows[who].url})에 없습니다: {needle}")

    def _find_form(self, who: str, url: str) -> str:
        self._require(who, f'action="{url}"')
        forms = re.findall(r"<form.*?</form>", self.pages[self.windows[who].page], re.S)
        return next(f for f in forms if f'action="{url}"' in f)

    @staticmethod
    def _forge(cookie: str, user_id: int) -> str:
        """서명은 그대로 두고 내용의 user_id 만 바꾼다 = 공격자가 할 수 있는 조작."""
        payload, signature = cookie.split(".", 1)
        content = base64.b64decode(payload).decode()
        forged = re.sub(r'"user_id": \d+', f'"user_id": {user_id}', content)
        return f"{base64.b64encode(forged.encode()).decode()}.{signature}"
