"""홈 화면 (공개). 로그인 여부에 따라 소개 화면 / 내 대시보드를 보여준다."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.dependencies import get_memo_service, get_share_service
from app.services.memo_service import MemoService
from app.services.share_service import ShareService
from app.templating import templates

router = APIRouter(tags=["home"])


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    memo_service: MemoService = Depends(get_memo_service),
    share_service: ShareService = Depends(get_share_service),
) -> HTMLResponse:
    user = request.state.user
    stats = None
    if user is not None:
        stats = {
            "my_memos": len(memo_service.list_my_memos(user)),
            "shared_with_me": len(memo_service.list_shared_with_me(user)),
            "pending": share_service.pending_count(user),
        }
    return templates.TemplateResponse(request, "home.html", {"stats": stats})
