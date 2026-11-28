"""DB 연결 설정: 엔진, 세션 팩토리, Base, 세션 의존성(get_db)."""

from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

IS_SQLITE = DATABASE_URL.startswith("sqlite")

# SQLite 는 기본적으로 "만든 스레드에서만" 연결을 쓰게 막는다.
# FastAPI 는 요청을 여러 스레드에서 처리하므로 이 검사를 끈다. (SQLite 전용 옵션)
_connect_args = {"check_same_thread": False} if IS_SQLITE else {}

engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

if IS_SQLITE:

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _record) -> None:
        # SQLite 는 기본값이 FK 검사 OFF → 켜야 ON DELETE CASCADE / FK 무결성이 동작한다.
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


class Base(DeclarativeBase):
    """모든 ORM 모델의 부모 클래스. Base.metadata 에 테이블 정보가 모인다."""


def get_db() -> Iterator[Session]:
    """요청 1건 = 세션 1개. 요청이 끝나면(예외가 나도) 반드시 닫는다."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """모델에 정의된 테이블이 없으면 생성한다 (CREATE TABLE IF NOT EXISTS)."""
    from app import models  # noqa: F401  모델을 import 해야 metadata 에 등록된다

    Base.metadata.create_all(bind=engine)
