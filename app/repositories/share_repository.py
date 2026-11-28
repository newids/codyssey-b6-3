"""공유 요청 저장소."""

from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.errors import DuplicateError
from app.models.share import Share, ShareStatus

_EAGER = (selectinload(Share.memo), selectinload(Share.sender), selectinload(Share.receiver))


class ShareRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find_by_id(self, share_id: int) -> Share | None:
        return self.db.scalar(select(Share).where(Share.id == share_id).options(*_EAGER))

    def find_for_user(
        self, user_id: int, *, received: bool, status: ShareStatus | None = None
    ) -> list[Share]:
        """받은(received=True) 또는 보낸 공유 요청 목록 + 선택적 상태 필터 (동적 쿼리)."""
        column = Share.receiver_id if received else Share.sender_id
        stmt = select(Share).where(column == user_id).options(*_EAGER)
        if status is not None:
            stmt = stmt.where(Share.status == status)
        return list(self.db.scalars(stmt.order_by(Share.id.desc())))

    def find_for_memo(self, memo_id: int) -> list[Share]:
        stmt = select(Share).where(Share.memo_id == memo_id).options(*_EAGER)
        return list(self.db.scalars(stmt.order_by(Share.id.desc())))

    def find_between(self, user_id: int, other_id: int) -> list[Share]:
        """두 회원이 주고받은 모든 공유 (방향 무관)."""
        stmt = (
            select(Share)
            .where(
                ((Share.sender_id == user_id) & (Share.receiver_id == other_id))
                | ((Share.sender_id == other_id) & (Share.receiver_id == user_id))
            )
            .options(*_EAGER)
            .order_by(Share.id.desc())
        )
        return list(self.db.scalars(stmt))

    def find_active(self, memo_id: int, receiver_id: int) -> Share | None:
        """같은 메모·같은 받는 사람에 대한 대기중/수락됨 공유 (중복 요청 방지용)."""
        stmt = select(Share).where(
            Share.memo_id == memo_id,
            Share.receiver_id == receiver_id,
            Share.status.in_([ShareStatus.PENDING, ShareStatus.ACCEPTED]),
        )
        return self.db.scalar(stmt)

    def has_access(self, memo_id: int, user_id: int) -> bool:
        stmt = select(Share.id).where(
            Share.memo_id == memo_id,
            Share.receiver_id == user_id,
            Share.status == ShareStatus.ACCEPTED,
        )
        return self.db.scalar(stmt) is not None

    def count_pending_received(self, user_id: int) -> int:
        stmt = select(func.count(Share.id)).where(
            Share.receiver_id == user_id, Share.status == ShareStatus.PENDING
        )
        return int(self.db.scalar(stmt) or 0)

    def create(self, memo_id: int, sender_id: int, receiver_id: int, message: str) -> Share:
        share = Share(memo_id=memo_id, sender_id=sender_id, receiver_id=receiver_id, message=message)
        self.db.add(share)
        try:
            self.db.commit()
        except IntegrityError as error:  # 동시 요청이 서비스 검사를 함께 통과한 경우
            self.db.rollback()
            raise DuplicateError("이미 대기중이거나 수락된 공유가 있습니다.") from error
        return self.find_by_id(share.id)  # type: ignore[return-value]

    def update_status(
        self, share: Share, expected: ShareStatus, status: ShareStatus, at: datetime
    ) -> bool:
        """조건부 UPDATE: 현재 상태가 expected 일 때만 바꾼다 (동시 요청에도 전이 규칙 보장).

        UPDATE shares SET status=?, responded_at=? WHERE id=? AND status=?
        """
        result = self.db.execute(
            update(Share)
            .where(Share.id == share.id, Share.status == expected)
            .values(status=status, responded_at=at)
            .execution_options(synchronize_session=False)
        )
        self.db.commit()
        if result.rowcount != 1:
            return False
        self.db.refresh(share)
        return True
