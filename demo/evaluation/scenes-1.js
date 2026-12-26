/* 소개, 항목 1. 화면 이미지는 실제 앱을 캡처한 것이다(capture.mjs). */
"use strict";

/* typewriter-moves: 말로 → 코드로 고쳐 쓴다 */
answer("intro", (P, [a, b]) => {
  put(P, "", [120, 190], "평가 질문 20개,", "h1");
  retype(put(P, "", [120, 311], "", "h1"), a + 0.2, "말로 답하기", "코드로 답하기");
  ["기능 확인", "구조 설계", "핵심 개념", "확장과 심화"].forEach((name, k) => {
    const count = QUESTIONS.filter((q) => q.id[0] === String(k + 1)).length;
    place(card(P, [120 + k * 430, 560, 390, 230], `<div class="t" style="padding:36px 36px 0"><span class="key">항목 ${k + 1}</span><small style="font-size:34px;color:var(--ink);font-weight:700">${name}</small><small>질문 ${count}개</small></div>`), b + k * 0.2);
  });
});

/* element-body-moves: 결과 화면을 한 장씩 들어 보이고, 안내 문구만 크게 떼어 낸다 */
answer("1-1", (P, c) => {
  [["login-failed", [340, 149], "/login", "r", "401", "아이디는 그대로 유지"], ["welcome", [170, 103], "/memos", "g", "303", "→ /memos로 이동"],
    ["logout", [170, 97], "/", "g", "303", "→ 홈으로 이동"]].forEach(([name, [fx, fy], url, cls, code, text], k) => {
    const x = 120 + k * 570;
    place(shot(P, [x, 226, 540, 416], name, [150, 76, 0.67], url).win, c[k]);
    rise(shot(P, [x, 668, 540, 86], name, [fx - 4, fy, 1.62]).win, c[k] + 0.6, -30);
    rise(put(P, `tag ${cls}`, [x + 8, 790], `<b>${code}</b>${text}`), c[k] + 0.9, 16);
  });
});

answer("1-2", (P, [a, b, d]) => {
  const page = shot(P, [120, 226, 900, 620], "login-needed", [152, 70, 1.125], "/login?next=/memos/1");
  const node = (y, title, sub, at, cls = "") => rise(card(P, [1110, y, 690, 96], `<span>${title}</span><span class="mute m" style="margin-left:auto;font-size:25px">${sub}</span>`, `row ${cls}`), at, 16);
  node(226, "메모를 연다", "GET /memos/1", a);
  arrow(P, [1455, 328, 1455, 352], a + 0.7, "var(--key)", 0.3);
  node(358, "로그인 관문에서 막힘", "303", a + 0.9, "bad");
  arrow(P, [1455, 460, 1455, 484], a + 1.6, "var(--key)", 0.3);
  node(490, "로그인 화면", "?next=/memos/1", a + 1.8);
  place(page.win, a + 1.8);
  const [x, y] = page.at(166, 92);
  pop(put(P, "frame", [x, y, 868, 72]), b + 0.4);
  arrow(P, [1455, 592, 1455, 616], d + 0.3, "var(--key)", 0.3);
  node(622, "로그인 성공", "303", d + 0.5);
  arrow(P, [1455, 724, 1455, 748], d + 1.1, "var(--key)", 0.3);
  node(754, "열려던 메모로 돌아감", "/memos/1", d + 1.3, "good");
});

