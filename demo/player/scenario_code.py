"""구조와 코드: 평가 항목 2·3 의 설명을 실제 소스와 요청 결과로 보여 준다."""

from recorder import Recorder

AUTH, ROUTER, SERVICE, REPOSITORY = 2, 3, 4, 5  # 화면의 처리 단계 번호 (0부터)


def record_code(rec: Recorder) -> None:
    rec.program("code", "구조와 코드", {"alice": "일반 창 (앨리스)", "bob": "시크릿 창 (밥)"})
    _guard(rec)
    _transition(rec)
    _permission(rec)
    _relationship(rec)
    _cascade(rec)


def _guard(rec: Recorder) -> None:
    rec.chapter("d1", "1 차단 위치", "비로그인 요청은 코드 어디에서 막히나",
                "Depends로 연결된 함수를 순서대로 읽고, 화면 없이 직접 요청해 정말 막히는지 확인합니다.",
                "인증/인가가 Depends를 통해 어떤 흐름으로 처리되는가? 비로그인 요청은 코드상 어디에서 차단되는가?")
    rec.code("app/routers/memos.py", "router = APIRouter(", 1, "라우터 선언", AUTH,
             "이 한 줄이 메모 경로 전체를 보호합니다.",
             "라우터에 의존성을 걸었으므로 새 경로를 추가할 때 검사를 빠뜨려도 보호됩니다.", ("Depends(require_login)",))
    rec.code("app/auth/dependencies.py", "def require_login(", 9, "require_login", AUTH,
             "회원이 없으면 여기서 예외를 냅니다.",
             "예외가 나면 라우터 함수는 실행되지 않습니다. next_path는 로그인 후 돌아올 주소입니다.", ("if user is None", "raise LoginRequiredError"))
    rec.code("app/exception_handlers.py", "async def login_required_handler", 6, "예외 핸들러", AUTH,
             "예외를 303 리다이렉트로 바꾸는 곳입니다.",
             "인증 함수는 '로그인이 필요하다'는 사실만 알리고, 화면 이동은 이 핸들러가 맡습니다.", ("/login?next=", "HTTP_303"))
    rec.curl(None, "POST", "/memos/1/delete", "로그인 없이 삭제 요청",
             input=("화면을 거치지 않고 삭제 요청을 직접 보냅니다.", "버튼을 숨기기만 했다면 이 요청으로 메모가 지워집니다."),
             auth=("같은 관문에서 막힙니다.", "GET이든 POST든, 브라우저든 curl이든 같은 검사를 거칩니다.", "여기서 차단"),
             page=("로그인 화면으로 보내고 메모는 그대로입니다.", "오른쪽 아래 1번 메모가 남아 있습니다.", "서버 응답"))


