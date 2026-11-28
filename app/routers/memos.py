"""메모 라우터 (보호 경로). 요청 받기 → 서비스 호출 → 템플릿 렌더링 또는 303 리다이렉트.

router 에 dependencies=[Depends(require_login)] 를 걸어, 이 파일의 "모든" 경로가
로그인 검사를 통과해야만 실행된다. (함수 하나에 깜빡 빠뜨려도 뚫리지 않는다)
"""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from app.auth.dependencies import CurrentUser, require_login
from app.dependencies import get_memo_service, get_share_service
from app.errors import DuplicateError, InvalidInputError
from app.flash import flash
from app.routers._common import form_errors, redirect
from app.schemas.memo import MemoForm
from app.schemas.share import ShareRequestForm
from app.services.memo_service import MemoService
from app.services.share_service import ShareService
from app.templating import templates

router = APIRouter(prefix="/memos", tags=["memos"], dependencies=[Depends(require_login)])

TITLE_MESSAGES = {"string_too_long": "제목은 100자, 내용은 10,000자 이하로 입력해 주세요."}


def _render_form(request: Request, *, action: str, heading: str, values: dict,
                 errors: dict, memo_id: int | None = None) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "memos/form.html",
        {"action": action, "heading": heading, "values": values,
         "errors": errors, "memo_id": memo_id},
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT if errors else status.HTTP_200_OK,
    )


@router.get("", response_class=HTMLResponse)
def list_memos(
    request: Request,
    current_user: CurrentUser,
    q: str = "",
    service: MemoService = Depends(get_memo_service),
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "memos/list.html",
        {
            "my_memos": service.list_my_memos(current_user, q),
            "shared_memos": service.list_shared_with_me(current_user, q),
            "q": q.strip(),
        },
    )


@router.get("/new", response_class=HTMLResponse)
def new_memo_form(request: Request) -> HTMLResponse:
    values = {"title": "", "content": "", "is_pinned": False}
    return _render_form(request, action="/memos", heading="새 메모 작성", values=values, errors={})


@router.post("", response_class=HTMLResponse)
def create_memo(
    request: Request,
    current_user: CurrentUser,
    title: str = Form(""),
    content: str = Form(""),
    is_pinned: bool = Form(False),
    service: MemoService = Depends(get_memo_service),
):
    values = {"title": title, "content": content, "is_pinned": is_pinned}
    try:
        form = MemoForm(**values)
    except ValidationError as error:
        return _render_form(request, action="/memos", heading="새 메모 작성",
                            values=values, errors=form_errors(error, TITLE_MESSAGES))
    memo = service.create_memo(current_user, form)
    flash(request, "메모가 등록되었습니다.")
    return redirect(f"/memos/{memo.id}")


@router.get("/{memo_id}", response_class=HTMLResponse)
def memo_detail(
    request: Request,
    memo_id: int,
    current_user: CurrentUser,
    memo_service: MemoService = Depends(get_memo_service),
    share_service: ShareService = Depends(get_share_service),
) -> HTMLResponse:
    memo = memo_service.get_memo(current_user, memo_id)  # 없으면 404, 권한 없으면 403
    is_owner = memo.author.id == current_user.id
    context = {"memo": memo, "is_owner": is_owner, "share_items": [], "candidates": []}
    if is_owner:
        context["share_items"] = share_service.list_for_memo(current_user, memo_id)
        context["candidates"] = share_service.receiver_candidates(current_user)
    return templates.TemplateResponse(request, "memos/detail.html", context)


@router.get("/{memo_id}/edit", response_class=HTMLResponse)
def edit_memo_form(
    request: Request,
    memo_id: int,
    current_user: CurrentUser,
    service: MemoService = Depends(get_memo_service),
) -> HTMLResponse:
    memo = service.get_own_memo(current_user, memo_id)
    values = {"title": memo.title, "content": memo.content, "is_pinned": memo.is_pinned}
    return _render_form(request, action=f"/memos/{memo_id}/edit", heading="메모 수정",
                        values=values, errors={}, memo_id=memo_id)


@router.post("/{memo_id}/edit", response_class=HTMLResponse)
def update_memo(
    request: Request,
    memo_id: int,
    current_user: CurrentUser,
    title: str = Form(""),
    content: str = Form(""),
    is_pinned: bool = Form(False),
    service: MemoService = Depends(get_memo_service),
):
    values = {"title": title, "content": content, "is_pinned": is_pinned}
    try:
        form = MemoForm(**values)
    except ValidationError as error:
        service.get_own_memo(current_user, memo_id)  # 없거나 남의 메모면 검증 오류보다 404/403 우선
        return _render_form(request, action=f"/memos/{memo_id}/edit", heading="메모 수정",
                            values=values, errors=form_errors(error, TITLE_MESSAGES),
                            memo_id=memo_id)
    service.update_memo(current_user, memo_id, form)
    flash(request, "메모가 수정되었습니다.")
    return redirect(f"/memos/{memo_id}")


@router.post("/{memo_id}/delete")
def delete_memo(
    request: Request,
    memo_id: int,
    current_user: CurrentUser,
    service: MemoService = Depends(get_memo_service),
):
    service.delete_memo(current_user, memo_id)
    flash(request, "메모와 해당 메모의 공유 기록이 삭제되었습니다.")
    return redirect("/memos")


@router.post("/{memo_id}/shares")
def request_share(
    request: Request,
    memo_id: int,
    current_user: CurrentUser,
    receiver_username: str = Form(""),
    message: str = Form(""),
    service: ShareService = Depends(get_share_service),
):
    """공유 요청 생성 → 상태 PENDING(대기중)으로 시작."""
    try:
        form = ShareRequestForm(receiver_username=receiver_username, message=message)
        share = service.request_share(current_user, memo_id, form)
    except ValidationError as error:
        messages = {"string_too_long": "메시지는 200자 이하로 입력해 주세요."}
        flash(request, next(iter(form_errors(error, messages).values())), "error")
        return redirect(f"/memos/{memo_id}")
    except (InvalidInputError, DuplicateError) as error:
        # 사용자가 고칠 수 있는 문제 → 같은 화면으로 돌아가 안내 (메모 없음/권한 없음은 전역 핸들러)
        flash(request, error.message, "error")
        return redirect(f"/memos/{memo_id}")
    flash(request, f"{share.receiver.display_name}님에게 공유를 요청했습니다. (상태: {share.status.label})")
    return redirect(f"/memos/{memo_id}")
