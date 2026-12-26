# 01. 과제 수행 가이드

B6-2 메모 앱에서 시작해 이 결과물을 다시 만든다고 가정한 순서입니다.
단계마다 **확인**이 통과하면 다음으로 넘어갑니다.

## 0단계. 주제와 상태 정하기

| 결정 | 선택 | 이유 |
|---|---|---|
| 주제 | 메모 공유 서비스 | B6-2 메모를 그대로 살리면서 "회원끼리 연결"을 만들 수 있다 |
| 모델 | User, Memo, Share | Share가 User↔Memo N:M을 **중간 모델**로 풀어 준다 |
| 상태 | Share.status | 대기중 → 수락됨/거절됨/취소됨, 수락됨 → 해제됨 |
| 인증 | 세션 (방식 A) | SSR + 쿠키가 자연스럽고 로그아웃이 즉시 반영된다 |

상태도는 코드를 쓰기 전에 그려 둡니다.

```mermaid
stateDiagram-v2
    [*] --> PENDING: 공유 요청 (작성자)
    PENDING --> ACCEPTED: 수락 (받은 사람)
    PENDING --> REJECTED: 거절 (받은 사람)
    PENDING --> CANCELED: 요청 취소 (보낸 사람)
    ACCEPTED --> REVOKED: 공유 해제 (보낸 사람)
```

