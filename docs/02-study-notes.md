# 02. 학습 노트

## 1. 인증(Authentication)과 인가(Authorization)

| | 인증 | 인가 |
|---|---|---|
| 질문 | 너는 누구냐? | 너는 이걸 해도 되냐? |
| 실패 응답 | 401 / 로그인 화면으로 | 403 접근 거부 |
| 이 프로젝트 | `require_login` (세션 → User) | `MemoService._find_owned`, `ShareService.transition` |

로그인을 구현했는데도 남의 데이터가 열리는 문제는 대개 **인증만 하고 인가를 빠뜨린 경우**입니다.
그래서 이 앱은 "로그인 여부(라우터)"와 "이 자원을 다룰 권한(서비스)"을 두 단계로 나눠 검사합니다.

## 2. FastAPI `Depends`

- 함수 파라미터에 `Depends(fn)`을 쓰면 FastAPI가 요청마다 `fn`을 먼저 실행하고, 그 결과를 넣어 줍니다.
- `fn`이 예외를 던지면 **라우터 함수는 아예 실행되지 않습니다.** 인증 관문으로 쓸 수 있는 이유가 이것입니다.
- 의존성은 다른 의존성을 가질 수 있습니다 (`require_login → get_db`). 한 요청 안에서는 결과가 캐시되므로 `get_db`는 한 번만 실행되고 세션이 공유됩니다.
- 거는 위치는 세 군데입니다.

| 위치 | 코드 | 이 앱에서 |
|---|---|---|
| 앱 전체 | `FastAPI(dependencies=[...])` | `load_current_user`: 모든 화면이 로그인 여부를 앎 |
| 라우터 전체 | `APIRouter(dependencies=[...])` | `require_login`: `/memos/**`, `/shares/**`, `/members/**` |
| 함수 하나 | `current_user: CurrentUser` | 로그인 회원 객체를 받아서 씀 |

라우터 단위로 걸어 두면 새 경로를 추가하면서 인증을 깜빡해도 자동으로 보호됩니다.

## 3. 세션 기반 인증의 동작

```text
POST /login (아이디/비번)
  → AuthService.authenticate: bcrypt.checkpw
  → request.session["user_id"] = 1
  → SessionMiddleware 가 응답에 Set-Cookie: session=<base64 데이터>.<서명>; HttpOnly; SameSite=Lax
다음 요청
  → 브라우저가 Cookie: session=... 를 자동 전송
  → SessionMiddleware 가 서명 검증 후 request.session 복원 (변조 시 빈 세션)
  → load_current_user: user_id 로 DB 조회 → request.state.user
```

- Starlette 세션은 **쿠키 자체에 데이터를 저장**합니다(서버 저장소 없음). 내용은 서명만 되고 암호화되지 않으므로 `user_id` 같은 비밀이 아닌 값만 넣습니다.
- `HttpOnly`: JS가 쿠키를 읽을 수 없어 XSS로 탈취하기 어렵습니다.
- `SameSite=Lax`: 다른 사이트에서 보낸 POST에는 쿠키가 실리지 않아 CSRF를 막는 데 도움이 됩니다.
- 로그인할 때 `session.clear()`를 먼저 호출해 이전 세션 내용을 지웁니다.

## 4. 비밀번호 저장 (bcrypt)

- 평문이나 단순 해시(SHA-256)는 금지입니다. bcrypt는 **솔트 + 의도적으로 느린 연산**을 씁니다.
- 같은 비밀번호도 해시가 매번 다르므로 `==` 비교는 안 되고, `bcrypt.checkpw`로 검증합니다.
- bcrypt는 72바이트까지만 반영하므로 가입할 때 72바이트를 넘으면 거부합니다.
- 없는 아이디로 로그인할 때도 더미 해시로 `checkpw`를 돌려서, 응답 시간으로 아이디 존재 여부를 알아낼 수 없게 했습니다.
- 실패 문구는 "아이디 또는 비밀번호가 올바르지 않습니다." 하나만 씁니다. 어느 쪽이 틀렸는지 알려 주지 않습니다.

## 5. SQLAlchemy 연관관계

```python
class Memo(Base):
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))      # DB: FK 컬럼 (N 쪽)
    author: Mapped["User"] = relationship(back_populates="memos")      # 객체: memo.author

class User(Base):
    memos: Mapped[list["Memo"]] = relationship(back_populates="author") # 객체: user.memos
```

