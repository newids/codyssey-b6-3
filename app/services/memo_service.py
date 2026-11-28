"""메모 비즈니스 로직: 소유자/공유 권한 확인 + ORM → DTO 변환. HTTP 도 SQL 도 모른다."""

from app.errors import ForbiddenError, NotFoundError
from app.models.memo import Memo
from app.models.user import User
from app.repositories.memo_repository import MemoRepository
from app.repositories.share_repository import ShareRepository
from app.schemas.memo import MemoDetail, MemoForm, MemoRead


class MemoService:
    def __init__(self, memos: MemoRepository, shares: ShareRepository) -> None:
        self.memos = memos
        self.shares = shares

    def list_my_memos(self, user: User, keyword: str | None = None) -> list[MemoRead]:
        normalized = (keyword or "").strip() or None
        return [MemoRead.model_validate(m) for m in self.memos.find_by_author(user.id, normalized)]

    def list_shared_with_me(self, user: User, keyword: str | None = None) -> list[MemoRead]:
        normalized = (keyword or "").strip() or None
        return [MemoRead.model_validate(m) for m in self.memos.find_shared_with(user.id, normalized)]

    def get_memo(self, user: User, memo_id: int) -> MemoDetail:
        """읽기 권한: 작성자 본인 또는 공유를 "수락"한 회원."""
        memo = self._find(memo_id)
        if memo.author_id != user.id and not self.shares.has_access(memo_id, user.id):
            raise ForbiddenError("이 메모를 볼 수 있는 권한이 없습니다. (작성자 또는 공유받은 회원만 열람 가능)")
        return MemoDetail.model_validate(memo)

    def get_own_memo(self, user: User, memo_id: int) -> MemoDetail:
        return MemoDetail.model_validate(self._find_owned(user, memo_id))

    def create_memo(self, user: User, form: MemoForm) -> MemoRead:
        memo = self.memos.create(user.id, form.title, form.content, form.is_pinned)
        return MemoRead.model_validate(memo)

    def update_memo(self, user: User, memo_id: int, form: MemoForm) -> MemoRead:
        memo = self._find_owned(user, memo_id)
        return MemoRead.model_validate(
            self.memos.update(memo, form.title, form.content, form.is_pinned)
        )

    def delete_memo(self, user: User, memo_id: int) -> None:
        self.memos.delete(self._find_owned(user, memo_id))

    def _find(self, memo_id: int) -> Memo:
        memo = self.memos.find_by_id(memo_id)
        if memo is None:
            raise NotFoundError(f"{memo_id}번 메모를 찾을 수 없습니다.")
        return memo

    def _find_owned(self, user: User, memo_id: int) -> Memo:
        """쓰기 권한: 작성자 본인만."""
        memo = self._find(memo_id)
        if memo.author_id != user.id:
            raise ForbiddenError("작성자 본인만 수정·삭제·공유할 수 있습니다.")
        return memo
