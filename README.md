# 메모 공유 서비스 — FastAPI 인증·인가 + 연관관계 + 상태 변경 (B6-3)

B6-2에서 만든 **메모 CRUD 앱**을 확장했습니다. 로그인한 회원이 메모를 쓰고, **다른 회원에게 공유를 요청**하면
상대가 **수락/거절**하고, 보낸 사람은 **취소/해제**할 수 있습니다. 공유 요청이 회원과 회원을 연결합니다.

| 항목 | 내용 |
|---|---|
| 인증 방식 | **세션 기반 (방식 A)**: `starlette.middleware.sessions.SessionMiddleware` + `Depends(require_login)` |
| 모델 (3개) | `User`(회원), `Memo`(메모), `Share`(공유 요청, 중간 모델) |
| 상태 변경 | `Share.status`: 대기중 → 수락됨 / 거절됨 / 취소됨, 수락됨 → 해제됨 |
| 저장소 | SQLite (`database.db`) + SQLAlchemy 2.x ORM |
| 화면 | Jinja2 SSR |
| 보너스 | 전역 예외 처리, 검색·상태 필터, bcrypt 비밀번호 해싱 + 회원가입 |

## 1. 버전

| 구분 | 버전 |
|---|---|
| Python | 3.13.5 (3.10 이상이면 동작) |
| fastapi | 0.165.0 |
| uvicorn | 0.54.0 |
| sqlalchemy | 2.1.9 |
| jinja2 | 3.1.6 |
| python-multipart | 0.0.34 |
| itsdangerous | 2.2.0 (세션 쿠키 서명, SessionMiddleware가 사용) |
| bcrypt | 5.0.0 (비밀번호 해싱) |

과제가 허용한 패키지만 썼습니다. (`starlette`, `pydantic`은 fastapi에 포함)

## 2. 실행 방법

```bash
# 1) 가상환경 생성 및 활성화
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# 2) 패키지 설치
pip install -r requirements.txt

# 3) 서버 실행 → http://localhost:8000
export SECRET_KEY="아무-긴-임의-문자열"   # 생략하면 임시 키 사용 (재시작 시 로그아웃됨)
uvicorn app.main:app --reload --port 8000
```

처음 실행하면 `database.db`가 생성되고 **테스트 계정과 샘플 데이터가 자동으로 들어갑니다** (회원이 0명일 때만).

```text
INFO:     Database ready: sqlite:////.../codyssey-b6-3/database.db
INFO:     Demo data seeded: accounts=['alice', 'bob']
INFO:     Uvicorn running on http://127.0.0.1:8000
```

처음 상태로 돌리려면 서버를 끄고 `rm database.db` 후 다시 실행합니다.

### 환경 변수

| 이름 | 기본값 | 설명 |
|---|---|---|
| `SECRET_KEY` | 실행마다 임의 생성 | 세션 쿠키 서명 키. **운영에서는 필수** |
| `DATABASE_URL` | `sqlite:///./database.db` | PostgreSQL로 바꿀 때 지정 |
| `SESSION_HTTPS_ONLY` | `0` | HTTPS 배포 시 `1` (쿠키 Secure) |
| `SEED_DEMO_DATA` | `1` | `0`이면 테스트 계정 자동 생성 안 함 |

### 테스트 · 확인 스크립트

```bash
python -m unittest discover -s tests -t . -v   # 테스트 51개 (임시 DB 사용, 실제 DB 영향 없음)
./scripts/auth_check.sh                         # curl 로 303/401/200 인증 흐름 확인 (서버 실행 중)
python scripts/inspect_db.py                    # 순수 SQL 로 users/memos/shares JOIN 결과 출력
```

## 3. 테스트 계정 (DB 저장 방식)

| 아이디 | 비밀번호 | 이름 | 샘플 데이터 |
|---|---|---|---|
| `alice` | `alice1234` | 앨리스 | 메모 2개, bob에게 받은 **대기중** 요청 1건 |
| `bob` | `bob12345` | 밥 | 메모 2개, alice에게 받은 **수락된** 공유 1건 |

- 계정은 서버 시작 시 `app/seed.py`가 **회원가입 서비스를 거쳐 DB에 저장**합니다. 비밀번호는 bcrypt 해시로만 저장됩니다.
- `/signup`에서 새 계정을 직접 만들 수도 있습니다.

## 4. 공개 / 보호 경로 정책