- **FK는 N 쪽 테이블**에 있습니다. `relationship`은 컬럼이 아니라 "객체로 따라가는 길"입니다.
- `back_populates`로 양쪽을 연결하면 `memo.author = alice`만 해도 `alice.memos`에 메모가 **메모리상에서 바로** 추가됩니다.
- 같은 테이블을 FK 2개로 참조하면(`sender_id`, `receiver_id`) 어느 FK인지 `foreign_keys=`로 지정해야 합니다.
- N:M(회원 ↔ 메모)을 바로 매핑하지 않고 **중간 모델 Share**로 풀었습니다. 관계 자체에 상태·메시지·시각이 붙기 때문입니다.

### 삭제 정책 비교

| 정책 | 동작 | 언제 |
|---|---|---|
| `cascade="all, delete-orphan"` | 부모 삭제 시 자식도 ORM이 삭제 | 자식이 부모 없이는 의미 없음 (메모→공유) |
| 수동 삭제 / `passive_deletes` | 서비스가 직접 정리하거나 DB에 맡김 | 대량 삭제, 정리 순서 제어 필요 |
| `ondelete="SET NULL"` | FK를 NULL로 | 부모가 없어도 자식이 남아야 함 (예: 탈퇴 회원 글 보존) |
| 삭제 금지 (`RESTRICT`) | 자식이 있으면 부모 삭제 실패 | 주문 내역처럼 반드시 보존해야 함 |

이 앱은 메모(작성자의 개인 기록)와 공유(열람 권한)가 부모 없이 의미가 없으므로 `all, delete-orphan`을 썼습니다.
ORM을 거치지 않은 삭제에도 대비해 DB 쪽에 `ON DELETE CASCADE`도 걸었습니다.

### N+1 문제와 eager loading

- 목록 10개를 돌며 `memo.author`를 읽으면 SELECT가 1 + 10번 나갑니다(lazy loading).
- `selectinload(Memo.author)`를 쓰면 `WHERE id IN (...)` 한 번으로 미리 읽습니다.
- 회원 목록의 메모 수는 `LEFT JOIN + GROUP BY + COUNT` 한 번으로 구했습니다.

## 6. 양방향 관계 주의점

1. **순환 참조**: `user.memos[0].author.memos[0].author...`처럼 끝이 없습니다. JSON 직렬화나 `repr`이 무한 반복될 수 있습니다.
   → 출력 DTO는 한 방향만 담습니다. `ShareInMemo`에는 `memo` 필드가 없고 `UserBrief`에는 `memos`가 없습니다.
2. **세션 종료 후 lazy loading**: 세션이 닫힌 뒤 `memo.shares`에 접근하면 `DetachedInstanceError`가 납니다. 그래서 저장소에서 미리 로딩하고 DTO로 바꿉니다.
3. **한쪽만 수정**: `back_populates` 없이 양쪽을 따로 선언하면 한쪽을 바꿔도 다른 쪽에 반영되지 않습니다.
4. **cascade 범위**: `delete-orphan`은 리스트에서 빼기만 해도 DB에서 삭제됩니다. 의도한 동작인지 확인해야 합니다.

## 7. 상태 변경 로직이 중요한 이유

- CRUD는 "아무 값으로나 바꾸기"입니다. 비즈니스에는 **허용된 이동만** 있습니다. 거절된 요청을 수락할 수는 없습니다.
- 규칙이 라우터·템플릿·JS에 흩어지면 화면에서 버튼만 숨기고 서버는 막지 않는 구멍이 생깁니다.
- 이 앱은 `TRANSITIONS` 표 하나가 **서버 검증**과 **버튼 표시** 둘 다를 결정합니다.
- 상태와 함께 `responded_at`을 남기고, 화면에 "대기중 → 수락됨"을 보여 줘서 변경 전후를 구분합니다.

## 8. PRG + flash

- POST 처리 후 303으로 GET 화면에 보내면, 새로고침해도 POST가 다시 실행되지 않습니다.
- B6-2는 `?msg=created`를 썼고, 이번에는 세션이 있으므로 **flash 메시지를 세션에 한 번만** 담습니다.

## 9. 보안 체크

| 위협 | 대응 |
|---|---|
| 비로그인 접근 | 라우터 단위 `require_login` |
| 남의 자원 조작 (IDOR) | 서비스에서 작성자 / 보낸 사람 / 받은 사람 검사 → 403 |
| 세션 위조 | itsdangerous 서명, `SECRET_KEY`는 환경 변수로 |
| XSS | Jinja2 자동 이스케이프, 쿠키 `HttpOnly` |
| CSRF | `SameSite=Lax`, 상태 변경은 POST만 허용 |
| 오픈 리다이렉트 | `safe_next_path`: `/`로 시작하고 `//`가 아닌 경로만 허용 |
| 비밀번호 유출 | bcrypt 해시, 실패 문구 통일, 응답 시간 맞추기 |
| 오류 정보 노출 | 500 화면에는 일반 문구만, 상세 내용은 서버 로그에만 |
