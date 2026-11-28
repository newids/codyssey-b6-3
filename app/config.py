"""환경 설정: 비밀값과 DB 주소는 코드가 아니라 환경변수에서 읽는다."""

import logging
import os
import secrets
from pathlib import Path

logger = logging.getLogger("uvicorn.error")

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'database.db'}")


def _load_secret_key() -> str:
    """세션 쿠키 서명 키. 운영에서는 반드시 SECRET_KEY 환경변수로 지정한다.

    지정하지 않으면 실행할 때마다 임의 키를 만든다 → 서버를 재시작하면 모두 로그아웃된다(개발용).
    """
    key = os.getenv("SECRET_KEY")
    if key:
        return key
    logger.warning("SECRET_KEY 가 설정되지 않아 임시 키를 사용합니다. (재시작 시 세션 초기화)")
    return secrets.token_urlsafe(32)


SECRET_KEY = _load_secret_key()
# 세션 쿠키 유효 시간(초): 8시간
SESSION_MAX_AGE_SECONDS = 8 * 60 * 60
# HTTPS 로 배포할 때는 SESSION_HTTPS_ONLY=1 → 쿠키에 Secure 속성
SESSION_HTTPS_ONLY = os.getenv("SESSION_HTTPS_ONLY", "0") == "1"
# 서버 시작 시 테스트 계정·샘플 데이터 생성 여부 (회원이 0명일 때만 동작)
SEED_DEMO_DATA = os.getenv("SEED_DEMO_DATA", "1") == "1"
