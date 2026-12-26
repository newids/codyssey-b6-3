/* 항목 4. 확장과 심화, 마무리. 4-3 과 4-4 는 아직 구현하지 않은 설계안이다(화면에 표시한다). */
"use strict";

answer("4-1", (P, [a, b, d, e]) => {
  rise(put(P, "t key", [120, 210], "사용자가 보는 순서"), a, 10);
  ["로그인", "메모 작성", "공유 요청", "상대가 수락", "함께 읽기"].forEach((text, k) => {
    const x = 120 + k * 345, at = k < 3 ? a + 0.4 + k * 0.9 : b + 0.2 + (k - 3) * 1.4;
    place(card(P, [x, 268, 300, 120], text, `mid ${k > 2 ? "on" : ""}`), at);
    if (k) arrow(P, [x - 39, 328, x - 7, 328], at - 0.1, "var(--key)", 0.3);
  });
  rise(put(P, "t key", [120, 446], "개발자가 보는 순서"), d, 10);
  const nodes = [["브라우저", "쿠키"], ["인증", "auth/"], ["라우터", "routers/"], ["서비스", "services/"], ["저장소", "repositories/"], ["SQLite", "database.db"]];
  const X = (k) => 120 + k * 288;
  nodes.forEach(([t, s], k) => {
    rise(card(P, [X(k), 504, 240, 130], `${t}<small>${s}</small>`, "mid"), d + 0.2 + k * 0.45);
    if (k) arrow(P, [X(k) - 42, 569, X(k) - 7, 569], d + 0.2 + k * 0.45, "var(--key)", 0.3);
  });
  const back = [[4, "모델 객체"], [3, "DTO"], [2, "Jinja2"], [0, "HTML"]];
  lineOf(P, `M${X(5) + 120} 642V762H${X(4) + 246}`, e, "var(--key)", 0.4);
  back.forEach(([k, text], n) => {
    const at = e + 0.3 + n * 0.7;
    rise(card(P, [X(k), 712, 240, 100], text, "mid on"), at, 14);
    if (n) arrow(P, [X(back[n - 1][0]) - 7, 762, X(k) + 249, 762], at - 0.2, "var(--key)", 0.4);
  });
  arrow(P, [X(0) + 120, 706, X(0) + 120, 644], e + 3, "var(--key)", 0.3);
});

answer("4-2", (P, [a, b, d, e]) => {
  const row = put(P, "fade", [120, 214, 1800, 110]);
  const names = ["memo", ".author", ".memos[0]", ".author", ".memos[0]", ".author", ".memos[0]", ".author"];
  names.reduce((x, name, k) => {
    const w = 60 + name.length * 19;
    pop(put(row, `abs pill ${k % 2 ? "ACCEPTED" : "PENDING"}`, [x, 16, w, 78], `<span class="m">${name}</span>`), a + 0.2 + k * 0.4);
    return x + w + 20;
  }, 0);
  const dto = (x, name, rows, at) => {
    const el = card(P, [x, 360, 510, 290], `<h3 class="m" style="font-size:30px">${name}</h3>${rows.map((r) => `<p style="font-size:26px;padding-top:18px">${r}</p>`).join("")}`, "table");
    rise(el, at);
  };
  dto(120, "MemoDetail", ["title, content", "author: UserBrief", "shares: [ShareInMemo]"], b);
  arrow(P, [640, 505, 678, 505], b + 0.8);
  dto(690, "ShareInMemo", ["status, message", "receiver: UserBrief", '<span class="strike">memo</span>&nbsp; 담지 않음'], b + 0.9);
  rise(card(P, [1260, 360, 540, 135], '<div class="t"><span class="red">세션이 닫힌 뒤 읽으면</span><small class="m">DetachedInstanceError</small></div>', "pad"), d);
  rise(card(P, [1260, 515, 540, 135], '<div class="t"><span class="key">저장소에서 미리 읽으면</span><small class="m">selectinload(Memo.shares)</small></div>', "pad on"), d + 1.5);
  [["Share.sender_id", "User.sent_shares", "보낸 사람"], ["Share.receiver_id", "User.received_shares", "받은 사람"]].forEach(([fk, attr, who], k) => {
    const y = 690 + k * 96, at = e + k * 0.6;
    pop(card(P, [120, y, 480, 78], fk, "mid m"), at); pop(card(P, [1160, y, 480, 78], attr, "mid m"), at + 0.1);
    rise(put(P, "t", [1664, y + 18], who), at + 0.3, 10);
    rise(put(P, "lab m", [606, y - 4, 548], "foreign_keys"), at + 0.6, 8);
  });
  pipes(P, ["M604 746H1156", "M604 842H1156"], (k) => e + 0.3 + k * 0.6);
});

