"""보너스: 회원가입·bcrypt, 검색·필터, 전역 예외 처리."""

from recorder import Recorder

SERVICE = 4


def record_bonus(rec: Recorder) -> None:
    rec.program("bonus", "보너스", {"carol": "일반 창 (캐럴)", "alice": "시크릿 창 (앨리스)"})
    _signup(rec)
    _search(rec)
    _errors(rec)


def _signup(rec: Recorder) -> None:
    rec.chapter("e1", "1 회원가입", "회원가입과 비밀번호 해싱",
                "잘못된 입력은 어디가 틀렸는지 알려 주고, 비밀번호는 해시로만 저장합니다.",
                "보너스: bcrypt 비밀번호 해싱과 회원가입")
    rec.visit("carol", "/signup", "회원가입 화면",
              input=("회원가입 주소를 입력합니다.", "새 회원 캐럴을 만듭니다."),
              page=("가입 화면입니다.", "먼저 일부러 짧은 비밀번호를 넣어 봅니다.", (".card.form", "가입 폼")))
    rec.submit("carol", "/signup", "짧은 비밀번호로 가입",
               {"username": "carol", "display_name": "캐럴", "password": "1234", "password_confirm": "1234"},
               input=("4자리 비밀번호로 가입을 시도합니다.", "비밀번호는 8자 이상이어야 합니다."),
               rule=("폼 검증에서 멈춰 서비스는 실행되지 않습니다.", "Pydantic의 SignupForm이 입력값을 먼저 확인합니다.", "입력값 검증"),
               page=("틀린 칸 바로 아래에 이유가 나옵니다.", "아이디와 이름은 지워지지 않고 그대로 남아 있습니다.",
                     (".field-error", "틀린 이유")))
    rec.submit("carol", "/signup", "올바른 비밀번호로 가입",
               {"username": "carol", "display_name": "캐럴", "password": "carol1234", "password_confirm": "carol1234"},
               input=("조건에 맞는 비밀번호로 다시 가입합니다.", "이번에는 검증을 통과합니다."),
               db=("비밀번호 대신 bcrypt 해시가 저장됩니다.", "INSERT 문에 carol1234가 아니라 $2b$12$로 시작하는 해시가 들어 있습니다."),
               page=("가입하면 바로 로그인됩니다.", "메모가 없는 새 회원의 첫 화면입니다.", (".flash", "가입 완료"), (".topbar nav", "로그인 상태")))
    rec.code("app/auth/security.py", "def hash_password(", 11, "해싱 코드", SERVICE,
             "가입할 때 해시를 만들고, 로그인할 때 비교합니다.",
             "해시는 원래 비밀번호로 되돌릴 수 없습니다. 솔트가 매번 달라 같은 비밀번호도 해시가 다릅니다.", ("bcrypt.hashpw", "bcrypt.checkpw"))


def _search(rec: Recorder) -> None:
    rec.chapter("e2", "2 검색·필터", "검색어와 상태로 골라 보기",
                "메모는 제목과 내용으로 검색하고, 공유함은 상태별로 걸러 봅니다.",
                "보너스: 검색·상태 필터")
    rec.visit("alice", "/login", "앨리스 로그인 화면",
              input=("샘플 데이터가 있는 앨리스로 바꿉니다.", "시크릿 창을 사용합니다."),
              page=("로그인 화면입니다.", "앨리스로 로그인합니다.", (".card.form", "로그인 폼")))
    rec.submit("alice", "/login", "앨리스로 로그인", {"username": "alice", "password": "alice1234"},
               input=("앨리스의 계정으로 로그인합니다.", "메모 두 개가 준비되어 있습니다."),
               page=("검색하기 전에는 메모가 두 개입니다.", "중요 표시가 있는 메모가 위에 나옵니다.", ("main .list", "메모 2개")))
    rec.submit("alice", "/memos", "메모 검색", {"q": "우유"},
               input=("검색어로 우유를 입력합니다.", "제목에는 없고 내용에만 있는 낱말입니다."),
               page=("내용에 우유가 있는 메모만 남았습니다.", "검색어는 주소의 q에 남아 새로고침하거나 공유해도 유지됩니다.",
                     ("main .list", "검색 결과")))
    rec.click("alice", "/shares", "공유함 열기",
              input=("공유함으로 이동합니다.", "상태별 필터를 확인합니다."),
              page=("받은 요청 하나가 대기중입니다.", "필터는 전체 상태로 되어 있습니다.", ("form.search", "상태 필터")))
    rec.submit("alice", "/shares", "수락됨만 보기", {"status": "accepted"},
               input=("상태를 수락됨으로 고릅니다.", "선택한 상태가 쿼리의 WHERE 조건에 추가됩니다."),
               page=("수락한 요청이 없다는 안내가 나옵니다.", "대기중인 요청은 조건에 맞지 않아 빠졌습니다.", (".empty", "필터 결과")))


def _errors(rec: Recorder) -> None:
    rec.chapter("e3", "3 예외 처리", "어떤 오류든 같은 모양의 안내 화면",
                "없는 메모, 없는 주소, 잘못된 형식을 차례로 요청합니다.",
                "보너스: 전역 예외 처리")
    rec.visit("alice", "/memos/999", "없는 메모",
              input=("없는 번호의 메모를 엽니다.", "주소 형식은 맞지만 데이터가 없습니다."),
              rule=("서비스가 NotFoundError를 냅니다.", "서비스는 404라는 숫자를 모릅니다. 핸들러가 예외를 404로 바꿉니다."),
              page=("몇 번 메모가 없는지 알려 줍니다.", "로그인 상태의 메뉴도 유지됩니다.", (".card.center", "404 안내")))
    rec.visit("alice", "/nothing", "없는 주소",
              input=("앱에 없는 주소를 입력합니다.", "연결된 라우터가 없습니다."),
              page=("같은 모양의 404 화면입니다.", "기본 JSON 오류 대신 안내 화면이 나옵니다.", (".card.center", "404 안내")))
    rec.visit("alice", "/memos/abc", "형식이 잘못된 주소",
              input=("숫자가 와야 할 자리에 글자를 넣습니다.", "memo_id는 정수여야 합니다."),
              page=("400 안내 화면이 나옵니다.", "세 가지 오류가 모두 한 파일(exception_handlers.py)에서 처리됩니다.", (".card.center", "400 안내")))