| 구분 | 경로 | 비로그인 접근 시 | 처리 위치 |
|---|---|---|---|
| 공개 | `/` | 소개 화면 + [로그인]/[회원가입] | — |
| 공개 | `/login`, `/signup` | 폼 표시 (로그인 상태면 `/memos`로 이동) | — |
| 공개 | `POST /logout` | 세션 삭제 후 `/` | — |
| 공개 | `/static/*` | CSS | — |
| **보호** | `/memos/**` | **303 → `/login?next=원래주소`** + "로그인이 필요한 페이지입니다" | `routers/memos.py` `dependencies=[Depends(require_login)]` |
| **보호** | `/shares/**` | 동일 | `routers/shares.py` |
| **보호** | `/members/**` | 동일 | `routers/members.py` |

로그인한 뒤에도 **자원별 권한**을 한 번 더 검사합니다.

| 작업 | 허용 대상 | 위반 시 |
|---|---|---|
| 메모 읽기 | 작성자, 공유를 **수락한** 회원 | 403 안내 화면 |
| 메모 수정·삭제·공유 요청 | 작성자 | 403 |
| 공유 수락·거절 | 받은 사람 | 403 |
| 공유 요청 취소·공유 해제 | 보낸 사람 | 403 |

## 5. 주요 기능 경로

| Method | URL | 기능 | 응답 |
|---|---|---|---|
| GET | `/` | 홈 (로그인 전: 소개 / 후: 대시보드) | 200 |
| GET·POST | `/login` | 로그인 폼 / 로그인 | 성공 303, 실패 **401** + 오류 문구 |
| GET·POST | `/signup` | 회원가입 폼 / 가입 + 자동 로그인 | 303, 검증 실패 422 |
| POST | `/logout` | 로그아웃 | 303 → `/` |
| GET | `/memos?q=` | 내 메모 + 공유받은 메모 (검색) | 200 |
| GET·POST | `/memos/new`, `/memos` | 메모 작성 | 303 → 상세 |
| GET | `/memos/{id}` | 메모 상세 + 공유 현황 + 공유 요청 폼 | 200 / 403 / 404 |
| GET·POST | `/memos/{id}/edit` | 메모 수정 | 303 |
| POST | `/memos/{id}/delete` | 메모 삭제 (공유 기록도 cascade 삭제) | 303 |
| POST | `/memos/{id}/shares` | **공유 요청 생성 → 대기중** | 303 |
| GET | `/shares?box=received\|sent&status=` | 받은/보낸 공유함 + 상태 필터 | 200 |
| POST | `/shares/{id}/accept` | **대기중 → 수락됨** (받은 사람) | 303 + "대기중 → 수락됨" |
| POST | `/shares/{id}/reject` | **대기중 → 거절됨** (받은 사람) | 303 |
| POST | `/shares/{id}/cancel` | **대기중 → 취소됨** (보낸 사람) | 303 |
| POST | `/shares/{id}/revoke` | **수락됨 → 해제됨** (보낸 사람) | 303 |
| GET | `/members` | 회원 목록 (회원별 메모 수) | 200 |
| GET | `/members/{id}` | 회원 상세 (그 회원과 주고받은 공유 / 내 메모) | 200 / 404 |

## 6. 인증 방식 선택 사유: 세션 기반

1. **SSR 앱에 자연스럽다**: 브라우저가 쿠키를 자동으로 보내므로 폼 POST와 링크 이동만으로 인증이 유지됩니다. JWT는 SSR에서도 결국 쿠키에 담아야 해서 얻는 이점이 적습니다.
2. **로그아웃이 확실하다**: 세션을 비우면 즉시 무효가 됩니다. JWT는 만료 전까지 유효해서 강제 로그아웃에 블랙리스트가 필요합니다.
3. **안전한 기본값**: 쿠키는 itsdangerous로 서명되어 위조할 수 없고, `HttpOnly`(JS 접근 불가)와 `SameSite=Lax`(다른 사이트의 POST에 쿠키 미전송)가 적용됩니다.
4. **매 요청 DB 확인**: 세션에는 `user_id`만 넣고 요청마다 DB에서 회원을 다시 읽으므로, 삭제된 회원의 세션은 바로 무효가 됩니다.

## 7. 프로젝트 구조

