"""메모 DTO.

- MemoForm   : 폼 입력 → 서비스 (검증 포함)
- MemoRead   : 목록 한 줄 (작성자 포함)
- MemoDetail : 상세 화면 (작성자 + 공유 목록 포함)

ORM 객체를 템플릿에 그대로 넘기지 않고 DTO 로 바꾼다.
양방향 관계(Memo.shares ↔ Share.memo)를 DTO 에서는 "한 방향"만 담아 순환 참조를 끊는다.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.memo import CONTENT_MAX_LENGTH, TITLE_MAX_LENGTH
from app.schemas.share import ShareInMemo
from app.schemas.user import UserBrief


class MemoForm(BaseModel):
    model_config = ConfigDict(frozen=True)

    title: str = Field(max_length=TITLE_MAX_LENGTH)
    content: str = Field(default="", max_length=CONTENT_MAX_LENGTH)
    is_pinned: bool = False

    @field_validator("title", "content", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("title")
    @classmethod
    def title_required(cls, value: str) -> str:
        if not value:
            raise ValueError("제목은 필수 입력값입니다.")
        return value


class MemoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int
    title: str
    content: str
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    author: UserBrief  # N:1 관계 → 작성자 객체


class MemoDetail(MemoRead):
    shares: list[ShareInMemo]  # 1:N 관계 → 이 메모의 공유 목록 (Share 쪽에서 memo 는 다시 담지 않음)
