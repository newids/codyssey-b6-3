# 04. 평가 항목 답변

각 항목은 **한 줄 답 → 근거(코드 위치·테스트)** 순서로 적었습니다.

---

## 항목 1. 기능 확인

| 질문 | 답 | 근거 |
|---|---|---|
| 로그인/로그아웃, 성공·실패가 명확한가? | 성공하면 "로그인되었습니다. OOO님 환영합니다!"(초록), 실패하면 401과 함께 "아이디 또는 비밀번호가 올바르지 않습니다."(빨강, 아이디 유지). 로그아웃하면 "로그아웃되었습니다." | `app/routers/auth.py`, 스크린샷 03·04, `test_login_failure_is_clearly_shown`, `test_login_success_changes_ui_and_logout_restores_it` |
| 비로그인으로 보호 자원에 접근하면? | 303으로 `/login?next=원래주소`에 보내고 "로그인이 필요한 페이지입니다."를 안내합니다. | `app/exception_handlers.py:47`, 스크린샷 02 |
| 보호 URL을 **직접 입력**해도 막히는가? | 막힙니다. 메뉴를 숨기는 게 아니라 **서버의 라우터 의존성**이 검사하므로 주소창 입력이나 curl도 똑같이 차단됩니다. GET 7개와 POST 5개 경로를 모두 테스트했습니다. | `app/routers/memos.py:22`, `test_protected_urls_redirect_anonymous_user_to_login`, `scripts/auth_check.sh` |
| 로그인 상태에 따라 화면이 다른가? | 로그인 전: [회원가입] [로그인]만 보이고 핵심 메뉴는 숨김. 로그인 후: [내 메모] [공유함] [회원] + "OOO님 환영합니다" + [로그아웃]. 홈도 소개 화면 ↔ 대시보드로 바뀝니다. | `app/templates/base.html:13`, 스크린샷 01·05 |
| 모델 3개 이상, 관계 데이터가 화면에 보이는가? | `User`, `Memo`, `Share`. 메모 상세에 작성자(N:1)와 공유 현황(1:N), 회원 목록에 회원별 메모 수, 회원 상세에 주고받은 공유, 메모 목록에 공유받은 메모의 작성자가 나옵니다. | 스크린샷 06·11, `test_members_pages_show_relationship_data` |
| 상태 변경 기능과 결과 확인? | 공유 요청 상태: 대기중 → 수락됨 / 거절됨 / 취소됨, 수락됨 → 해제됨. 변경하면 **"대기중 → 수락됨"** 문구, 배지 색, 처리 시각이 바뀌고 버튼이 사라집니다. 수락하면 실제로 메모 열람 권한이 생깁니다. | 스크린샷 07→08, `test_full_flow_login_create_share_accept_and_view` |
| README대로 실행되는가? | `venv → pip install -r requirements.txt → uvicorn app.main:app`. 첫 실행 때 테스트 계정 `alice/alice1234`, `bob/bob12345`가 자동 생성됩니다. 공개/보호 경로 표는 README 4절에 있습니다. | `README.md` 2~4절 |

---

## 항목 2. 구조 설계

### Q. 역할 분리와 분리 기준은?

기준은 **"각 계층이 무엇을 모르는가"**입니다.

| 계층 | 책임 | 모르는 것 |
|---|---|---|
| `auth/` | 세션 ↔ 회원, 비밀번호 해시, 로그인 관문 | 메모·공유 규칙 |
| `routers/` | Form 수신, 서비스 호출, 템플릿/303/flash | SQL, 비즈니스 규칙 |
| `services/` | 권한 검사, 상태 전이, 도메인 예외 | HTTP(Request/Response), SQL |
| `repositories/` | select / JOIN / eager loading / commit | 권한, 상태 규칙 |
| `models/` | 테이블·관계·삭제 정책 선언 | 사용 방식 |
| `templates/` | 출력만 | 규칙 (버튼 목록도 서비스가 계산해서 넘김) |

그래서 서비스는 HTTP 없이 단위 테스트할 수 있고(`tests/test_share_service.py`), 저장소만 바꾸면 PostgreSQL로 옮길 수 있습니다.

### Q. 연관관계를 왜 이렇게 설계했고, `back_populates`는 어디에?

