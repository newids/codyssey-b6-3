"""의존성 조립: Session → Repository → Service.

라우터는 Depends(get_xxx_service) 한 줄로 완성된 서비스를 받는다.
요청 1건 안에서 get_db 는 한 번만 실행되어(의존성 캐시) 모든 저장소가 같은 세션을 공유한다.
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.memo_repository import MemoRepository
from app.repositories.share_repository import ShareRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.member_service import MemberService
from app.services.memo_service import MemoService
from app.services.share_service import ShareService


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db))


def get_memo_service(db: Session = Depends(get_db)) -> MemoService:
    return MemoService(MemoRepository(db), ShareRepository(db))


def get_share_service(db: Session = Depends(get_db)) -> ShareService:
    return ShareService(ShareRepository(db), MemoRepository(db), UserRepository(db))


def get_member_service(db: Session = Depends(get_db)) -> MemberService:
    return MemberService(UserRepository(db))
