"""메모 저장소: DB 접근만 담당한다. 비즈니스 규칙(권한·상태)은 모른다."""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.memo import Memo
from app.models.share import Share, ShareStatus


class MemoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find_by_author(self, author_id: int, keyword: str | None = None) -> list[Memo]:
        stmt = select(Memo).where(Memo.author_id == author_id).options(selectinload(Memo.author))
        if keyword:
            pattern = f"%{keyword}%"
            stmt = stmt.where(Memo.title.like(pattern) | Memo.content.like(pattern))
        stmt = stmt.order_by(Memo.is_pinned.desc(), Memo.id.desc())
        return list(self.db.scalars(stmt))

    def find_shared_with(self, user_id: int, keyword: str | None = None) -> list[Memo]:
        """user 가 "수락한" 공유 메모 목록 (JOIN shares)."""
        stmt = (
            select(Memo)
            .join(Share, Share.memo_id == Memo.id)
            .where(Share.receiver_id == user_id, Share.status == ShareStatus.ACCEPTED)
            .options(selectinload(Memo.author))
        )
        if keyword:
            pattern = f"%{keyword}%"
            stmt = stmt.where(Memo.title.like(pattern) | Memo.content.like(pattern))
        return list(self.db.scalars(stmt.order_by(Memo.id.desc())).unique())

    def find_by_id(self, memo_id: int) -> Memo | None:
        # 상세 화면은 작성자 + 공유 목록 + 공유 받은 사람까지 쓰므로 미리 함께 로딩(N+1 방지)
        stmt = (
            select(Memo)
            .where(Memo.id == memo_id)
            .options(
                selectinload(Memo.author),
                selectinload(Memo.shares).selectinload(Share.receiver),
            )
        )
        return self.db.scalar(stmt)

    def create(self, author_id: int, title: str, content: str, is_pinned: bool) -> Memo:
        memo = Memo(author_id=author_id, title=title, content=content, is_pinned=is_pinned)
        self.db.add(memo)
        self.db.commit()
        return self.find_by_id(memo.id)  # type: ignore[return-value]

    def update(self, memo: Memo, title: str, content: str, is_pinned: bool) -> Memo:
        memo.title = title
        memo.content = content
        memo.is_pinned = is_pinned
        self.db.commit()
        self.db.refresh(memo)
        return memo

    def delete(self, memo: Memo) -> None:
        # ORM delete → Memo.shares 의 cascade="all, delete-orphan" 으로 공유 기록도 삭제
        self.db.delete(memo)
        self.db.commit()