- **User 1:N Memo**: 메모마다 작성자는 한 명이므로 FK `memos.author_id`를 N 쪽에 둡니다.
- **Memo 1:N Share**, **User 1:N Share ×2 (보낸/받은)**: "회원 ↔ 메모 열람"은 원래 N:M이지만, 관계 자체에 **상태·메시지·처리 시각**이 있으므로 중간 모델 `Share`로 풀었습니다.
- `back_populates`는 4쌍 **모두** 양방향입니다.
  - `User.memos ↔ Memo.author` (`app/models/user.py:43`, `app/models/memo.py:41`)
  - `Memo.shares ↔ Share.memo` (`memo.py:45`, `share.py:81`)
  - `User.sent_shares ↔ Share.sender`, `User.received_shares ↔ Share.receiver`: users를 FK 2개로 참조하므로 `foreign_keys`로 어느 FK를 쓰는지 지정했습니다.
- 양쪽에서 탐색해야 하기 때문입니다. `memo.author`(상세의 작성자), `user.memos`(회원 메모 수), `memo.shares`(공유 현황), `user.received_shares`(받은 요청).
- 테스트: `test_bidirectional_relationships_are_in_sync`. 한쪽에 설정하면 반대쪽 컬렉션에 자동으로 들어갑니다.

### Q. 상태 변경 로직은 어디에, 왜?

`app/services/share_service.py`의 `TRANSITIONS`(45행) 표와 `ShareService.transition()`(113행)에 있습니다.

- **서비스에 둔 이유**
  1. 규칙은 HTTP와 무관합니다. 화면, API, 배치 어디서 호출해도 같은 규칙이 적용되어야 합니다.
  2. 라우터에 두면 경로마다 중복되고, 템플릿에 두면 서버 검증이 빠집니다.
  3. 저장소에 두면 "DB 접근"과 "업무 규칙"이 섞입니다.
- 검사 순서는 알려진 action → 존재 → **행위자(보낸/받은 사람)** → **현재 상태** → 저장(+`responded_at`)입니다.
- 같은 표로 `available_actions()`가 화면 버튼을 만들기 때문에, 화면과 서버 규칙이 어긋날 수 없습니다.
- 동시 요청(더블클릭, 수락과 취소를 동시에 누름)에도 규칙이 지켜지도록 DB에서 한 번 더 막습니다.
  - 상태 변경은 `UPDATE ... WHERE id=? AND status=<이전 상태>` 조건부로 실행하고, 바뀐 행이 없으면 서비스가 `InvalidStateError`를 던집니다 (`repositories/share_repository.py`, `share_service.py`). 라우터는 이를 잡아 303으로 돌려보내고 오류 문구를 보여 줍니다 (`routers/shares.py`).
  - 진행 중인 중복 공유는 부분 유니크 인덱스 `(memo_id, receiver_id) WHERE status IN ('PENDING','ACCEPTED')`로 막습니다 (`models/share.py`).

### Q. 부모 삭제 시 자식 처리 정책은?

| 부모 → 자식 | 정책 | 이유 (모델 주석) |
|---|---|---|
| User → Memo | `cascade="all, delete-orphan"` | 메모는 작성자의 개인 기록입니다. `author_id NOT NULL`이라 작성자 없는 메모를 허용하지 않습니다. (`user.py:40`) |
| User → Share (보낸/받은) | `cascade="all, delete-orphan"` | 상대가 사라진 요청은 수락도 거절도 할 수 없는 죽은 상태가 됩니다. (`user.py:48`) |
| Memo → Share | `cascade="all, delete-orphan"` | 공유는 "이 메모를 볼 권한"입니다. 메모가 없으면 의미가 없고, 수동 삭제는 빠뜨리기 쉽습니다. (`memo.py:42`) |

- ORM을 거치지 않는 삭제에도 대비해 FK에 `ondelete="CASCADE"`를 걸고, SQLite `PRAGMA foreign_keys=ON`을 켰습니다.
- 테스트: `test_deleting_memo_cascades_to_shares`, `test_deleting_user_cascades_to_memos_and_shares`, `test_edit_delete_and_cascade`(삭제 후 bob의 공유함이 비는 것을 확인)
- 다른 선택지: 감사 기록을 남겨야 한다면 Share를 지우지 않고 `memo_id SET NULL` + "삭제된 메모" 상태로 둘 수도 있습니다.

---

## 항목 3. 핵심 개념

### Q. Depends로 인증/인가가 처리되는 흐름은?

```text
요청
 └ SessionMiddleware         : 쿠키 서명 검증 → request.session
 └ load_current_user (앱 전역): session["user_id"] → DB 조회 → request.state.user   (auth/dependencies.py:35)
 └ require_login (라우터 단위): user 없음 → LoginRequiredError                       (auth/dependencies.py:42)
     └ 전역 핸들러: 303 /login?next=... + 안내 flash                                (exception_handlers.py:47)
 └ 라우터 함수(current_user: CurrentUser) → 서비스가 자원 권한 검사 → 403/성공 (상태 규칙 위반은 303 + 오류 flash)
```

