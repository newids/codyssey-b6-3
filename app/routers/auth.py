"""인증 라우터 (공개 경로): 로그인 / 회원가입 / 로그아웃."""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from app.auth.session import login_user, logout_user, safe_next_path
from app.dependencies import get_auth_service
from app.errors import DuplicateError
from app.flash import flash
from app.routers._common import form_errors, redirect
from app.schemas.user import LoginForm, SignupForm
from app.services.auth_service import AuthService
from app.templating import templates

router = APIRouter(tags=["auth"])

LOGIN_FAILED = "아이디 또는 비밀번호가 올바르지 않습니다."


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request, next: str = ""):
    if request.state.user is not None:  # 이미 로그인 → 로그인 화면이 필요 없다
        return redirect(safe_next_path(next))
    return templates.TemplateResponse(
        request, "auth/login.html", {"next": safe_next_path(next), "username": "", "error": None}
    )


@router.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form(""),
    service: AuthService = Depends(get_auth_service),
):
    next_path = safe_next_path(next)
    user = service.authenticate(LoginForm(username=username, password=password))
    if user is None:
        # 실패: 401 + 같은 화면에 오류 문구 (입력한 아이디는 유지, 비밀번호는 비움)
        return templates.TemplateResponse(
            request,
            "auth/login.html",
            {"next": next_path, "username": username, "error": LOGIN_FAILED},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    login_user(request, user.id)
    flash(request, f"로그인되었습니다. {user.display_name}님 환영합니다!")
    return redirect(next_path)


@router.post("/logout")
def logout(request: Request):
    logout_user(request)
    flash(request, "로그아웃되었습니다.", "info")
    return redirect("/")


@router.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    if request.state.user is not None:
        return redirect("/memos")
    return _render_signup(request, values={}, errors={})


@router.post("/signup", response_class=HTMLResponse)
def signup(
    request: Request,
    username: str = Form(""),
    display_name: str = Form(""),
    password: str = Form(""),
    password_confirm: str = Form(""),
    service: AuthService = Depends(get_auth_service),
):
    values = {"username": username, "display_name": display_name}
    try:
        form = SignupForm(
            username=username, display_name=display_name,
            password=password, password_confirm=password_confirm,
        )
        user = service.register(form)
    except ValidationError as error:
        return _render_signup(request, values, form_errors(error, {"string_too_long": "20자 이하로 입력해 주세요."}))
    except DuplicateError as error:
        return _render_signup(request, values, {"username": error.message})
    login_user(request, user.id)  # 가입 즉시 로그인
    flash(request, f"가입을 환영합니다, {user.display_name}님! 첫 메모를 작성해 보세요.")
    return redirect("/memos")


def _render_signup(request: Request, values: dict, errors: dict) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "auth/signup.html",
        {"values": values, "errors": errors},
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT if errors else status.HTTP_200_OK,
    )
