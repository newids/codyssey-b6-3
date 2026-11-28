"""회원 저장소: users 테이블 접근만 담당."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import DuplicateError

from app.models.memo import Memo
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def find_by_username(self, username: str) -> User | None:
        return self.db.scalar(select(User).where(User.username == username))

    def find_all_with_memo_count(self) -> list[tuple[User, int]]:
        # SELECT users.*, COUNT(memos.id) FROM users LEFT JOIN memos ON ... GROUP BY users.id
        # → 회원 수만큼 COUNT 쿼리를 날리는 N+1 문제를 한 번의 쿼리로 해결
        stmt = (
            select(User, func.count(Memo.id))
            .outerjoin(Memo, Memo.author_id == User.id)
            .group_by(User.id)
            .order_by(User.id)
        )
        return [(user, count) for user, count in self.db.execute(stmt)]

    def find_others(self, user_id: int) -> list[User]:
        return list(self.db.scalars(select(User).where(User.id != user_id).order_by(User.id)))

    def create(self, username: str, display_name: str, password_hash: str) -> User:
        user = User(username=username, display_name=display_name, password_hash=password_hash)
        self.db.add(user)
        try:
            self.db.commit()
        except IntegrityError as error:  # 같은 아이디로 동시에 가입한 경우 (UNIQUE 제약)
            self.db.rollback()
            raise DuplicateError("이미 사용 중인 아이디입니다.") from error
        self.db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        # ORM delete → relationship 의 cascade 설정에 따라 메모·공유도 함께 삭제된다
        self.db.delete(user)
        self.db.commit()
