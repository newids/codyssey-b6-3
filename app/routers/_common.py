"""라우터 공용 도우미."""

from fastapi import status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError


def redirect(url: str) -> RedirectResponse:
    # 303: "POST 처리 끝, 이 URL 을 GET 으로 다시 요청하라" (PRG 패턴)
    return RedirectResponse(url=url, status_code=status.HTTP_303_SEE_OTHER)


def form_errors(error: ValidationError, messages: dict[str, str] | None = None) -> dict[str, str]:
    """Pydantic 검증 오류 → {필드명: 사용자용 메시지}. 모델 전체 오류는 '__all__' 키."""
    errors: dict[str, str] = {}
    for item in error.errors():
        field = str(item["loc"][0]) if item["loc"] else "__all__"
        default = str(item["msg"]).removeprefix("Value error, ")
        errors.setdefault(field, (messages or {}).get(item["type"], default))
    return errors
