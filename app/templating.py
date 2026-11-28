"""Jinja2 템플릿 엔진 설정 (모든 라우터가 공유).

context_processor 로 모든 템플릿에 current_user 와 flash 를 자동 주입한다.
→ base.html 하나에서 "로그인 전/후" 메뉴를 다르게 그릴 수 있다.
"""

from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.flash import pop_flash

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def _auth_context(request: Request) -> dict:
    return {
        "current_user": getattr(request.state, "user", None),
        "flash": pop_flash(request),
    }


templates = Jinja2Templates(directory=TEMPLATES_DIR, context_processors=[_auth_context])