```text
app/
├── main.py                 # 앱 조립: SessionMiddleware, 전역 의존성(load_current_user), 라우터, 예외 핸들러
├── config.py               # 환경 변수 (SECRET_KEY, DATABASE_URL ...)
├── database.py             # engine, SessionLocal, Base, get_db, SQLite FK ON
├── errors.py               # 도메인 예외 (NotFound/Forbidden/InvalidState/Duplicate/LoginRequired)
├── exception_handlers.py   # 전역 예외 처리 → 일관된 안내 화면 / 로그인 리다이렉트
├── flash.py                # 세션 기반 1회성 안내 메시지
├── templating.py           # Jinja2 + current_user·flash 자동 주입
├── dependencies.py         # Session → Repository → Service 조립
├── seed.py                 # 테스트 계정·샘플 데이터
├── auth/                   # ── 인증·인가 ──
│   ├── security.py         #   bcrypt 해싱/검증
│   ├── session.py          #   login_user / logout_user / safe_next_path
│   └── dependencies.py     #   load_current_user, require_login, CurrentUser
├── routers/                # ── 요청/응답 ── home, auth, memos, shares, members
├── services/               # ── 비즈니스 로직 ── auth, memo(권한), share(상태 전이), member
├── repositories/           # ── 데이터 접근 ── user, memo, share (select/JOIN/eager loading)
├── models/                 # ── ORM ── user, memo, share (relationship + back_populates + cascade)
├── schemas/                # Pydantic DTO (폼 검증 / 화면 출력)
├── templates/              # base, home, error, auth/, memos/, shares/, members/, _macros
└── static/style.css
scripts/   # inspect_db.py, auth_check.sh
demo/player/  # 시연 재생기 (index.html, 생성기, 시나리오, 화면 템플릿)
demo/video/  # 가이드 모션 그래픽 (index.html, 장면, 렌더러)
demo/evaluation/  # 평가 답변 영상 (index.html, 대본, 장면, 렌더러)
tests/     # 서비스 단위 + 연관관계/cascade + HTTP 통합 + 재생기 (51개)
docs/      # 가이드 · 학습 노트 · 시연 대본 · 평가 답변 · 스크린샷 · 시연 영상
```

## 8. 모델 관계

```mermaid
erDiagram
    USER ||--o{ MEMO : "작성 (memos ↔ author)"
    USER ||--o{ SHARE : "보냄 (sent_shares ↔ sender)"
    USER ||--o{ SHARE : "받음 (received_shares ↔ receiver)"
    MEMO ||--o{ SHARE : "공유됨 (shares ↔ memo)"
    USER {
        int id PK
        string username UK
        string display_name
        string password_hash
    }
    MEMO {
        int id PK
        int author_id FK
        string title
        text content
        bool is_pinned
    }
    SHARE {
        int id PK
        int memo_id FK
        int sender_id FK
        int receiver_id FK
        string status
        datetime responded_at
    }
```

- 1:N 관계 4개, **모두 양방향**(`back_populates`)
- 삭제 정책: User 삭제 → Memo·Share 삭제, Memo 삭제 → Share 삭제 (`cascade="all, delete-orphan"` + DB `ON DELETE CASCADE`). 이유는 모델 파일 주석에 적었습니다.

## 9. 스크린샷 · 시연 영상

| 로그인 전 홈 | 보호 URL 직접 접근 → 로그인 | 로그인 실패 |
|---|---|---|
| ![](docs/screenshots/01-home-anonymous.png) | ![](docs/screenshots/02-login-required.png) | ![](docs/screenshots/03-login-failed.png) |

| 로그인 후 홈 | 메모 상세 + 공유 현황 | 받은 요청 (대기중) |
|---|---|---|
| ![](docs/screenshots/05-home-logged-in.png) | ![](docs/screenshots/06-memo-detail-shares.png) | ![](docs/screenshots/07-shares-pending.png) |

| 수락 후 (대기중 → 수락됨) | 공유받은 메모 열람 | 권한 없음 (403) |
|---|---|---|
| ![](docs/screenshots/08-shares-accepted.png) | ![](docs/screenshots/09-shared-memo-readonly.png) | ![](docs/screenshots/10-forbidden.png) |

시연 영상(27초): [docs/demo.mp4](docs/demo.mp4)