## 1단계. 환경

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn sqlalchemy jinja2 python-multipart itsdangerous bcrypt
pip freeze | grep -iE "^(fastapi|uvicorn|sqlalchemy|jinja2|python-multipart|itsdangerous|bcrypt)==" > requirements.txt
```

**확인**: `requirements.txt`에 7개 패키지. `itsdangerous`가 없으면 SessionMiddleware가 import 단계에서 실패합니다.

## 2단계. 모델 3개 + 연관관계 (`app/models/`)

1. `User`: `username`(unique), `display_name`, `password_hash`
2. `Memo`: B6-2 필드 + `author_id = ForeignKey("users.id")`
3. `Share`: `memo_id`, `sender_id`, `receiver_id`, `status`, `message`, `responded_at`
4. 관계는 **양쪽 모두** 선언하고 `back_populates`로 서로의 이름을 지정합니다.
   - `User.memos ↔ Memo.author`
   - `Memo.shares ↔ Share.memo`
   - `User.sent_shares ↔ Share.sender`, `User.received_shares ↔ Share.receiver` (FK가 2개라 `foreign_keys` 필수)
5. 삭제 정책: 부모 쪽 `relationship(..., cascade="all, delete-orphan")` + 이유를 주석으로
6. SQLite는 FK 검사가 기본으로 꺼져 있으므로 `PRAGMA foreign_keys=ON`을 켭니다 (`database.py`).

**확인**: `python -m unittest tests.test_models_and_services -v` → `test_bidirectional_relationships_are_in_sync`, cascade 테스트 통과.

## 3단계. 인증 모듈 (`app/auth/`)

| 파일 | 내용 |
|---|---|
| `security.py` | `hash_password` / `verify_password` (bcrypt) |
| `session.py` | `login_user`(세션 비우고 `user_id` 저장), `logout_user`, `safe_next_path`(오픈 리다이렉트 방지) |
| `dependencies.py` | `load_current_user`(모든 요청), `require_login`(보호 경로), `CurrentUser` 타입 |

`main.py`에서 조립합니다.

```python
app = FastAPI(dependencies=[Depends(load_current_user)])          # 모든 요청: request.state.user
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, same_site="lax")
router = APIRouter(prefix="/memos", dependencies=[Depends(require_login)])  # 보호
```

**확인**: 서버 실행 후 `./scripts/auth_check.sh` → `303 -> /login?next=/memos`, `401`, `200`.

## 4단계. 레이어 쌓기 (아래 → 위)

| 순서 | 계층 | 하는 일 | 모르는 것 |
|---|---|---|---|
| ① | `repositories/` | select, JOIN, `selectinload`, commit | 권한, 상태 규칙, HTTP |
| ② | `schemas/` | 폼 검증 DTO, 화면 출력 DTO (역참조를 넣지 않아 순환 방지) | DB |
| ③ | `services/` | 권한 검사, **상태 전이 규칙**, 도메인 예외 발생 | HTTP, SQL |
| ④ | `dependencies.py` | `get_db → Repository → Service` | — |
| ⑤ | `routers/` | Form 수신, 서비스 호출, 템플릿 렌더링 / 303 + flash | SQL, 규칙 |

상태 변경은 `ShareService.transition(user, share_id, action)` **한 곳**에서만 일어나고, 검사 순서는 다음과 같습니다.

1. 알려진 action인가 → 아니면 404
2. 공유 요청이 존재하는가 → 아니면 404
3. 이 회원이 그 action을 할 수 있는 쪽(보낸 사람/받은 사람)인가 → 아니면 403
4. 현재 상태가 `from_status`인가 → 아니면 `InvalidStateError` (라우터가 잡아 303 + 오류 flash로 안내)
5. 상태와 `responded_at`을 저장하고 `before`/`after`를 돌려줌 → 화면에 "대기중 → 수락됨" 표시

## 5단계. 화면 (`app/templates/`)

- `base.html`: `{% if current_user %}` 메뉴 + "OOO님 환영합니다" + [로그아웃], 아니면 [로그인]/[회원가입]
- `templating.py`의 `context_processors`가 `current_user`와 `flash`를 모든 템플릿에 넣어 줍니다.
- 상태 버튼은 서비스가 계산한 `available_actions`만 그립니다. 허용 규칙이 템플릿에 따로 적혀 있지 않습니다.
- 로그아웃·상태 변경·삭제는 모두 **POST 폼**으로 보냅니다. GET 요청으로는 상태가 바뀌지 않습니다.

## 6단계. 전역 예외 처리 (보너스)

| 예외 | 응답 |
|---|---|
| `LoginRequiredError` | 303 → `/login?next=...` + 안내 flash |
| `NotFoundError` / `ForbiddenError` | `error.html` 404 / 403 |
| `InvalidStateError` | 라우터가 먼저 잡아 303 → 이전 화면 + 오류 flash (`routers/shares.py`) |
| 없는 URL, 형식 오류 (`/memos/abc`) | 404 / 400 |
| 예상 못 한 예외 | 500 화면 (상세 내용은 서버 로그에만) |

## 7단계. 검증

```bash
python -m unittest discover -s tests -t . -v      # 51 tests OK
./scripts/auth_check.sh                            # 인증 흐름 (서버 실행 중)
python scripts/inspect_db.py                       # JOIN 결과 확인
```

커버리지를 확인하려면 (개발용, requirements에는 넣지 않음):

```bash
pip install coverage && coverage run --source=app -m unittest discover -s tests -t . && coverage report
# TOTAL 98%
```

## 제출 전 체크리스트

- [ ] README: 버전, 실행 방법, 테스트 계정, 공개/보호 경로 표, 기능 경로, 세션 선택 사유
- [ ] 비로그인으로 `/memos`, `/shares`, `/members`를 직접 입력하면 로그인 화면으로 이동
- [ ] 로그인 전후로 메뉴가 바뀜 ([로그인] ↔ "OOO님 환영합니다" + [로그아웃])
- [ ] 메모 상세에 작성자(N:1)와 공유 현황(1:N), 회원 상세에 주고받은 공유가 보임
- [ ] 수락하면 "대기중 → 수락됨" 문구가 뜨고 배지 색이 바뀜
- [ ] 모델 파일에 cascade를 고른 이유가 주석으로 있음
- [ ] `.gitignore`에 `.venv/`, `database.db`, `__pycache__/`
