"""회원 관련 DTO: 입력 폼 검증(SignupForm/LoginForm) + 화면 출력용(UserBrief/MemberSummary)."""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.user import DISPLAY_NAME_MAX_LENGTH, USERNAME_MAX_LENGTH

USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,20}$")
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_BYTES = 72  # bcrypt 는 72바이트까지만 해시에 반영한다 → 초과 입력은 거부


class LoginForm(BaseModel):
    model_config = ConfigDict(frozen=True)

    username: str
    password: str

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value


class SignupForm(BaseModel):
    model_config = ConfigDict(frozen=True)

    username: str
    display_name: str = Field(max_length=DISPLAY_NAME_MAX_LENGTH)
    password: str
    password_confirm: str

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("display_name", mode="before")
    @classmethod
    def strip_display_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("username")
    @classmethod
    def check_username(cls, value: str) -> str:
        if not USERNAME_PATTERN.match(value):
            raise ValueError(
                f"아이디는 영문 소문자·숫자·밑줄(_) 3~{USERNAME_MAX_LENGTH}자로 입력해 주세요."
            )
        return value

    @field_validator("display_name")
    @classmethod
    def check_display_name(cls, value: str) -> str:
        if not value:
            raise ValueError("이름은 필수 입력값입니다.")
        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        if len(value) < PASSWORD_MIN_LENGTH:
            raise ValueError(f"비밀번호는 {PASSWORD_MIN_LENGTH}자 이상이어야 합니다.")
        if len(value.encode()) > PASSWORD_MAX_BYTES:
            raise ValueError("비밀번호가 너무 깁니다. (최대 72바이트)")
        return value

    @model_validator(mode="after")
    def check_confirm(self) -> "SignupForm":
        if self.password != self.password_confirm:
            raise ValueError("비밀번호 확인이 일치하지 않습니다.")
        return self


class UserBrief(BaseModel):
    """다른 DTO 안에 끼워 넣는 최소 회원 정보 (역참조 없음 → 순환 참조 방지)."""

    model_config = ConfigDict(from_attributes=True, frozen=True)

    id: int
    username: str
    display_name: str


class MemberSummary(BaseModel):
    """회원 목록 한 줄: 회원 정보 + 연관관계에서 계산한 숫자."""

    model_config = ConfigDict(frozen=True)

    user: UserBrief
    memo_count: int
    joined_at: datetime
