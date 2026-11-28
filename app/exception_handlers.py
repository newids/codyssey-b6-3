"""전역 예외 처리 (@app.exception_handler). 실패 상황을 한 곳에서 일관된 화면으로 안내한다.

| 예외                         | 응답                                         |
|------------------------------|----------------------------------------------|
| LoginRequiredError           | 303 → /login?next=원래주소 + "로그인이 필요합니다" |
| AppError(404/403/409/400)    | error.html + 해당 상태코드                    |
| HTTPException 404 (없는 URL) | error.html 404                               |
| RequestValidationError       | error.html 400 (예: /memos/abc)              |
| 그 밖의 예외                 | error.html 500 (상세 내용은 서버 로그에만)    |
"""

import logging
from urllib.parse import quote

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.auth.dependencies import find_session_user
from app.database import SessionLocal
from app.errors import AppError, LoginRequiredError
from app.flash import flash
from app.templating import templates

logger = logging.getLogger("uvicorn.error")


def _ensure_user_loaded(request: Request) -> None:
    """라우트가 매칭되지 않은 요청(404 등)은 의존성이 실행되지 않으므로 여기서 회원을 읽는다."""
    if hasattr(request.state, "user") or "session" not in request.scope:
        return
    with SessionLocal() as db:
        request.state.user = find_session_user(request, db)


def render_error(request: Request, status_code: int, title: str, message: str) -> HTMLResponse:
    _ensure_user_loaded(request)
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status_code": status_code, "title": title, "message": message},
        status_code=status_code,
    )


async def login_required_handler(request: Request, exc: LoginRequiredError) -> RedirectResponse:
    logger.info("Login required: path=%s", request.url.path)
    flash(request, "로그인이 필요한 페이지입니다. 로그인 후 이용해 주세요.", "info")
    return RedirectResponse(
        f"/login?next={quote(exc.next_path)}", status_code=status.HTTP_303_SEE_OTHER
    )


async def app_error_handler(request: Request, exc: AppError) -> HTMLResponse:
    logger.info("%s: %s path=%s", type(exc).__name__, exc.message, request.url.path)
    return render_error(request, exc.status_code, exc.title, exc.message)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> HTMLResponse:
    if exc.status_code == status.HTTP_404_NOT_FOUND:
        return render_error(request, 404, "페이지를 찾을 수 없습니다", "주소가 올바른지 확인해 주세요.")
    if exc.status_code == status.HTTP_405_METHOD_NOT_ALLOWED:
        return render_error(request, 405, "허용되지 않은 요청입니다", "화면의 버튼을 통해 이용해 주세요.")
    return render_error(request, exc.status_code, "요청을 처리할 수 없습니다", str(exc.detail))


async def validation_error_handler(request: Request, exc: RequestValidationError) -> HTMLResponse:
    logger.info("Invalid request: path=%s errors=%s", request.url.path, exc.errors())
    return render_error(request, 400, "잘못된 요청입니다", "주소나 입력값의 형식이 올바르지 않습니다.")


async def unexpected_error_handler(request: Request, exc: Exception) -> HTMLResponse:
    logger.exception("Unexpected error: path=%s", request.url.path)
    return render_error(
        request, 500, "일시적인 오류가 발생했습니다", "잠시 후 다시 시도해 주세요."
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(LoginRequiredError, login_required_handler)
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
