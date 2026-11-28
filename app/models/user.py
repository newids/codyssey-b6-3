"""User(회원) 모델 = users 테이블.

연관관계 (모두 양방향, back_populates 로 반대편 속성 이름을 서로 지정)
- User 1 : N Memo   (memos          <-> Memo.author)
- User 1 : N Share  (sent_shares    <-> Share.sender)    내가 보낸 공유 요청
- User 1 : N Share  (received_shares<-> Share.receiver)  내가 받은 공유 요청
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.memo import Memo
    from app.models.share import Share

USERNAME_MAX_LENGTH = 20
DISPLAY_NAME_MAX_LENGTH = 20


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 로그인 ID. 중복 불가(UNIQUE) + 로그인 시 조회하므로 index
    username: Mapped[str] = mapped_column(
        String(USERNAME_MAX_LENGTH), unique=True, index=True, nullable=False
    )
    display_name: Mapped[str] = mapped_column(String(DISPLAY_NAME_MAX_LENGTH), nullable=False)
    # 평문 비밀번호는 저장하지 않는다. bcrypt 해시 문자열(60자)만 저장.
    password_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)

    # [삭제 정책] 회원이 탈퇴하면 그 회원이 쓴 메모도 함께 삭제한다 (cascade="all, delete-orphan").
    # 이유: 메모는 "작성자의 개인 기록"이라 작성자 없이 남을 의미가 없고,
    #       author_id 가 NOT NULL 이므로 고아 메모(작성자 없는 메모)를 허용하지 않는다.
    memos: Mapped[list[Memo]] = relationship(
        back_populates="author", cascade="all, delete-orphan", order_by="Memo.id.desc()"
    )
    # Share 는 users 를 FK 2개(sender_id, receiver_id)로 참조한다.
    # → 어느 FK 를 쓰는 관계인지 foreign_keys 로 꼭 알려줘야 SQLAlchemy 가 헷갈리지 않는다.
    # [삭제 정책] 보낸/받은 공유 기록도 함께 삭제한다. 상대방이 사라진 공유 요청은
    #       수락·거절할 수 없는 "죽은 상태"가 되기 때문이다.
    sent_shares: Mapped[list[Share]] = relationship(
        back_populates="sender",
        foreign_keys="Share.sender_id",
        cascade="all, delete-orphan",
    )
    received_shares: Mapped[list[Share]] = relationship(
        back_populates="receiver",
        foreign_keys="Share.receiver_id",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r}>"
