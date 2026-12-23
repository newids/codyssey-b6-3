# 03. 시연 대본 (약 5분)

## 준비 (시연 전)

```bash
cd codyssey-b6-3 && source .venv/bin/activate
rm -f database.db                                   # 샘플 데이터를 처음 상태로
export SECRET_KEY=demo-secret
uvicorn app.main:app --port 8000
```

- 브라우저 탭 2개: 일반 창(alice), 시크릿 창(bob). 쿠키가 분리되어 두 회원을 동시에 보여 줄 수 있습니다.
- 에디터에 열어 둘 파일: `app/auth/dependencies.py`, `app/routers/memos.py`(router 선언부), `app/services/share_service.py`(TRANSITIONS), `app/models/memo.py`(cascade 주석)
- 녹화본: `docs/demo.mp4` (27초)
- 시연 재생기: `demo/motion/index.html` (서버 없이 아래 흐름을 단계별로 재생, 사용법은 README 9절)

## 흐름

| # | 행동 | 보여줄 것 | 말할 것 |
|---|---|---|---|
| 1 | `http://localhost:8000/` 접속 | 우상단 [회원가입] [로그인], 핵심 메뉴 없음 | "로그인 전에는 메뉴가 숨겨져 있습니다." |
| 2 | 주소창에 `/memos` **직접 입력** | 로그인 화면 + "로그인이 필요한 페이지입니다" | "URL을 직접 쳐도 `require_login`에서 막히고 303으로 이동합니다." |
| 3 | alice / `wrong` 로그인 | 빨간 "아이디 또는 비밀번호가 올바르지 않습니다." (401) | "실패 이유는 하나의 문구로 통일했습니다." |
| 4 | alice / `alice1234` 로그인 | 원래 가려던 `/memos`로 이동, "앨리스님 환영합니다" + [로그아웃] | "next 파라미터로 원래 주소에 돌아오고, 외부 주소는 허용하지 않습니다." |
| 5 | [공유함] 클릭 | bob이 보낸 "제주 여행 계획" **대기중** 배지, [수락] [거절] | "버튼은 서비스가 계산한 '지금 가능한 행동'만 나옵니다." |
| 6 | [수락] | 초록 문구 **"대기중 → 수락됨"**, 배지 변경, 버튼 사라짐 | "상태 변경 전후가 화면에 표시됩니다." |
| 7 | 메모 제목 클릭 | bob의 메모 읽기 전용 + "밥님이 공유한 메모입니다" | "수락한 회원만 열람할 수 있습니다 (자원 단위 인가)." |
| 8 | [내 메모] → [새 메모 작성] → 저장 | "메모가 등록되었습니다", 작성자 앨리스 | 데이터 생성 |
| 9 | 상세 하단에서 받는 회원 bob 선택 → [공유 요청 보내기] | 공유 현황에 **대기중** 행 + [요청 취소] | "1:N 관계인 memo.shares가 화면에 나옵니다." |
| 10 | **시크릿 창**: bob 로그인 → 공유함 → [거절] | "대기중 → 거절됨" | 받은 사람만 수락/거절할 수 있음 |
| 11 | alice 창 새로고침 | 공유 현황 **거절됨**, 버튼 없음 | 같은 데이터를 양쪽에서 확인 |
| 12 | alice 창에서 `/memos/4` 입력 (bob의 비공유 메모) | **403 접근 권한이 없습니다** | "로그인했어도 남의 메모는 막힙니다. 인증과 인가는 별개입니다." |
| 13 | [회원] → 밥 | "밥님과 주고받은 공유" 목록 | 회원 ↔ 공유 ↔ 메모 연관관계 출력 |
| 14 | [로그아웃] → `/shares` 입력 | "로그아웃되었습니다" → 다시 로그인 화면 | 세션 삭제가 즉시 반영됨 |

## 코드 설명 (1~2분)

1. `app/routers/memos.py`: `APIRouter(prefix="/memos", dependencies=[Depends(require_login)])` 한 줄로 파일 전체를 보호
2. `app/auth/dependencies.py`: 세션의 `user_id` → DB 조회 → 없으면 `LoginRequiredError` → `exception_handlers.py`가 303 처리
3. `app/services/share_service.py`: `TRANSITIONS` 표와 `transition()`의 검사 순서 (권한 → 현재 상태 → 변경)
4. `app/models/memo.py`: `cascade="all, delete-orphan"` 주석 (메모를 지우면 공유 기록도 의미가 없음)

## 터미널 보조 시연 (선택)

```bash
./scripts/auth_check.sh          # 303 / 401 / 303 / 200 / 303
python scripts/inspect_db.py     # shares JOIN 결과에서 status 컬럼이 바뀐 것 확인
python -m unittest discover -s tests -t .   # 51 tests OK
```

## 예상 질문 대비

- **"버튼을 숨기기만 한 거 아닌가요?"** → `curl -X POST`로 남의 공유를 수락하면 403이 납니다 (`test_other_users_cannot_modify_memo_or_share_state`).
- **"쿠키를 조작하면?"** → 서명이 맞지 않아 빈 세션이 되고 로그인 화면으로 갑니다 (`test_tampered_session_cookie_is_rejected`).
