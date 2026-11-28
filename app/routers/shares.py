"""공유함 라우터 (보호 경로): 받은/보낸 공유 요청 목록 + 상태 변경(수락·거절·취소·해제)."""

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse

from app.auth.dependencies import CurrentUser, require_login
from app.auth.session import safe_next_path
from app.dependencies import get_share_service
from app.errors import InvalidStateError
from app.flash import flash
from app.models.share import ShareStatus
from app.routers._common import redirect
from app.services.share_service import ShareService
from app.templating import templates

router = APIRouter(prefix="/shares", tags=["shares"], dependencies=[Depends(require_login)])

BOXES = {"received": "받은 요청", "sent": "보낸 요청"}


@router.get("", response_class=HTMLResponse)
def list_shares(
    request: Request,
    current_user: CurrentUser,
    box: str = "received",
    status: str = "",
    service: ShareService = Depends(get_share_service),
) -> HTMLResponse:
    box = box if box in BOXES else "received"
    # 쿼리 파라미터 → Enum. 모르는 값이면 필터 없이 전체 (보너스: 검색/필터)
    status_filter = ShareStatus.__members__.get(status.upper()) if status else None
    items = service.list_items(current_user, received=box == "received", status=status_filter)
    return templates.TemplateResponse(
        request,
        "shares/list.html",
        {
            "items": items,
            "box": box,
            "boxes": BOXES,
            "status": status_filter,
            "statuses": list(ShareStatus),
            "pending_count": service.pending_count(current_user),
        },
    )


@router.post("/{share_id}/{action}")
def change_status(
    request: Request,
    share_id: int,
    action: str,
    current_user: CurrentUser,
    next: str = Form(""),
    service: ShareService = Depends(get_share_service),
):
    """상태 변경. 결과 문구에 "변경 전 → 변경 후"를 함께 보여준다."""
    back = safe_next_path(next, default="/shares")
    try:
        result = service.transition(current_user, share_id, action)
    except InvalidStateError as error:
        flash(request, error.message, "error")
        return redirect(back)
    flash(
        request,
        f"'{result.share.memo.title}' 공유 상태가 변경되었습니다: "
        f"{result.before.label} → {result.after.label}",
    )
    return redirect(back)