- **인증**은 `require_login`(로그인 여부), **인가**는 서비스(`_find_owned`, `transition`의 행위자 검사)가 맡습니다.
- 의존성이 예외를 던지면 라우터 함수 본문은 실행되지 않습니다.

### Q. 비로그인 요청은 왜, 어디서 차단되나?

- **어디서**: `/memos`, `/shares`, `/members` 라우터 선언의 `dependencies=[Depends(require_login)]`(`routers/memos.py:22`, `shares.py:16`, `members.py:13`) → `auth/dependencies.py:49`에서 `raise`
- **왜**: 세션 쿠키가 없거나, 서명이 틀렸거나(위조), 세션의 회원이 DB에 없으면 `request.state.user`가 None이기 때문입니다.
- 라우터 **전체**에 걸어 두었기 때문에 새 경로를 추가하면서 인증을 깜빡해도 보호됩니다.

### Q. SQLAlchemy 연관관계를 객체 관점에서 설명하면?

- DB에서는 `memos.author_id`라는 **숫자 컬럼**일 뿐이지만, 객체에서는 `memo.author`가 **User 객체**이고 `user.memos`가 **Memo 리스트**입니다.
- 코드에서는 JOIN이나 ID를 다루지 않고 `Share(memo=memo, sender=alice, receiver=bob)`처럼 객체를 연결합니다. FK 값은 flush할 때 SQLAlchemy가 채웁니다.
- 이렇게 매핑한 이유: 도메인 문장("앨리스가 밥에게 이 메모를 공유했다")이 코드에 그대로 드러나고, 양방향 탐색이 필요한 화면(메모 → 공유 현황, 회원 → 받은 요청)을 쿼리 없이 표현할 수 있습니다.
- 대신 로딩 시점을 관리해야 합니다. 저장소에서 `selectinload`로 미리 읽어 N+1과 세션 종료 후 접근 오류를 막았습니다.

### Q. 상태 변경 로직이 왜 중요한가?

- CRUD의 UPDATE는 "아무 값으로나" 바꿀 수 있습니다. 실제 서비스에는 **허용된 이동, 할 수 있는 사람, 결과로 생기는 권한**이 있습니다.
  - 거절된 요청을 수락할 수 없고, 보낸 사람은 수락할 수 없으며, 수락해야 열람 권한이 생깁니다.
- 이 규칙이 한 곳에 없으면 버튼만 숨기고 서버는 열려 있는 구멍이 생깁니다. 이 앱은 POST를 직접 보내도 권한이 없으면 403으로, 이미 처리된 요청이면 상태를 바꾸지 않고 303 + 오류 문구로 막습니다(`test_only_the_right_party_can_act`, `test_finished_request_cannot_change_again`).
- 상태 이력(`responded_at`)과 변경 전후 문구는 사용자가 결과를 확인하는 근거가 됩니다.

---

## 항목 4. 확장·심화

### Q. 전체 구조를 사용자 관점 / 개발자 관점에서 설명하면?

**사용자 관점**

1. 홈에서 [로그인]
2. 내 메모 작성
3. 메모 상세에서 회원을 골라 공유 요청 (대기중)
4. 상대는 공유함에서 수락 또는 거절
5. 수락하면 상대의 "공유받은 메모"에 나타나고, 거절·취소·해제하면 열람할 수 없음
6. 로그아웃

**개발자 관점**

```text
Browser ─쿠키→ SessionMiddleware → load_current_user ─→ Router(require_login)
        → Service(권한·상태 규칙) → Repository(SQL) → SQLite
        ← DTO ← Service ← Router → Jinja2(current_user, flash) → HTML
예외: Service 가 NotFound/Forbidden/InvalidState → 전역 핸들러 → error.html / 303+flash
```

### Q. 양방향 연관관계에서 주의할 점은?

1. **순환 참조 / 직렬화**: `memo.author.memos[0].author...`가 끝나지 않습니다. JSON으로 바꾸면 무한 재귀가 됩니다.
   → 출력 DTO는 한 방향만 담습니다. `MemoDetail.shares: list[ShareInMemo]`에는 `memo`가 없고 `UserBrief`에는 `memos`가 없습니다(`app/schemas/memo.py`).
