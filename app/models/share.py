"""Share(공유 요청) 모델 = shares 테이블. 회원과 회원을 "메모"로 연결한다.

User ↔ Memo 를 N:M(여러 회원이 여러 메모를 공유받음)으로 직접 매핑하지 않고,
상태(status)·메시지·시각을 가진 "중간 모델"로 풀었다.

연관관계 (모두 N:1, 양방향)
- Share N : 1 Memo  (memo     <-> Memo.shares)
- Share N : 1 User  (sender   <-> User.sent_shares)      요청 보낸 사람 = 메모 작성자
- Share N : 1 User  (receiver <-> User.received_shares)  요청 받은 사람

상태(status) 흐름 — 실제 전이 규칙은 services/share_service.py 가 강제한다.
    PENDING(대기중) ─수락→ ACCEPTED(수락됨) ─공유 해제→ REVOKED(해제됨)
        │ ├─거절→ REJECTED(거절됨)
        │ └─취소→ CANCELED(취소됨)
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.memo import Memo
    from app.models.user import User

MESSAGE_MAX_LENGTH = 200


class ShareStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CANCELED = "CANCELED"
    REVOKED = "REVOKED"

    @property
    def label(self) -> str:
        return STATUS_LABELS[self]


STATUS_LABELS = {
    ShareStatus.PENDING: "대기중",
    ShareStatus.ACCEPTED: "수락됨",
    ShareStatus.REJECTED: "거절됨",
    ShareStatus.CANCELED: "취소됨",
    ShareStatus.REVOKED: "해제됨",
}


_ACTIVE = text("status IN ('PENDING', 'ACCEPTED')")


class Share(Base):
    __tablename__ = "shares"
    # 같은 메모·같은 받는 사람에게 "진행 중(대기중/수락됨)" 공유는 하나만 허용 (부분 유니크 인덱스).
    # 서비스의 중복 검사만으로는 더블클릭·동시 요청을 막을 수 없어서 DB 가 최종 방어선이 된다.
    __table_args__ = (
        Index(
            "uq_shares_active_memo_receiver", "memo_id", "receiver_id",
            unique=True, sqlite_where=_ACTIVE, postgresql_where=_ACTIVE,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    memo_id: Mapped[int] = mapped_column(
        ForeignKey("memos.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sender_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    receiver_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    message: Mapped[str] = mapped_column(String(MESSAGE_MAX_LENGTH), nullable=False, default="")
    # native_enum=False → DB 에는 'PENDING' 같은 문자열(VARCHAR)로 저장 (SQLite/PostgreSQL 공통)
    status: Mapped[ShareStatus] = mapped_column(
        Enum(ShareStatus, native_enum=False, length=10),
        default=ShareStatus.PENDING,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    # 마지막으로 상태가 바뀐 시각 (대기중이면 None)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    memo: Mapped[Memo] = relationship(back_populates="shares")
    sender: Mapped[User] = relationship(back_populates="sent_shares", foreign_keys=[sender_id])
    receiver: Mapped[User] = relationship(
        back_populates="received_shares", foreign_keys=[receiver_id]
    )

    def __repr__(self) -> str:
        return f"<Share id={self.id} memo_id={self.memo_id} status={self.status.value}>"