def _transition(rec: Recorder) -> None:
    rec.chapter("d2", "2 상태 규칙", "상태 변경 규칙은 서비스 한 곳에",
                "허용된 이동만 적어 둔 표와 검사 순서를 읽고, 규칙을 어기는 요청을 직접 보내 봅니다.",
                "상태 변경 로직이 어느 계층에 있고 왜 그곳에 두었는가? 왜 중요한가?")
    rec.code("app/services/share_service.py", "TRANSITIONS: dict", 9, "상태 이동 표", SERVICE,
             "누가, 어떤 상태에서, 어디로 바꿀 수 있는지 적은 표입니다.",
             "화면의 버튼도 이 표로 만듭니다. 그래서 화면과 서버의 규칙이 어긋나지 않습니다.", ("ShareAction(",))
    rec.code("app/services/share_service.py", "if _actor_id(share, action.actor) != user.id", 12, "검사 순서", SERVICE,
             "사람을 먼저 확인하고, 그다음 현재 상태를 확인합니다.",
             "서비스는 HTTP를 모르므로 상태코드 대신 의미가 있는 예외를 냅니다.", ("!= user.id", "!= action.from_status", "update_status"))
    rec.visit("bob", "/login", "밥으로 로그인 준비",
              input=("시크릿 창에서 로그인 화면을 엽니다.", "밥은 2번 공유 요청을 보낸 사람입니다."),
              page=("로그인 화면입니다.", "이제 밥으로 로그인합니다.", (".card.form", "로그인 폼")))
    rec.submit("bob", "/login", "밥으로 로그인", {"username": "bob", "password": "bob12345"},
               input=("밥의 계정으로 로그인합니다.", "이 창의 쿠키를 다음 요청에 사용합니다."),
               page=("밥으로 로그인했습니다.", "이제 화면에 없는 요청을 직접 보내 봅니다.", (".topbar nav", "밥의 세션")))
    rec.curl("bob", "POST", "/shares/2/accept", "보낸 사람이 직접 수락 시도",
             input=("밥이 자기가 보낸 요청을 스스로 수락하려 합니다.", "화면에는 이 버튼이 없지만 요청은 만들 수 있습니다."),
             auth=("로그인은 되어 있으므로 관문은 통과합니다.", "인증만으로는 이 요청을 막을 수 없습니다.", "인증은 통과"),
             rule=("받은 사람이 아니어서 서비스가 거부합니다.", "표에 '수락은 받은 사람(receiver)만'이라고 적혀 있습니다.", "행위자 검사에서 차단"),
             page=("403이 돌아오고 상태는 대기중 그대로입니다.", "버튼을 숨기는 것과 별개로 서버가 규칙을 지킵니다.", "서버 응답"))
    rec.curl("bob", "POST", "/shares/1/reject", "수락된 요청을 다시 거절 시도",
             input=("밥이 이미 수락한 1번 요청을 거절하려 합니다.", "이번에는 받은 사람이 맞습니다. 상태만 맞지 않습니다."),
             rule=("현재 상태가 대기중이 아니어서 거부합니다.", "거절은 대기중에서만 가능합니다. 단순한 UPDATE였다면 그대로 바뀌었을 것입니다.", "상태 검사에서 차단"),
             page=("안내 문구가 나오고 상태는 수락됨 그대로입니다.", "허용된 이동만 가능하다는 점이 CRUD의 수정과 다릅니다.", "서버 응답"))


def _permission(rec: Recorder) -> None:
    rec.chapter("d3", "3 상태와 권한", "상태가 바뀌면 볼 수 있는 사람도 바뀐다",
                "앨리스가 공유를 해제하면 방금까지 메모를 읽던 밥이 바로 막힙니다.",
                "단순 CRUD가 아니라 상태 변경 로직이 왜 중요한가?")
    rec.click("bob", "/memos/1", "밥이 공유받은 메모 열람",
              input=("밥이 공유받은 메모를 엽니다.", "1번 공유가 수락됨 상태입니다."),
              page=("지금은 읽을 수 있습니다.", "수락된 공유가 열람 권한입니다.", (".info-box", "읽기 가능")))
    rec.visit("alice", "/login", "앨리스 로그인 화면",
              input=("일반 창에서 로그인 화면을 엽니다.", "공유를 보낸 앨리스로 로그인합니다."),
              page=("로그인 화면입니다.", "앨리스로 로그인합니다.", (".card.form", "로그인 폼")))
    rec.submit("alice", "/login", "앨리스로 로그인", {"username": "alice", "password": "alice1234"},
               input=("앨리스의 계정으로 로그인합니다.", "공유 해제는 보낸 사람만 할 수 있습니다."),
               page=("앨리스의 메모 목록입니다.", "맨 위의 메모가 밥에게 공유 중입니다.", ("main .list .row", "공유 중인 메모")))
    rec.click("alice", "/memos/1", "앨리스의 메모 상세",
              input=("공유 중인 메모를 엽니다.", "공유 현황을 확인합니다."),
              page=("수락된 공유에는 공유 해제 버튼이 있습니다.", "같은 표에서 '수락됨 상태의 보낸 사람'에게 허용된 행동입니다.",
                    ('[data-share-id="1"]', "수락됨")))
    rec.submit("alice", "/shares/1/revoke", "공유 해제",
               input=("공유 해제를 누릅니다.", "메모 자체는 건드리지 않습니다."),
               db=("status만 해제됨으로 바뀝니다.", "권한 테이블을 따로 두지 않고 이 상태값이 권한을 결정합니다."),
               page=("수락됨 → 해제됨으로 바뀌었습니다.", "이제 밥의 창을 확인합니다.", (".flash", "변경 전 → 변경 후")))
    rec.visit("bob", "/memos/1", "밥이 같은 메모를 새로고침",
              input=("밥이 읽고 있던 화면을 새로고침합니다.", "주소도 로그인도 그대로입니다."),
              rule=("수락된 공유가 없어 권한 검사에서 막힙니다.", "요청할 때마다 현재 상태를 확인하므로 해제가 바로 적용됩니다.", "인가에서 차단"),
              page=("403으로 바뀌었습니다.", "상태 하나가 바뀌자 볼 수 있는 사람이 바뀌었습니다.", (".card.center", "차단 안내")))


