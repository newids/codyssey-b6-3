"""도메인 예외. 서비스는 HTTP 를 모르므로 상태코드 대신 "의미 있는 예외"를 던지고,
main.py 에 등록한 전역 예외 핸들러가 이를 일관된 안내 화면/리다이렉트로 바꾼다.
"""


class AppError(Exception):
    """사용자에게 보여줄 수 있는 메시지를 가진 모든 도메인 예외의 부모."""

    status_code = 400
    title = "요청을 처리할 수 없습니다"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidInputError(AppError):
    """사용자가 고칠 수 있는 입력 문제 (예: 없는 회원에게 공유, 자기 자신에게 공유)."""

    status_code = 400
    title = "입력값을 확인해 주세요"


class NotFoundError(AppError):
    status_code = 404
    title = "해당 데이터를 찾을 수 없습니다"


class ForbiddenError(AppError):
    """로그인은 했지만 이 자원에 대한 권한이 없다 (예: 남의 메모 수정)."""

    status_code = 403
    title = "접근 권한이 없습니다"


class InvalidStateError(AppError):
    """허용되지 않은 상태 전이 (예: 이미 거절된 요청을 수락)."""

    status_code = 409
    title = "지금 상태에서는 할 수 없는 작업입니다"


class DuplicateError(AppError):
    status_code = 409
    title = "이미 존재합니다"


class LoginRequiredError(Exception):
    """비로그인 사용자가 보호 경로에 접근했다. 핸들러가 /login 으로 리다이렉트한다."""

    def __init__(self, next_path: str) -> None:
        super().__init__("login required")
        self.next_path = next_path
