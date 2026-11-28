"""테스트 공용: DB 초기화 + 회원/메모 생성 도우미."""

from app.database import Base, SessionLocal, engine, init_db
from app.repositories.memo_repository import MemoRepository
from app.repositories.share_repository import ShareRepository
from app.repositories.user_repository import UserRepository
from app.schemas.memo import MemoForm
from app.schemas.user import SignupForm
from app.services.auth_service import AuthService
from app.services.memo_service import MemoService
from app.services.share_service import ShareService


def reset_db() -> None:
    Base.metadata.drop_all(bind=engine)
    init_db()


def make_user(db, username: str, password: str = "password123", name: str | None = None):
    form = SignupForm(username=username, display_name=name or username.title(),
                      password=password, password_confirm=password)
    return AuthService(UserRepository(db)).register(form)


def make_memo(db, user, title: str = "메모", content: str = "내용"):
    return memo_service(db).create_memo(user, MemoForm(title=title, content=content))


def memo_service(db) -> MemoService:
    return MemoService(MemoRepository(db), ShareRepository(db))


def share_service(db) -> ShareService:
    return ShareService(ShareRepository(db), MemoRepository(db), UserRepository(db))


__all__ = ["SessionLocal", "make_memo", "make_user", "memo_service", "reset_db", "share_service"]