/* glass-pill-dictation-typing: 주소 입력줄 */
answer("1-3", (P, [a, b, d]) => {
  const { sun } = glassPill(P, [340, 224, 1240, 132], "localhost:8000/memos/1", a);
  sun.style.zIndex = "-1";
  const gate = term(P, [120, 410, 1680, 100], 'router = APIRouter(prefix="/memos", tags=["memos"], <span class="hl">dependencies=[Depends(require_login)]</span>)');
  rise(gate, b); lit(gate, b + 1);
  [["GET", ["/memos", "/memos/new", "/memos/1", "/memos/1/edit", "/shares", "/members", "/members/1"]],
    ["POST", ["/memos", "/memos/1/edit", "/memos/1/delete", "/memos/1/shares", "/shares/1/accept"]]].forEach(([method, urls], row) => {
    const y = 556 + row * 168;
    rise(put(P, "t m", [120, y + 46], method), d, 0);
    urls.forEach((url, k) => {
      const n = row * 7 + k;
      const chip = card(P, [236 + k * 226, y, 210, 124], `${url}<b>303</b>`, "url");
      rise(chip, d + 0.06 * n, 16);
      swapClass(chip, "good", d + 1.2 + n * 0.1);
      const code = chip.querySelector("b");
      onFrame((t) => { code.style.opacity = String(ramp(t, d + 1.2 + n * 0.1, 0.15)); });
    });
  });
});

answer("1-4", (P, [a, b, d]) => {
  [["home-out", "로그인 전", a, 160], ["home-in", "로그인 후", b, 160]].forEach(([name, label, at, cx], k) => {
    const x = 120 + k * 855;
    rise(put(P, "t", [x + 4, 214], label), at, 12);
    place(shot(P, [x, 272, 825, 118], name, [645, 0, 1.82]).win, at + 0.2);
    rise(shot(P, [x, 420, 825, 384], name, [cx, 118, 1.055]).win, d + k * 0.3);
  });
  rise(put(P, "tag", [120, 826], '<span class="m key">base.html</span>{% if current_user %} 조건으로 메뉴를 나눔'), b + 1.6, 12);
});

/* graze-face-tour: 회원 상세 화면을 낮게 훑는다 */
answer("1-5", (P, [a, b, d]) => {
  [["User", "회원"], ["Memo", "메모"], ["Share", "공유 요청"]].forEach(([en, ko], k) =>
    place(card(P, [120 + k * 570, 222, 540, 112], `<b>${en}</b><span style="margin-left:24px">${ko}</span>`, "row"), a + k * 0.45));
  const view = put(P, "card tour", [120, 372, 1680, 508]);
  graze(view, "member", [[640, 8, 230, 46, "#fff"], [866, 8, 226, 46, "#fff"], [169, 104, 760, 152], [169, 288, 340, 38], [169, 332, 760, 120], [169, 462, 760, 122]],
    [[640, 130], [540, 430]], b, d - b);
  move(view, b - 0.1, 0.3, { o: [0, 1] }, "lin"); hide(view, d - 0.1, 0.3);
  const top = shot(P, [120, 372, 825, 508], "detail", [162, 96, 1.045]), low = shot(P, [975, 372, 825, 508], "detail-shares", [162, 382, 1.045]);
  rise(top.win, d + 0.25); rise(low.win, d + 0.6);
  const mark = (view, x1, y1, x2, y2, at) => { const [x, y] = view.at(x1, y1), [r, s] = view.at(x2, y2); pop(put(P, "frame", [x, y, r - x, s - y]), at); };
  mark(top, 188, 174, 446, 207, d + 1.3); mark(low, 165, 526, 935, 664, d + 2);
});

