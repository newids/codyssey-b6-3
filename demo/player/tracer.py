"""요청 1건이 지나간 함수와 쓰기 SQL 을 기록한다. 앱 코드는 고치지 않는다.

sys.settrace 로 app/ 아래 함수의 호출·반환·예외를 관찰한다. FastAPI 는 동기 라우터를 작업 스레드에서
실행하므로 threading.settrace 도 함께 건다.
"""

import sys
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import event

from app_env import ROOT, engine

APP_DIR = ROOT / "app"
LAYERS = ("auth", "routers", "services", "repositories")
MAX_PARAM_LENGTH = 24


@dataclass
class Call:
    layer: str
    name: str
    path: str
    line: int
    code: object
    caller: str
    text: str = ""
    error: Exception | None = None

    @property
    def ref(self) -> str:
        return f"{self.path}:{self.line}"


def _locate(frame) -> tuple[str, str]:
    """(계층, app 기준 상대 경로). 앱 밖의 코드면 빈 문자열."""
    filename = frame.f_code.co_filename
    if not filename.startswith(str(APP_DIR)):
        return "", ""
    path = filename[len(str(APP_DIR)) + 1:]
    return path.split("/", 1)[0], path


def _caller_layer(frame) -> str:
    back = frame.f_back
    while back is not None:
        layer, _ = _locate(back)
        if layer in LAYERS:
            return layer
        back = back.f_back
    return ""


def describe(value) -> str:
    """반환값을 화면에 쓸 짧은 문구로 바꾼다."""
    if hasattr(value, "before") and hasattr(value, "after"):
        return f"{value.before.label} → {value.after.label}"
    if isinstance(value, list):
        return f"{len(value)}건"
    for name in ("display_name", "title"):
        if isinstance(getattr(value, name, None), str):
            return getattr(value, name)
    if hasattr(value, "status") and hasattr(value.status, "label"):
        return value.status.label
    if hasattr(value, "user"):
        return value.user.display_name
    return str(value) if isinstance(value, (int, bool)) else ""


def _format_param(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, datetime):
        value = str(value)
    if not isinstance(value, str):
        return str(value)
    if value.startswith("$2b$"):
        return "'$2b$12$…'"  # bcrypt 해시는 솔트 때문에 실행마다 달라진다
    value = value.removesuffix(".000000").replace("\n", " ")
    return f"'{value if len(value) <= MAX_PARAM_LENGTH else value[:MAX_PARAM_LENGTH] + '…'}'"


def format_sql(statement: str, parameters, executemany: bool) -> str:
    rows = parameters if executemany else [parameters]
    parts = " ".join(statement.split()).split("?")
    filled = parts[0] + "".join(
        _format_param(value) + part for value, part in zip(rows[0], parts[1:], strict=True)
    )
    return filled + (f"  ({len(rows)}건)" if len(rows) > 1 else "")


class Tracer:
    def __init__(self) -> None:
        self.calls: list[Call] = []
        self.writes: list[str] = []

    def _on_call(self, frame, event_name, _arg):
        layer, path = _locate(frame)
        name = frame.f_code.co_name
        if event_name != "call" or layer not in LAYERS or name.startswith(("<", "__")):
            return None
        owner = frame.f_locals.get("self")
        full_name = f"{type(owner).__name__}.{name}" if owner is not None else name
        call = Call(layer, full_name, path, frame.f_code.co_firstlineno, frame.f_code,
                    _caller_layer(frame))
        self.calls.append(call)
        frame.f_trace_lines = False

        def local(_frame, kind, arg):
            if kind == "exception":
                call.error = arg[1]
            elif kind == "return" and arg is not None:
                call.error = None
                call.text = describe(arg)
            return local

        return local

    def _on_sql(self, _conn, _cursor, statement, parameters, _context, executemany) -> None:
        if statement.startswith(("INSERT", "UPDATE", "DELETE")):
            self.writes.append(format_sql(statement, parameters, executemany))

    @contextmanager
    def watch(self):
        event.listen(engine, "before_cursor_execute", self._on_sql)
        threading.settrace(self._on_call)
        sys.settrace(self._on_call)
        try:
            yield self
        finally:
            sys.settrace(None)
            threading.settrace(None)
            event.remove(engine, "before_cursor_execute", self._on_sql)

    def find(self, name: str) -> Call | None:
        return next((c for c in self.calls if c.name == name), None)
