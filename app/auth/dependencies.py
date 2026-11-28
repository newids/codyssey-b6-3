"""인증·인가 Depends 함수.

흐름
  요청 → load_current_user (앱 전역 의존성)
           세션의 user_id → DB 에서 User 조회 → request.state.user 에 보관 (없으면 None)
       → require_login (보호 라우터의 의존성)
           request.state.user 가 None 이면 LoginRequiredError
           → main.py 의 예외 핸들러가 /login?next=원래주소 로 303 리다이렉트
       → 라우터 함수는 current_user: CurrentUser 로 "로그인한 회원"을 받아 쓴다
"""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.auth.session import get_session_user_id, logout_user
from app.database import get_db
from app.errors import LoginRequiredError
from app.models.user import User
from app.repositories.user_repository import UserRepository


def find_session_user(request: Request, db: Session) -> User | None:
    """세션 쿠키 → User. 탈퇴 등으로 사라진 회원이면 세션을 비우고 None."""
    user_id = get_session_user_id(request)
    if user_id is None:
        return None
    user = UserRepository(db).find_by_id(user_id)
    if user is None:
        logout_user(request)
    return user


def load_current_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    """모든 요청에서 실행 (FastAPI(dependencies=[...])). 화면(UI)이 로그인 여부를 알 수 있게 한다."""
    user = find_session_user(request, db)
    request.state.user = user
    return user


def require_login(request: Request, db: Session = Depends(get_db)) -> User:
    """보호 경로의 관문. 로그인하지 않았으면 여기서 요청이 끝난다(라우터 함수는 실행되지 않음)."""
    user = getattr(request.state, "user", None) or find_session_user(request, db)
    if user is None:
        next_path = request.url.path if request.method == "GET" else "/memos"
        if request.method == "GET" and request.url.query:
            next_path = f"{next_path}?{request.url.query}"
        raise LoginRequiredError(next_path)
    return user


# 라우터에서 `current_user: CurrentUser` 한 줄로 로그인 회원을 주입받는다
CurrentUser = Annotated[User, Depends(require_login)]
