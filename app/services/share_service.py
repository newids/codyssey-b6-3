"""공유 요청 비즈니스 로직 — 이 서비스의 "상태 변경" 핵심.

상태 전이 규칙을 이 한 곳(TRANSITIONS)에 모은다.
라우터·템플릿은 "어떤 버튼을 보여줄지"도 여기(available_actions)에 물어본다.
→ 규칙이 한 곳에만 있으므로 화면과 서버 검증이 어긋나지 않는다.

    PENDING ──accept(받은 사람)──▶ ACCEPTED ──revoke(보낸 사람)──▶ REVOKED
       ├────reject(받은 사람)──▶ REJECTED
       └────cancel(보낸 사람)──▶ CANCELED
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from app.errors import (
    DuplicateError,
    ForbiddenError,
    InvalidInputError,
    InvalidStateError,
    NotFoundError,
)
from app.models.share import Share, ShareStatus
from app.models.user import User
from app.repositories.memo_repository import MemoRepository
from app.repositories.share_repository import ShareRepository
from app.repositories.user_repository import UserRepository
from app.schemas.share import ShareRead, ShareRequestForm
from app.schemas.user import UserBrief

Actor = Literal["sender", "receiver"]


@dataclass(frozen=True)
class ShareAction:
    name: str
    label: str
    actor: Actor
    from_status: ShareStatus
    to_status: ShareStatus
    is_danger: bool = False


TRANSITIONS: dict[str, ShareAction] = {
    a.name: a
    for a in (
        ShareAction("accept", "수락", "receiver", ShareStatus.PENDING, ShareStatus.ACCEPTED),
        ShareAction("reject", "거절", "receiver", ShareStatus.PENDING, ShareStatus.REJECTED, True),
        ShareAction("cancel", "요청 취소", "sender", ShareStatus.PENDING, ShareStatus.CANCELED, True),
        ShareAction("revoke", "공유 해제", "sender", ShareStatus.ACCEPTED, ShareStatus.REVOKED, True),
    )
}


@dataclass(frozen=True)
class ShareItem:
    """화면 한 줄: 공유 정보 + 지금 로그인한 회원이 누를 수 있는 버튼들."""

    share: ShareRead
    actions: tuple[ShareAction, ...]


@dataclass(frozen=True)
class TransitionResult:
    share: ShareRead
    before: ShareStatus
    after: ShareStatus


def _actor_id(share: Share, actor: Actor) -> int:
    return share.sender_id if actor == "sender" else share.receiver_id


def available_actions(share: Share, user_id: int) -> tuple[ShareAction, ...]:
    return tuple(
        a for a in TRANSITIONS.values()
        if a.from_status == share.status and _actor_id(share, a.actor) == user_id
    )


class ShareService:
    def __init__(
        self,
        shares: ShareRepository,
        memos: MemoRepository,
        users: UserRepository,
        clock: Callable[[], datetime] = datetime.now,
    ) -> None:
        self.shares = shares
        self.memos = memos
        self.users = users
        self.clock = clock

    def request_share(self, sender: User, memo_id: int, form: ShareRequestForm) -> ShareRead:
        memo = self.memos.find_by_id(memo_id)
        if memo is None:
            raise NotFoundError(f"{memo_id}번 메모를 찾을 수 없습니다.")
        if memo.author_id != sender.id:
            raise ForbiddenError("작성자 본인만 메모를 공유할 수 있습니다.")
        receiver = self.users.find_by_username(form.receiver_username)
        if receiver is None:
            raise InvalidInputError(f"'{form.receiver_username}' 회원을 찾을 수 없습니다.")
        if receiver.id == sender.id:
            raise InvalidInputError("자기 자신에게는 공유할 수 없습니다.")
        if self.shares.find_active(memo_id, receiver.id) is not None:
            raise DuplicateError(
                f"{receiver.display_name}님에게 이미 대기중이거나 수락된 공유가 있습니다."
            )
        share = self.shares.create(memo_id, sender.id, receiver.id, form.message)
        return ShareRead.model_validate(share)

    def transition(self, user: User, share_id: int, action_name: str) -> TransitionResult:
        """상태 변경의 유일한 입구. 권한 → 현재 상태 → 변경 순서로 검사한다."""
        action = TRANSITIONS.get(action_name)
        if action is None:
            raise NotFoundError(f"알 수 없는 작업입니다: {action_name}")
        share = self.shares.find_by_id(share_id)
        if share is None:
            raise NotFoundError(f"{share_id}번 공유 요청을 찾을 수 없습니다.")
        if _actor_id(share, action.actor) != user.id:
            who = "받은 사람" if action.actor == "receiver" else "보낸 사람"
            raise ForbiddenError(f"'{action.label}'은(는) 공유 요청을 {who}만 할 수 있습니다.")
        before = share.status
        if before != action.from_status:
            raise InvalidStateError(
                f"'{before.label}' 상태에서는 '{action.label}'할 수 없습니다. "
                f"('{action.from_status.label}' 상태에서만 가능)"
            )
        if not self.shares.update_status(share, before, action.to_status, self.clock()):
            # 검사 직후 다른 요청이 먼저 상태를 바꿨다 (예: 수락과 취소를 동시에 누름)
            raise InvalidStateError("다른 요청이 먼저 처리되었습니다. 화면을 새로고침해 주세요.")
        return TransitionResult(ShareRead.model_validate(share), before, share.status)

    def list_items(
        self, user: User, *, received: bool, status: ShareStatus | None = None
    ) -> list[ShareItem]:
        shares = self.shares.find_for_user(user.id, received=received, status=status)
        return [self._item(s, user.id) for s in shares]

    def list_for_memo(self, user: User, memo_id: int) -> list[ShareItem]:
        return [self._item(s, user.id) for s in self.shares.find_for_memo(memo_id)]

    def list_between(self, user: User, other_id: int) -> list[ShareItem]:
        return [self._item(s, user.id) for s in self.shares.find_between(user.id, other_id)]

    def pending_count(self, user: User) -> int:
        return self.shares.count_pending_received(user.id)

    def receiver_candidates(self, user: User) -> list[UserBrief]:
        return [UserBrief.model_validate(u) for u in self.users.find_others(user.id)]

    @staticmethod
    def _item(share: Share, user_id: int) -> ShareItem:
        return ShareItem(ShareRead.model_validate(share), available_actions(share, user_id))
