/* 항목 3. 핵심 개념 */
"use strict";

answer("3-1", (P, [a, b, d, e]) => {
  const stops = [["SessionMiddleware", "쿠키 서명 확인", a], ["load_current_user", "회원 찾기", b], ["require_login", "로그인 관문", d], ["라우터 함수", "서비스 호출", e], ["서비스", "자원 권한 검사", e + 1]];
  const X = (k) => 120 + k * 345, Y = 330;
  stops.slice(1).forEach((_, k) => lineOf(P, `M${X(k) + 304} ${Y + 75}H${X(k + 1) - 4}`, a + 0.2, "var(--line)"));
  stops.forEach(([name, job, at], k) => {
    const el = card(P, [X(k), Y, 300, 150], `<span class="${k < 3 ? "m" : ""}" style="font-size:${k < 3 ? 25 : 30}px">${name}</span><small style="font-family:var(--sans);font-size:27px">${job}</small>`, "mid");
    rise(el, a + k * 0.1, 20); swapClass(el, "on", at + 0.2);
  });
  const span = (x, w, text, at) => { lineOf(P, `M${x} 300V276H${x + w}V300`, at); rise(put(P, "lab", [x, 220, w], text), at + 0.2, 10); };
  span(120, 990, "인증: 누구인가", a + 0.6); span(1500, 300, "인가: 해도 되는가", e + 1.2);
  const dot = put(P, "tick", [250, Y - 20]);
  setStyle(dot, { background: "var(--key)", zIndex: "3", border: "4px solid #fff" });
  move(dot, a, 0.2, { o: [0, 1] }, "lin");
  onFrame((t) => {
    const hops = [[b, 0], [d, 1], [e, 2], [e + 1, 3]];
    const x = hops.reduce((sum, [at]) => sum + 345 * ramp(t, at - 0.25, 0.5, "io"), 0);
    dot.style.transform = `translateX(${x}px)`;
  });
  const value = (k, text, at) => { const el = put(P, "lab m", [X(k) - 20, 500, 340], text); el.style.fontSize = "24px"; el.style.lineHeight = "1.4"; rise(el, at, 10); };
  value(0, 'session["user_id"]<br>= 1', a + 1); value(1, "request.state.user<br>= 앨리스", b + 1);
  const exit = (k, title, sub, at) => {
    arrow(P, [X(k) + 150, 488, X(k) + 150, 604], at, "var(--red)");
    rise(card(P, [X(k) - 90, 616, 390, 170], `<span class="red">${title}</span><small>${sub}</small>`, "mid"), at + 0.3);
  };
  exit(2, "회원이 없으면 303", "→ /login?next=…", d + 1.2);
  exit(4, "권한이 없으면 403", "ForbiddenError", e + 2);
});

answer("3-2", (P, [a, b, d, e]) => {
  [["쿠키가 없거나 만료됐다", "로그인 전이거나 8시간이 지남"], ["서명이 틀리다", "쿠키를 고쳐 보냄"], ["회원이 DB에 없다", "이미 삭제된 회원"]].forEach(([t, s], k) =>
    place(card(P, [120 + k * 570, 222, 540, 140], `<div class="t">${t}<small>${s}</small></div>`, "pad"), a + 0.3 + k * 0.6));
  const rows = [["memos.py:22  ", "/memos"], ["shares.py:16 ", "/shares"], ["members.py:13", "/members"]];
  const decl = term(P, [120, 398, 1680, 178], rows.map(([f, p]) => `<i>${f}</i>  APIRouter(prefix="${p}", ${" ".repeat(8 - p.length)}<span class="hl">dependencies=[Depends(require_login)]</span>)`).join("\n"));
  rise(decl, b); lit(decl, b + 0.8);
  const raise = term(P, [120, 612, 870, 250], '<i>dependencies.py:45</i>\nif user is None:\n    …\n    <span class="hl">raise LoginRequiredError(next_path)</span>');
  const handle = term(P, [1070, 612, 730, 250], '<i>exception_handlers.py:50</i>\nRedirectResponse(\n    "/login?next=…",\n    <span class="hl">status_code=303</span>)');
  rise(raise, d); lit(raise, d + 0.5);
  arrow(P, [1002, 737, 1056, 737], d + 1.4);
  rise(handle, d + 1.6); lit(handle, d + 2.2);
  pop(pill(P, "ACCEPTED", [1494, 454, 280, 66], "새 경로도 보호"), e + 0.8);
});

