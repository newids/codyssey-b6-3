"""플래시 메시지: 리다이렉트 "다음 화면"에 한 번만 보여줄 안내문을 세션에 잠시 담아둔다.

B6-2 에서는 ?msg=created 처럼 URL 에 코드를 실었지만, 이제 세션이 있으므로 세션을 쓴다.
"""

from typing import Literal

from fastapi import Request

FlashKind = Literal["success", "error", "info"]
_FLASH_KEY = "_flash"


def flash(request: Request, text: str, kind: FlashKind = "success") -> None:
    request.session[_FLASH_KEY] = {"kind": kind, "text": text}


def pop_flash(request: Request) -> dict | None:
    if "session" not in request.scope:
        return None
    return request.session.pop(_FLASH_KEY, None)
