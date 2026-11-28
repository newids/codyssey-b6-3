"""회원 목록/상세 조회 로직."""

from dataclasses import dataclass

from app.errors import NotFoundError
from app.repositories.user_repository import UserRepository
from app.schemas.user import MemberSummary, UserBrief


@dataclass(frozen=True)
class MemberProfile:
    user: UserBrief
    memo_count: int


class MemberService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def list_members(self) -> list[MemberSummary]:
        return [
            MemberSummary(user=UserBrief.model_validate(u), memo_count=c, joined_at=u.created_at)
            for u, c in self.users.find_all_with_memo_count()
        ]

    def get_member(self, member_id: int) -> MemberProfile:
        user = self.users.find_by_id(member_id)
        if user is None:
            raise NotFoundError(f"{member_id}번 회원을 찾을 수 없습니다.")
        # user.memos: 1:N 관계를 "객체 속성"으로 따라간다 (lazy load → SELECT ... WHERE author_id=?)
        return MemberProfile(UserBrief.model_validate(user), len(user.memos))