answer("3-3", (P, [a, b, d, e]) => {
  const db = card(P, [120, 224, 760, 300], `<h3>DB의 memos</h3><p>id&nbsp;&nbsp;title&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;author_id</p>`, "table");
  rise(db, a);
  const cell = (x, text, cls = "") => rise(put(P, `t ${cls}`, [x, 400], text), a + 0.4, 10);
  cell(150, "1", "m"); cell(218, "FastAPI 인증 정리"); cell(598, "1", "m key");
  pop(put(P, "frame", [574, 390, 72, 68]), a + 1);
  pipes(P, ["M892 374H1016"], () => b);
  const obj = card(P, [1030, 224, 770, 300], '<h3>파이썬 객체</h3>', "table");
  rise(obj, b);
  rise(put(P, "t m", [1062, 330], 'memo.author'), b + 0.5, 10); rise(put(P, "t", [1360, 330], "앨리스 회원"), b + 0.7, 10);
  rise(put(P, "t m", [1062, 412], 'alice.memos'), b + 1.6, 10); rise(put(P, "t", [1360, 412], "메모 2개의 목록"), b + 1.8, 10);
  const code = term(P, [120, 566, 980, 290], '<i># tests/test_models_and_services.py</i>\nmemo  = Memo(title="t", content="c", author=alice)\nshare = Share(memo=memo, sender=alice, receiver=bob)\ndb.add(memo); db.commit()\n<span class="hl">share.memo_id == memo.id</span>  <em># 자동으로 채워짐</em>');
  rise(code, d); lit(code, d + 2);
  const eager = term(P, [1140, 566, 660, 290], '<i># memo_repository.py</i>\nselect(Memo).options(\n  <span class="hl">selectinload</span>(Memo.author),\n  <span class="hl">selectinload</span>(Memo.shares)\n    .selectinload(Share.receiver))');
  rise(eager, e); lit(eager, e + 0.8);
});

/* typewriter-moves: 아무 값이나 → 정해진 순서로 */
answer("3-4", (P, [a, b, d, e]) => {
  const title = put(P, "", [120, 212], "", "h2");
  retype(title, a + 0.1, "누구나, 아무 값으로", "정해진 사람이, 정해진 상태에서");
  [["누가", "받은 사람만 수락하고 거절한다"], ["어떤 상태에서", "대기중일 때만 수락할 수 있다"], ["무엇이 생기나", "수락하면 읽을 권한이 생긴다"]].forEach(([t, s], k) =>
    place(card(P, [120 + k * 570, 330, 540, 140], `<div class="t key">${t}<small>${s}</small></div>`, "pad"), b + k * 0.8));
  const reply = (x, who, code, text, at) => {
    const box = term(P, [x, 510, 825, 178], `<i># ${who}</i>\n$ POST /shares/2/accept\n<u>${code}  ${text}</u>`);
    rise(box, at);
  };
  reply(120, "보낸 사람(밥)이 직접 수락", "403", "접근 권한이 없습니다", d);
  reply(975, "이미 수락한 요청을 또 수락", "303", "‘수락됨’ 상태에서는 ‘수락’할 수 없습니다.", d + 1.6);
  [["PENDING", "대기중", "403", "red"], ["ACCEPTED", "수락됨", "200", "key"], ["OFF", "해제됨", "403", "red"]].forEach(([cls, s, code, color], k) => {
    const x = 120 + k * 570, at = e + k * 0.7;
    rise(card(P, [x, 728, 540, 124], ""), at);
    rise(pill(P, cls, [x + 28, 758, 160, 64], s), at, 12);
    rise(put(P, "t m", [x + 214, 768], "/memos/3"), at, 12);
    rise(put(P, `t m ${color}`, [x + 430, 768], code), at + 0.3, 12);
  });
});