/* list-stack-press: 고칠 곳이 위에서 한 장씩 내려앉고 계수기가 같이 넘어간다 */
answer("4-3", (P, [a, b, d, e]) => {
  const rows = [["models/user.py", "role 컬럼", a + 1.6], ["auth/dependencies.py", 'require_role("admin")', b + 1.4], ["routers/admin.py", "관리자 라우터 (새 파일)", d], ["services/", "권한 검사에 관리자 규칙", d + 1.6],
    ["templates/base.html", "관리자 메뉴", e], ["seed.py", "관리자 테스트 계정", e + 0.6], ["README.md", "/admin/** 경로 정책", e + 1.2]];
  const FLY = 22 * F, landings = rows.map(([, , at]) => at + FLY * 0.8);
  const stack = put(P, "", [120, 222, 1120, 640]);
  rows.forEach(([file, what, at], k) => {
    const el = put(stack, "abs card row", [0, k * 92, 1120, 80], `<b>${file}</b><span style="margin-left:auto;font-weight:600">${what}</span>`);
    move(el, at, 0.12, { o: [0, 1] }, "lin");
    move(el, at, FLY, { y: [-70, 0], r: [k % 2 ? -1 : 1, 0], s: [1.05, 1] }, "land");
    swapClass(el, "on", at + FLY, rows[k + 1]?.[2] ?? Infinity);
  });
  pressOn(stack, landings);
  const counter = put(P, "counter", [1330, 214], '<div class="roll"></div><span>곳 수정</span>');
  pop(counter, a + 0.8);
  digitRoll(counter.firstChild, landings);
  rise(card(P, [1310, 420, 490, 150], "require_login<small style=\"font-family:var(--sans)\">로그인 관문, 그대로 둔다</small>", "mid"), b);
  arrow(P, [1555, 578, 1555, 640], b + 1);
  rise(card(P, [1310, 650, 490, 170], 'require_role("admin")<small style="font-family:var(--sans)">역할 검사, 한 겹 더한다</small>', "mid on"), b + 1.4);
});

answer("4-4", (P, [a, b, d, e]) => {
  const ticks = (items) => `<ul class="ticks">${items.map((s) => `<li><span class="tick">${TICK}</span>${s}</li>`).join("")}</ul>`;
  place(card(P, [120, 222, 825, 270], `<div class="t key" style="margin-bottom:18px">같은 사이트</div>${ticks(["세션 쿠키를 그대로 사용", 'fetch에 credentials: "include"', "CSRF 토큰 추가"])}`, "pad"), a + 0.2);
  place(card(P, [975, 222, 825, 270], `<div class="t key" style="margin-bottom:18px">다른 출처, 모바일 앱</div>${ticks(["짧은 access 토큰 + refresh 토큰", "Authorization: Bearer 헤더", "OAuth2PasswordBearer로 검증"])}`, "pad"), b + 0.2);
  rise(card(P, [120, 532, 700, 140], '<span><span class="mute">지금</span>&nbsp;&nbsp;303 → /login</span><small style="font-family:var(--sans)">화면으로 이동</small>', "mid"), d);
  arrow(P, [850, 602, 1070, 602], d + 0.6);
  rise(card(P, [1100, 532, 700, 140], '<span><span class="mute">전환 후</span>&nbsp;&nbsp;401 JSON</span><small>WWW-Authenticate: Bearer</small>', "mid on"), d + 0.9);
  [["서비스", "services/"], ["저장소", "repositories/"], ["모델", "models/"]].forEach(([t, s], k) => {
    const x = 120 + k * 570;
    rise(card(P, [x, 712, 540, 140], `<div class="t">${t}<small class="m">${s}</small></div>`, "pad"), e + k * 0.3);
    pop(pill(P, "ACCEPTED", [x + 364, 750, 146, 62], "그대로"), e + 0.8 + k * 0.3);
  });
});

answer("4-5", (P, [a, b, d, e]) => {
  pop(card(P, [120, 250, 400, 120], "서명 쿠키<small>user_id</small>", "mid on"), a);
  [0, 1, 2].forEach((k) => {
    const x = 760 + k * 360, at = a + 0.8 + k * 0.7;
    place(card(P, [x, 250, 320, 120], `서버 ${k + 1}<small>같은 SECRET_KEY</small>`, "mid"), at);
  });
  arrow(P, [530, 310, 744, 310], a + 0.6);
  const heads = ["지금: 서명 쿠키", "JWT", "Redis 세션"], cues = [b, d, e];
  const rows = [["서버 늘리기", ["쉬움", "쉬움", "저장소를 함께 쓰면 됨"], "ggg"], ["요청마다 조회", ["회원 1번 (DB)", "없이도 가능", "세션 1번 (Redis)"], "ngn"],
    ["하나만 골라 끊기", ["어려움", "어려움 (차단 목록 필요)", "바로 가능"], "rrg"], ["어울리는 곳", ["지금 규모", "API, 여러 클라이언트", "규모가 큰 SSR"], "nnn"]];
  rows.forEach(([name], r) => rise(put(P, "t", [120, 500 + r * 94], name), b, 10));
  heads.forEach((head, c) => {
    const x = 460 + c * 455;
    rise(put(P, "t key", [x + 28, 424], head), cues[c], 10);
    rows.forEach(([, cells, tone], r) => {
      const el = card(P, [x, 482 + r * 94, 430, 80], `<span class="${{ g: "key", r: "red", n: "" }[tone[c]]}" style="font-weight:700">${cells[c]}</span>`, "row");
      rise(el, cues[c] + 0.2 + r * 0.35, 14);
      if (r === 3) swapClass(el, "on", c ? e + 1.2 + (2 - c) * 1.4 : Infinity);
    });
  });
});

/* vertical-word-roll-blur-cycle: 답한 범위가 굴러 바뀐다 */
answer("outro", (P, [a, b]) => {
  put(P, "", [120, 128], "평가 질문 20개,", "h1");
  wordRoll(put(P, "wordroll", [120, 250, 490, 363]), ["기능", "구조", "원리", "다음 단계"], [a + 0.2, a + 1.1, a + 2], 121);
  put(P, "", [622, 371], "까지 답했습니다", "h1");
  ["기능 확인 7개", "구조 설계 4개", "핵심 개념 4개", "확장과 심화 5개"].forEach((text, k) =>
    rise(put(P, "fact", [120 + (k % 2) * 600, 570 + Math.floor(k / 2) * 84], `<span class="tick">${TICK}</span>${text}`), a + 2.4 + k * 0.2, 20));
  rise(put(P, "check", [120, 770], "github.com/newids/codyssey-b6-3"), b, 20);
});
