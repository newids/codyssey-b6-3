"""회원 라우터 (보호 경로): 회원 목록 / 회원 상세(그 회원과 주고받은 공유)."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.auth.dependencies import CurrentUser, require_login
from app.dependencies import get_member_service, get_memo_service, get_share_service
from app.services.member_service import MemberService
from app.services.memo_service import MemoService
from app.services.share_service import ShareService
from app.templating import templates

router = APIRouter(prefix="/members", tags=["members"], dependencies=[Depends(require_login)])


@router.get("", response_class=HTMLResponse)
def list_members(
    request: Request,
    service: MemberService = Depends(get_member_service),
) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "members/list.html", {"members": service.list_members()}
    )


@router.get("/{member_id}", response_class=HTMLResponse)
def member_detail(
    request: Request,
    member_id: int,
    current_user: CurrentUser,
    member_service: MemberService = Depends(get_member_service),
    memo_service: MemoService = Depends(get_memo_service),
    share_service: ShareService = Depends(get_share_service),
) -> HTMLResponse:
    profile = member_service.get_member(member_id)
    is_me = member_id == current_user.id
    context = {
        "profile": profile,
        "is_me": is_me,
        "my_memos": memo_service.list_my_memos(current_user) if is_me else [],
        "items": [] if is_me else share_service.list_between(current_user, member_id),
    }
    return templates.TemplateResponse(request, "members/detail.html", context)