가이드 모션 그래픽(90초, 한국어 나레이션·배경 음악·효과음): [웹에서 바로 보기](https://newids.github.io/codyssey-b6-3/video/) · [mp4](https://newids.github.io/codyssey-b6-3/video/walkthrough.mp4)
[수행 가이드](docs/01-guide.md) 0~7단계의 과정과 결과를 순서대로 보여 줍니다. 화면, 응답 코드, 테스트 수는 실제로 실행해 얻은 값입니다.
[demo/video/index.html](demo/video/index.html)을 브라우저로 열어도 재생되고, 고친 뒤에는 `node demo/video/render.mjs`로 다시 렌더링합니다. 처음 한 번은 `npm ci --prefix demo/video`와 `npx --prefix demo/video playwright-core install chromium`으로 준비하고, ffmpeg도 설치해 둡니다. 결과물 `docs/walkthrough.mp4`는 저장소에 두지 않고, `main`에 푸시할 때 GitHub Actions가 녹화해 배포합니다.
나레이션은 AI 음성([Supertonic 3](https://huggingface.co/Supertone/supertonic-3))이고, 음악과 효과음은 코드로 합성했습니다. 대본([script.py](demo/video/audio/script.py))이나 장면 시각을 바꾸면 `uv run demo/video/audio/build_audio.py`로 소리를 다시 만듭니다.
장면 전환과 움직임은 [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft)(Apache-2.0)의 샷 설명을 참고해 새로 구현했습니다.

평가 답변 영상(7분 49초, 한국어 나레이션·배경 음악·효과음): [웹에서 바로 보기](https://newids.github.io/codyssey-b6-3/evaluation/) · [mp4](https://newids.github.io/codyssey-b6-3/evaluation/evaluation.mp4)
[평가항목](<B6-3 평가항목.md>)의 질문 20개를 하나씩 보여 주고 답을 설명합니다. 질문 번호를 누르면 그 질문부터 재생하고, `https://newids.github.io/codyssey-b6-3/evaluation/#3-2`처럼 주소로 열 수도 있습니다.
화면과 응답 코드는 실제로 실행해 얻은 값이고, 아직 구현하지 않은 설계안(4-3, 4-4)은 화면에 표시했습니다.
[demo/evaluation/index.html](demo/evaluation/index.html)을 브라우저로 열어도 재생됩니다. 준비와 배포 방법은 가이드 모션 그래픽과 같고, 고친 뒤에는 아래 순서로 다시 만듭니다.

```bash
uv run demo/evaluation/build_audio.py              # 대본(content.py)을 바꿨을 때: 소리와 시간표
node demo/evaluation/render.mjs                    # demo/evaluation/evaluation.mp4 (저장소에는 두지 않음)
python -m unittest discover -s demo/evaluation     # 질문이 원문과 같은지, 대본과 소리가 맞는지 확인
```

### 시연 재생기

[웹에서 바로 보기](https://newids.github.io/codyssey-b6-3/) (`main`에 푸시하면 테스트를 거쳐 GitHub Pages에 자동으로 배포됩니다)

[demo/player/index.html](demo/player/index.html)을 브라우저로 열면 서버나 인터넷 없이 시연 과정을 한 단계씩 재생할 수 있습니다.
왼쪽에는 브라우저 화면, 오른쪽에는 요청이 지나간 서버 처리 6단계(세션 → 회원 조회 → 로그인 관문 → 라우터 → 서비스 → DB)와 테이블 상태가 나옵니다.

| 탭 | 내용 | 1배속 |
|---|---|---|
| 평가 시연 | [시연 대본](docs/03-demo-script.md)의 14단계 흐름 (평가 항목 1) | 약 6분 |
| 구조와 코드 | 실제 소스와 직접 요청(curl)으로 차단·상태 규칙·연관관계·삭제 정책 확인 (항목 2·3) | 약 5분 |
| 보너스 | 회원가입·bcrypt, 검색·필터, 전역 예외 처리 | 약 2분 30초 |

| 조작 | 동작 |
|---|---|
| Space | 재생 / 일시 정지 |
| ← / → | 이전 / 다음 단계 |
| Enter | 다음 동작 |
| [동작마다 멈춤] | 동작이 끝날 때마다 멈춤 (설명하면서 시연할 때) |
| 아래쪽 장 이름 | 해당 장으로 이동 (`index.html#a3`처럼 주소로도 가능) |

화면, 호출된 함수, SQL, 테이블 상태는 실제 앱을 임시 DB에서 실행해 기록한 값입니다. 시각만 가짜 시계(요청마다 1분)를 씁니다.
앱 코드, 템플릿, CSS를 고쳤다면 다시 만듭니다.

```bash
python demo/player/build_motion.py
```

## 10. 문서

- [과제 원문](B6-3.md) · [평가 항목](B6-3%20평가항목.md)
- [01 과제 수행 가이드](docs/01-guide.md)
- [02 학습 노트](docs/02-study-notes.md)
- [03 시연 대본](docs/03-demo-script.md)
- [04 평가 항목 답변](docs/04-evaluation-answers.md)
