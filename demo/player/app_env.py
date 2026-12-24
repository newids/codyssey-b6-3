"""재생기 기록용 실행 환경: 임시 DB와 가짜 시계로 실제 앱(app.main)을 준비한다.

app 패키지는 import 시점에 환경 변수를 읽으므로, 반드시 이 모듈을 먼저 import 해야 한다.
프로젝트의 database.db 는 읽지도 쓰지도 않는다.
"""

import atexit
import logging
import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tests.asgi_client import Client  # noqa: E402,F401  (tests 가 정한 환경 변수는 바로 아래에서 덮어쓴다)

_WORK_DIR = tempfile.mkdtemp(prefix="b6_3_motion_")
atexit.register(shutil.rmtree, _WORK_DIR, ignore_errors=True)
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_WORK_DIR) / 'motion.db'}"
os.environ["SECRET_KEY"] = "motion-demo-key"
os.environ["SEED_DEMO_DATA"] = "0"
logging.getLogger("uvicorn.error").setLevel(logging.CRITICAL)

from sqlalchemy import event  # noqa: E402

from app.config import SECRET_KEY  # noqa: E402,F401
from app.database import Base, SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402,F401
from app.models import Memo, Share, User  # noqa: E402
from app.seed import seed_demo_data  # noqa: E402
from app.services.share_service import ShareService  # noqa: E402

START = datetime(2026, 3, 2, 10, 0)


class Clock:
    """요청마다 1분씩 가는 시계. 다시 만들어도 화면의 시각이 똑같다."""

    def __init__(self) -> None:
        self.current = START

    def now(self) -> datetime:
        return self.current

    def tick(self) -> None:
        self.current += timedelta(minutes=1)

    def reset(self) -> None:
        self.current = START


clock = Clock()
# 서비스가 이미 받고 있는 clock 인자의 기본값만 가짜 시계로 바꾼다 (업무 규칙은 그대로)
ShareService.__init__.__defaults__ = (clock.now,)


@event.listens_for(User, "before_insert")
@event.listens_for(Memo, "before_insert")
@event.listens_for(Share, "before_insert")
def _stamp_created(_mapper, _connection, target) -> None:
    target.created_at = clock.now()
    if isinstance(target, Memo):
        target.updated_at = clock.now()


def reset_database() -> None:
    """프로그램(탭)마다 README 의 샘플 데이터로 다시 시작한다."""
    clock.reset()
    Base.metadata.drop_all(bind=engine)
    init_db()
    with SessionLocal() as db:
        seed_demo_data(db)
