"""공유 요청 DTO."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.share import MESSAGE_MAX_LENGTH, ShareStatus
from app.schemas.user import UserBrief


class ShareRequestForm(BaseModel):
    model_config = ConfigDict(frozen=True)

    receiver_username: str
    message: str = Field(default="", max_length=MESSAGE_MAX_LENGTH)

    @field_validator("receiver_username", "message", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("receiver_username")
    @classmethod
    def receiver_required(cls, value: str) -> str:
        if not value:
            raise ValueError("공유할 회원을 선택해 주세요.")
        return value.lower()


class MemoBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int
    title: str


class ShareInMemo(BaseModel):
    """메모 상세에 들어가는 공유 정보 (memo 필드 없음 → 순환 방지)."""

    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int
    status: ShareStatus
    message: str
    created_at: datetime
    responded_at: datetime | None
    receiver: UserBrief


class ShareRead(BaseModel):
    """공유함(보낸/받은 요청) 화면용."""

    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int
    status: ShareStatus
    message: str
    created_at: datetime
    responded_at: datetime | None
    memo: MemoBrief
    sender: UserBrief
    receiver: UserBrief
