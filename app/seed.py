"""시연용 데이터: 테스트 계정 2개 + 메모 + 공유 요청(대기중/수락됨).

서버 시작 시 회원이 0명이면 자동으로 넣는다 (SEED_DEMO_DATA=0 으로 끌 수 있음).
서비스 계층을 그대로 사용하므로 실제 화면에서 만든 데이터와 똑같은 규칙을 거친다.
"""

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.memo_repository import MemoRepository
from app.repositories.share_repository import ShareRepository
from app.repositories.user_repository import UserRepository
from app.schemas.memo import MemoForm
from app.schemas.share import ShareRequestForm
from app.schemas.user import SignupForm
from app.services.auth_service import AuthService
from app.services.memo_service import MemoService
from app.services.share_service import ShareService

logger = logging.getLogger("uvicorn.error")

# README 에 명시한 테스트 계정 (DB 저장 방식, 비밀번호는 bcrypt 해시로 저장됨)
DEMO_ACCOUNTS = (
    ("alice", "앨리스", "alice1234"),
    ("bob", "밥", "bob12345"),
)


def seed_demo_data(db: Session) -> bool:
    if db.scalar(select(func.count(User.id))):
        return False
    auth = AuthService(UserRepository(db))
    alice, bob = (
        auth.register(SignupForm(username=u, display_name=n, password=p, password_confirm=p))
        for u, n, p in DEMO_ACCOUNTS
    )
    memos = MemoService(MemoRepository(db), ShareRepository(db))
    shares = ShareService(ShareRepository(db), MemoRepository(db), UserRepository(db))

    study = memos.create_memo(alice, MemoForm(
        title="FastAPI 인증 정리",
        content="Depends(require_login) → 비로그인이면 /login 으로 303\n세션 쿠키는 서명되어 위조 불가",
        is_pinned=True,
    ))
    memos.create_memo(alice, MemoForm(title="장보기 목록", content="우유, 계란, 사과"))
    trip = memos.create_memo(bob, MemoForm(title="제주 여행 계획", content="1일차: 성산일출봉\n2일차: 우도"))
    memos.create_memo(bob, MemoForm(title="읽을 책", content="클린 아키텍처"))

    # alice → bob : 수락까지 완료된 공유
    accepted = shares.request_share(alice, study.id, ShareRequestForm(
        receiver_username="bob", message="스터디 자료 공유해요"))
    shares.transition(bob, accepted.id, "accept")
    # bob → alice : 대기중 (시연 때 alice 로 로그인해서 수락/거절)
    shares.request_share(bob, trip.id, ShareRequestForm(
        receiver_username="alice", message="여행 계획 같이 봐줘!"))
    logger.info("Demo data seeded: accounts=%s", [u for u, _, _ in DEMO_ACCOUNTS])
    return True