def _relationship(rec: Recorder) -> None:
    rec.chapter("d4", "4 연관관계", "양방향 연관관계는 어디에 있나",
                "모델의 back_populates와 순환 참조를 피하는 DTO를 읽습니다.",
                "연관관계(1:N, N:1)를 왜 그렇게 설계했는가? back_populates는 어디에 적용되어 있는가?")
    rec.code("app/models/memo.py", "    author: Mapped[User]", 7, "Memo 모델", REPOSITORY,
             "메모에서 작성자와 공유 목록으로 갈 수 있습니다.",
             "author는 N:1, shares는 1:N입니다. back_populates가 반대편 속성 이름을 가리킵니다.", ("back_populates=",))
    rec.code("app/models/user.py", "    memos: Mapped[list[Memo]]", 18, "User 모델", REPOSITORY,
             "반대편 User에도 짝이 되는 속성이 있습니다.",
             "Share는 회원을 두 번(보낸 사람, 받은 사람) 가리키므로 foreign_keys로 어느 쪽인지 구분합니다.",
             ('back_populates="author"', 'back_populates="sender"', 'back_populates="receiver"'), comments=False)
    rec.code("app/schemas/user.py", "class UserBrief(", 8, "출력용 DTO", SERVICE,
             "화면에 넘길 때는 한 방향만 담습니다.",
             "회원 → 메모 → 회원으로 끝없이 이어지는 순환 참조를 막기 위해 UserBrief에는 memos가 없습니다.",
             ("순환 참조 방지", "display_name"))


def _cascade(rec: Recorder) -> None:
    rec.chapter("d5", "5 삭제·위조", "메모를 지우면 공유도 지워진다",
                "부모를 삭제했을 때 자식이 어떻게 처리되는지, 쿠키를 고치면 어떻게 되는지 확인합니다.",
                "부모 모델 삭제 시 자식 데이터 처리 정책을 어떻게 설정했고, 왜 그 방식을 선택했는가?")
    rec.code("app/models/memo.py", "# [삭제 정책]", 6, "삭제 정책", REPOSITORY,
             "cascade로 공유 기록도 함께 지우도록 정했습니다.",
             "공유는 '이 메모를 볼 권한'이므로 메모가 없으면 남겨 둘 이유가 없습니다.", ('cascade="all, delete-orphan"',))
    rec.submit("alice", "/memos/1/delete", "메모 삭제",
               input=("앨리스가 1번 메모를 삭제합니다.", "실제 화면에서는 확인 창이 한 번 더 나옵니다."),
               rule=("작성자가 맞는지 확인합니다.", "공유받은 사람은 읽을 수만 있고 삭제할 수 없습니다."),
               db=("메모와 공유 기록이 함께 지워집니다.", "코드에서는 메모만 지웠지만 SQLAlchemy가 연결된 shares를 먼저 삭제했습니다."),
               page=("메모와 공유 기록이 삭제되었습니다.", "없는 메모를 가리키는 공유가 남지 않습니다.", (".flash", "삭제 결과")))
    rec.curl("bob", "GET", "/memos", "쿠키를 고쳐 앨리스인 척하기", forge=1,
             input=("밥이 쿠키의 user_id를 1(앨리스)로 고쳐 보냅니다.", "세션 쿠키의 내용은 누구나 읽고 고칠 수 있습니다."),
             auth=("서명이 맞지 않아 빈 세션이 됩니다.", "SECRET_KEY를 모르면 고친 내용에 맞는 서명을 만들 수 없습니다.", "위조 감지"),
             page=("로그인하지 않은 것으로 처리됩니다.", "쿠키 내용만 바꿔서는 다른 회원이 될 수 없습니다.", "서버 응답"))
