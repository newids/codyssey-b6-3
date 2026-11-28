"""비밀번호 해싱. 평문은 저장하지 않고, bcrypt(솔트 포함 단방향 해시)만 저장한다."""

import bcrypt


def hash_password(password: str) -> str:
    # gensalt(): 매번 다른 솔트 → 같은 비밀번호라도 해시가 달라 레인보우 테이블 공격 방지
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        # 72바이트 초과 입력 또는 손상된 해시 → 로그인 실패로 처리
        return False


# 존재하지 않는 아이디로 로그인할 때도 같은 시간만큼 bcrypt 를 돌려
# "아이디가 있는지"를 응답 시간으로 추측하지 못하게 한다 (timing attack 완화)
DUMMY_PASSWORD_HASH = hash_password("dummy-password-for-timing")
