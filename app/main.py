"""애플리케이션 진입점: 미들웨어·전역 의존성·라우터·예외 핸들러를 조립한다.

경로 정책
- 공개: /, /login, /signup, /logout, /static/*
- 보호: /memos/**, /shares/**, /members/**  (각 라우터에 Depends(require_login))
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.auth.dependencies import load_current_user
from app.config import (
    DATABASE_URL,
    SECRET_KEY,
    SEED_DEMO_DATA,
    SESSION_HTTPS_ONLY,
    SESSION_MAX_AGE_SECONDS,
)
from app.database import SessionLocal, init_db
from app.exception_handlers import register_exception_handlers
from app.routers import auth, home, members, memos, shares
from app.seed import seed_demo_data

logger = logging.getLogger("uvicorn.error")
STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    init_db()
    logger.info("Database ready: %s", DATABASE_URL)
    if SEED_DEMO_DATA:
        with SessionLocal() as db:
            seed_demo_data(db)
    yield


# dependencies=[...] : 모든 경로에서 "현재 로그인 회원"을 읽어 request.state.user 에 둔다 (UI 분기용)
app = FastAPI(title="메모 공유 서비스", lifespan=lifespan, dependencies=[Depends(load_current_user)])

# 세션 미들웨어: request.session 을 서명된 쿠키(session)로 저장한다.
# httponly(기본값) → JS 로 쿠키를 읽을 수 없음, same_site="lax" → 다른 사이트에서 보낸 POST 에 쿠키 미전송
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    max_age=SESSION_MAX_AGE_SECONDS,
    same_site="lax",
    https_only=SESSION_HTTPS_ONLY,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
for module in (home, auth, memos, shares, members):
    app.include_router(module.router)
register_exception_handlers(app)
