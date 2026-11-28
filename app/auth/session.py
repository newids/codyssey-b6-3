"""세션 기반 인증의 저장소 역할.

SessionMiddleware 가 request.session(dict)을 서명된 쿠키로 브라우저에 보관한다.
쿠키는 서명(itsdangerous)되어 있어 사용자가 user_id 를 바꾸면 서명 검증에 실패한다.
"""

from fastapi import Request

SESSION_USER_KEY = "user_id"


def login_user(request: Request, user_id: int) -> None:
    # 로그인 직전에 기존 세션 내용을 비운다 (이전 사용자의 흔적·세션 고정 공격 방지)
    request.session.clear()
    request.session[SESSION_USER_KEY] = user_id


def logout_user(request: Request) -> None:
    request.session.clear()


def get_session_user_id(request: Request) -> int | None:
    value = request.session.get(SESSION_USER_KEY)
    return value if isinstance(value, int) else None


def safe_next_path(next_path: str | None, default: str = "/memos") -> str:
    """로그인 후 돌아갈 주소. 우리 사이트 내부 경로만 허용한다 (오픈 리다이렉트 방지).

    "/memos/1" → 허용,  "https://evil.com" · "//evil.com" · "/\\evil.com" → 기본값
    """
    if not next_path or not next_path.startswith("/") or next_path.startswith(("//", "/\\")):
        return default
    return next_path
