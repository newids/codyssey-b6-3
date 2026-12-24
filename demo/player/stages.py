"""추적 기록 → 화면 오른쪽의 "서버 처리 6단계". 값은 모두 실제 호출 결과에서 나온다."""

from itsdangerous import BadSignature, TimestampSigner

from app.routers import auth, home, members, memos, shares
from app_env import SECRET_KEY
from tracer import Call, Tracer

SKIPPED = "실행되지 않음"
ENDPOINTS = {
    route.endpoint.__code__ for module in (home, auth, memos, shares, members) for route in module.router.routes
}


def _stage(value: str, state: str, call: Call | None = None, sql: list[str] | None = None) -> dict:
    stage = {"v": value, "s": state}
    if call:
        stage["c"] = f"{call.ref} {call.name}"
    if sql:
        stage["sql"] = sql
    return stage


def _cookie_stage(trace: Tracer, cookie: str | None) -> dict:
    call = trace.find("get_session_user_id")
    if cookie is None:
        return _stage("쿠키 없음", "none", call)
    try:
        TimestampSigner(SECRET_KEY).unsign(cookie)
    except BadSignature:
        return _stage("서명 불일치 → 빈 세션", "stop", call)
    return _stage(f"user_id = {call.text}", "ok", call) if call and call.text else _stage("user_id 없음", "none", call)


def _user_stage(trace: Tracer) -> dict:
    call = trace.find("load_current_user") or trace.find("find_session_user")
    return _stage(call.text, "ok", call) if call and call.text else _stage("None (비로그인)", "none", call)


def _guard_stage(trace: Tracer) -> dict:
    call = trace.find("require_login")
    if call is None:
        return _stage("검사 대상 아님", "none")
    if call.error:
        return _stage(f"차단: {type(call.error).__name__}", "stop", call)
    return _stage("통과", "ok", call)


def _router_stage(trace: Tracer, status: int) -> dict:
    call = next((c for c in trace.calls if c.code in ENDPOINTS), None)
    if call is None:
        reason = {404: "일치하는 경로 없음", 400: "주소 형식 오류"}.get(status, SKIPPED)
        return _stage(reason, "stop" if status in (400, 404) else "skip")
    return _stage("입력값 검증 실패" if status == 422 else "실행", "stop" if status == 422 else "ok", call)


def _service_stage(trace: Tracer, idle: str) -> dict:
    calls = [c for c in trace.calls if c.layer == "services" and c.caller == "routers"]
    if not calls:
        return _stage(idle, "skip")
    failed = next((c for c in calls if c.error), None)
    if failed:
        return _stage(f"{type(failed.error).__name__}: {failed.error}", "stop", failed)
    first = calls[0]
    if first.name == "AuthService.authenticate" and not first.text:
        return _stage("None (아이디·비밀번호 불일치)", "stop", first)
    more = f" (외 {len(calls) - 1}개 호출)" if len(calls) > 1 else ""
    return _stage((first.text or "완료") + more, "ok", first)


def _repository_stage(trace: Tracer, idle: str) -> dict:
    calls = [c for c in trace.calls if c.layer == "repositories" and c.caller == "services"]
    if not calls:
        return _stage(idle, "skip")
    if not trace.writes:
        return _stage("조회만, 변경 없음", "ok", calls[-1])
    verbs = ("create", "update", "update_status", "delete")
    writer = next(c for c in calls if c.name.split(".")[1] in verbs)
    return _stage("저장", "ok", writer, trace.writes)


def build_stages(trace: Tracer, cookie: str | None, status: int) -> list[dict]:
    router = _router_stage(trace, status)
    idle = "호출할 필요 없음" if router["s"] == "ok" else SKIPPED
    return [
        _cookie_stage(trace, cookie),
        _user_stage(trace),
        _guard_stage(trace),
        router,
        _service_stage(trace, idle),
        _repository_stage(trace, idle),
    ]