answer("1-6", (P, [a, b, d, e]) => {
  const before = shot(P, [120, 226, 800, 270], "pending", [160, 292, 1.02], "/shares?box=received");
  const after = shot(P, [980, 226, 820, 520], "accepted", [160, 92, 1.045], "/shares?box=received");
  rise(before.win, a);
  const CLICK = a + 2;
  const [bx, by] = before.at(829, 361);
  const ring = put(P, "ring", [bx - 45, by - 45]);
  move(ring, CLICK, 0.05, { o: [0, 1] }, "lin"); move(ring, CLICK, 0.5, { s: [0.3, 1.3] }); hide(ring, CLICK + 0.2);
  const cur = put(P, "cur", [bx - 6, by - 4], '<svg viewBox="0 0 24 24"><path d="M3 2l7 19 3-8 8-3z"/></svg>');
  move(cur, a + 0.8, 0.2, { o: [0, 1] }, "lin"); move(cur, a + 0.8, 1, { x: [-260, 0], y: [130, 0] }, "io"); hide(cur, CLICK + 0.8, 0.2);
  place(after.win, CLICK + 0.4);
  const mark = (x1, y1, x2, y2, at) => {
    const [x, y] = after.at(x1, y1), [r, s] = after.at(x2, y2);
    pop(put(P, "frame", [x, y, r - x, s - y]), at);
  };
  mark(166, 101, 934, 156, b); mark(181, 377, 248, 416, b + 0.7); mark(366, 407, 488, 441, b + 1.4);
  const gate = card(P, [120, 536, 800, 210], '<div class="t">같은 메모를 앨리스가 열면<small class="m">GET /memos/3</small></div>', "pad");
  rise(gate, d);
  const slot = put(P, "slot code", [600, 580, 300, 130]);
  setStyle(slot, { fontSize: "120px", lineHeight: "130px" });
  relayWord(slot, "403", d + 0.1, d + 1.5); relayWord(slot, "200", d + 1.5, Infinity);
  const digits = slot.children;
  digits[0].style.color = "var(--red)"; digits[1].style.color = "var(--ok)";
  [["거절", "PENDING", "대기중", "REJECTED", "거절됨"], ["요청 취소", "PENDING", "대기중", "OFF", "취소됨"], ["공유 해제", "ACCEPTED", "수락됨", "OFF", "해제됨"]].forEach(([act, c1, s1, c2, s2], k) => {
    const x = 120 + k * 570, at = e + k * 0.4;
    rise(put(P, "t", [x, 800], act), at, 12);
    rise(pill(P, c1, [x + 150, 790, 140, 60], s1), at, 12);
    arrow(P, [x + 304, 820, x + 346, 820], at + 0.2);
    rise(pill(P, c2, [x + 360, 790, 140, 60], s2), at + 0.3, 12);
  });
});

answer("1-7", (P, [a, b, d]) => {
  const lines = ["$ python3 -m venv .venv && source .venv/bin/activate", "$ pip install -r requirements.txt", '$ export SECRET_KEY="…"', "$ uvicorn app.main:app --reload --port 8000"];
  const box = term(P, [120, 226, 1010, 390], `<span></span><span class="out"><i>INFO:  Uvicorn running on http://127.0.0.1:8000</i>\n<i>INFO:  Database ready: sqlite:////…/database.db</i>\n<span class="hl">INFO:  Demo data seeded: accounts=['alice', 'bob']</span></span>`);
  const [typed, out] = box.children, script = `${lines.join("\n")}\n\n`;
  rise(box, a, 20);
  onFrame((t) => { typed.textContent = script.slice(0, Math.round(script.length * ramp(t, a + 0.3, 2.2))); out.style.opacity = t > a + 2.8 ? "1" : "0"; });
  lit(box, b);
  [["alice", "alice1234", "앨리스"], ["bob", "bob12345", "밥"]].forEach(([id, pw, name], k) =>
    place(card(P, [1170, 226 + k * 205, 630, 185], `<div class="t">${name}<small class="m">아이디 ${id}<br>비밀번호 ${pw}</small></div>`, "pad"), b + 0.2 + k * 0.4));
  [["공개", "/  /login  /signup  POST /logout  /static/*", ""], ["보호", "/memos/**  /shares/**  /members/**", "on"]].forEach(([name, paths, cls], k) =>
    rise(card(P, [120 + k * 855, 660, 825, 200], `<div class="t">${name} 경로<small class="m" style="margin-top:14px">${paths.replaceAll("  ", "&nbsp;&nbsp;&nbsp;")}</small><small>${k ? "로그인하지 않으면 303 → /login?next=원래주소" : "누구나 열 수 있음"}</small></div>`, `pad ${cls}`), d + k * 0.5));
});
