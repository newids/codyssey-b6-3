"""Memo(메모) 모델 = memos 테이블. B6-2 메모에 "작성자(author)"를 추가했다.

연관관계
- Memo N : 1 User   (author <-> User.memos)     FK: memos.author_id
- Memo 1 : N Share  (shares <-> Share.memo)     이 메모를 누구에게 공유했는지
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.share import Share
    from app.models.user import User

TITLE_MAX_LENGTH = 100
CONTENT_MAX_LENGTH = 10_000


class Memo(Base):
    __tablename__ = "memos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(TITLE_MAX_LENGTH), nullable=False, index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_pinned: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now, nullable=False
    )
    # N:1 의 "N 쪽"이 FK 를 가진다. ondelete="CASCADE" 는 DB 레벨 안전장치(ORM 을 안 거친 삭제 대비)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )

    author: Mapped[User] = relationship(back_populates="memos")
    # [삭제 정책] 메모를 지우면 그 메모의 공유 기록도 모두 지운다 (cascade="all, delete-orphan").
    # 이유: 공유는 "이 메모를 볼 권한"이므로 대상 메모가 없으면 의미가 없다.
    #       수동 삭제로 두면 지우는 것을 잊었을 때 존재하지 않는 메모를 가리키는 공유가 남는다.
    shares: Mapped[list[Share]] = relationship(
        back_populates="memo", cascade="all, delete-orphan", order_by="Share.id.desc()"
    )

    def __repr__(self) -> str:
        return f"<Memo id={self.id} title={self.title!r} author_id={self.author_id}>"
