"""인증(누구인가?)·인가(들어갈 수 있는가?) 로직을 모아 둔 패키지.

- security.py     : 비밀번호 해싱/검증 (bcrypt)
- session.py      : 세션 쿠키에 로그인 정보 저장/삭제, 안전한 next 주소 판별
- dependencies.py : Depends 로 쓰는 함수 (get_current_user, require_login)
"""
