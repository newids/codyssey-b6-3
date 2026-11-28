"""인증 비즈니스 로직: 로그인 검증, 회원가입."""

from app.auth.security import DUMMY_PASSWORD_HASH, hash_password, verify_password
from app.errors import DuplicateError
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import LoginForm, SignupForm


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self.users = users

    def authenticate(self, form: LoginForm) -> User | None:
        """성공 시 User, 실패 시 None. 아이디/비밀번호 중 무엇이 틀렸는지는 알려주지 않는다."""
        user = self.users.find_by_username(form.username)
        if user is None:
            verify_password(form.password, DUMMY_PASSWORD_HASH)  # 응답 시간 맞추기
            return None
        if not verify_password(form.password, user.password_hash):
            return None
        return user

    def register(self, form: SignupForm) -> User:
        if self.users.find_by_username(form.username) is not None:
            raise DuplicateError("이미 사용 중인 아이디입니다.")
        return self.users.create(form.username, form.display_name, hash_password(form.password))