2. **lazy loading과 세션 수명**: 세션이 닫힌 뒤 관계에 접근하면 `DetachedInstanceError`가 납니다. 반대로 반복문 안에서 접근하면 N+1 쿼리가 됩니다. → 저장소에서 `selectinload`
3. **back_populates 이름 불일치**: 오타가 있으면 매퍼 초기화 때 오류가 나고, 한쪽만 선언하면 동기화되지 않습니다.
4. **cascade 전파**: `delete-orphan`은 컬렉션에서 빼기만 해도 DELETE가 실행됩니다. 의도와 맞는지 확인해야 합니다.
5. **FK 여러 개**: 같은 테이블을 두 번 참조하면 `foreign_keys`를 지정하지 않을 때 `AmbiguousForeignKeysError`가 납니다.

### Q. 관리자 역할을 추가하려면?

| 수정 위치 | 내용 |
|---|---|
| `models/user.py` | `role` 컬럼 (`"user"` / `"admin"`, Enum) |
| `auth/dependencies.py` | `require_role("admin")` 의존성 팩토리 → 아니면 `ForbiddenError` |
| `routers/admin.py` (신규) | `APIRouter(prefix="/admin", dependencies=[Depends(require_role("admin"))])` |
| `services/` | 권한 검사에 "admin이면 통과" 규칙 추가 (`_find_owned`, `transition`) |
| `templates/base.html` | `{% if current_user.role == 'admin' %}` 관리자 메뉴 |
| `seed.py`, README 경로 표 | 관리자 테스트 계정, `/admin/**` 보호 정책 |

인증 관문(`require_login`)은 그대로 두고 **인가 의존성 한 겹을 추가**하는 구조입니다.
역할이 늘어나면 역할→권한 표(RBAC)로 바꿉니다.

### Q. REST API + 프론트엔드 분리로 바꾸면 인증은?

- **도메인 출처가 같을 때(같은 사이트)**: 세션 쿠키를 그대로 쓸 수 있습니다. 대신 `fetch(..., {credentials: "include"})`, CORS `allow_credentials`, **CSRF 토큰**(또는 커스텀 헤더 검사)이 필요합니다.
- **출처가 다르거나 모바일 앱일 때**: JWT. `POST /api/token`(`OAuth2PasswordRequestForm`) → access token(짧게) + refresh token → `Authorization: Bearer` → `OAuth2PasswordBearer` 의존성이 토큰을 검증해 `current_user`를 반환합니다.
- 바뀌는 부분:
  - `require_login`이 303 리다이렉트 대신 **401 JSON**(`WWW-Authenticate: Bearer`)을 반환
  - 화면 분기(`current_user`)는 프론트엔드가 `/api/me` 응답으로 처리
  - flash 대신 응답 본문의 상태값
- 바뀌지 않는 부분: **서비스·저장소·모델**. 상태 전이와 권한 규칙은 그대로 재사용됩니다. 계층을 나눈 효과가 여기서 드러납니다.

### Q. 사용자가 크게 늘면 세션 방식의 확장성은?

현재 구현은 **서명 쿠키 세션**이라 서버에 세션 저장소가 없습니다.

| | 장점 | 단점 / 대응 |
|---|---|---|
| 서버 확장 | 상태가 쿠키에 있어 서버를 여러 대로 늘려도 `SECRET_KEY`만 같으면 됨 (sticky session 불필요) | 키를 교체하면 전원이 로그아웃됨 → 키 롤링 |
| DB 부하 | — | 요청마다 `users` PK 조회 1번 → 캐시(Redis)나 세션에 최소 정보 저장 |
| 강제 로그아웃 | 내 브라우저의 로그아웃은 즉시 반영 | 서명 쿠키는 서버가 개별 무효화할 수 없음(탈취된 쿠키는 만료까지 유효, 단 회원 삭제 시 즉시 무효) → 서버 세션 저장소(Redis) + 세션 ID 방식 |
| 쿠키 크기 | `user_id`만 넣어 작음 | 데이터를 많이 넣으면 매 요청 전송량 증가 (4KB 한계) |

- **JWT와 비교**: JWT도 무상태라 확장성은 비슷하고 DB 조회 없이 검증할 수 있습니다. 하지만 **만료 전 무효화가 어렵고**(블랙리스트 필요) 토큰 저장 위치(XSS·CSRF) 문제가 있습니다.
- 대규모 SSR이라면 **Redis 서버 세션**(즉시 무효화, 동시 접속 제어)을, API·다중 클라이언트라면 **짧은 access JWT + refresh 토큰 회전**을 선택하겠습니다.
