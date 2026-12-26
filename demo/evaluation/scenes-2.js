/* 항목 2. 구조 설계 */
"use strict";

answer("2-1", (P, [a, b, d, e]) => {
  const rows = [["auth/", "세션, 비밀번호, 로그인 관문", "메모와 공유 규칙"], ["routers/", "요청을 받아 서비스를 부르고 응답", "SQL, 업무 규칙"], ["services/", "권한 검사와 상태 규칙", "HTTP 요청, SQL"],
    ["repositories/", "조회와 저장", "HTTP 요청, 상태 전이 규칙"], ["models/", "테이블, 관계, 삭제 정책", "쓰이는 방식"], ["templates/", "화면 출력", "업무 규칙"]];
  rise(put(P, "head", [150, 216], "폴더"), a, 0); rise(put(P, "head", [480, 216], "맡은 일"), a, 0); rise(put(P, "head key", [1150, 216], "몰라도 되는 것"), b, 0);
  rows.forEach(([name, job, not], k) => {
    const y = 262 + k * 104;
    const row = card(P, [120, y, 1680, 90], "", "row");
    rise(row, a + 0.1 + k * 0.18, 20);
    const inner = (x, html, at, cls = "") => rise(put(P, `t ${cls}`, [x, y + 22], html), at, 12);
    inner(150, `<span class="m" style="font-size:30px">${name}</span>`, a + 0.1 + k * 0.18);
    inner(480, job, a + 0.2 + k * 0.18);
    inner(1150, not, b + 0.3 + k * 0.15, "key");
    const cue = { "routers/": 0, "services/": 1.1, "repositories/": 2.2 }[name];
    if (cue !== undefined) swapClass(row, "on", d + cue, name === "services/" ? Infinity : e);
    if (name === "services/") pop(pill(P, "ACCEPTED", [1520, y + 15, 256, 60], "단위 테스트 ok"), e + 0.5);
  });
});

/* integration-hub-map: 관계 네 쌍을 빛이 흐르는 관으로 잇는다 */
answer("2-2", (P, [a, b, d, e]) => {
  const node = (x, name, sub, at) => place(card(P, [x, 224, 360, 150], `${name}<small>${sub}</small>`, "mid"), at);
  node(120, "User 회원", "id", a); node(780, "Memo 메모", "author_id (FK)", a + 0.4); node(1440, "Share 공유", "status, message", b);
  const many = (x, at) => {
    lineOf(P, `M${x} 299H${x + 292}`, at);
    rise(put(P, "lab", [x + 6, 246, 40], "1"), at + 0.3, 0); rise(put(P, "lab", [x + 246, 246, 40], "N"), at + 0.3, 0);
  };
  many(484, a + 1); many(1144, b + 0.8);
  const pairs = [["User.memos", "Memo.author"], ["Memo.shares", "Share.memo"], ["User.sent_shares", "Share.sender"], ["User.received_shares", "Share.receiver"]];
  const y = (k) => 420 + k * 92;
  pairs.forEach(([left, right], k) => {
    pop(card(P, [120, y(k), 460, 76], left, "mid m"), d + k * 0.12);
    pop(card(P, [1340, y(k), 460, 76], right, "mid m"), d + k * 0.12);
  });
  pipes(P, pairs.map((_, k) => `M584 ${y(k) + 38}H1336`), () => d + 0.8);
  pairs.forEach((_, k) => pop(put(P, "tick", [940, y(k) + 18], TICK), e + 0.3 + k * 0.25));
  const bar = put(P, "check", [120, 800], `<span class="tick">${TICK}</span><b>확인</b>test_bidirectional_relationships_are_in_sync`);
  pop(bar, e + 1.4);
});

answer("2-3", (P, [a, b, d, e]) => {
  const rows = [["수락", "받은 사람", "PENDING", "대기중", "ACCEPTED", "수락됨"], ["거절", "받은 사람", "PENDING", "대기중", "REJECTED", "거절됨"],
    ["요청 취소", "보낸 사람", "PENDING", "대기중", "OFF", "취소됨"], ["공유 해제", "보낸 사람", "ACCEPTED", "수락됨", "OFF", "해제됨"]];
  const table = card(P, [120, 224, 1000, 400], "");
  rise(table, a);
  rise(put(P, "t m key", [152, 244], "TRANSITIONS"), a + 0.1, 0);
  rows.forEach(([act, who, c1, s1, c2, s2], k) => {
    const y = 310 + k * 74, at = a + 0.5 + k * 0.3;
    rise(put(P, "t", [152, y + 6], act), at, 12); rise(put(P, "t mute", [340, y + 6], who), at, 12);
    rise(pill(P, c1, [580, y, 180, 58], s1), at, 12); arrow(P, [776, y + 29, 834, y + 29], at + 0.2); rise(pill(P, c2, [850, y, 180, 58], s2), at + 0.2, 12);
  });
  [["라우터에 두면", "경로마다 같은 규칙이 반복된다"], ["저장소에 두면", "DB 접근과 업무 규칙이 섞인다"]].forEach(([t, s], k) =>
    rise(card(P, [1170, 224 + k * 208, 630, 192], `<div class="t"><span class="red">${t}</span><small>${s}</small></div>`, "pad"), b + 0.2 + k * 1.6));
  [["화면 버튼", "available_actions()", 120], ["서버 검사", "transition()", 635]].forEach(([t, s, x], k) => {
    arrow(P, [x + 242, 630, x + 242, 684], d + k * 0.5); rise(card(P, [x, 692, 485, 150], `${t}<small>${s}</small>`, "mid on"), d + 0.3 + k * 0.5);
  });
  const sql = term(P, [1170, 652, 630, 210], 'UPDATE shares\nSET status=?, responded_at=?\nWHERE id=? <span class="hl">AND status=?</span>');
  rise(sql, e); lit(sql, e + 1);
});

/* word-relay-filmstrip: 규칙이 바뀔 때만 필름이 한 칸 넘어간다 */
answer("2-4", (P, [a, b, d, e]) => {
  const rules = [["app/models/user.py", 'memos = relationship(\n  back_populates="author",\n  ', "User → Memo", "작성자 없는 메모는 남기지 않는다"],
    ["app/models/user.py", 'sent_shares, received_shares\n  = relationship(…,\n  ', "User → Share", "상대가 없는 요청은 처리할 수 없다"],
    ["app/models/memo.py", 'shares = relationship(\n  back_populates="memo",\n  ', "Memo → Share", "메모가 없으면 볼 권한도 의미가 없다"]];
  const cuts = [b, d], H = 280, PITCH = 354, TOP = 72;
  const strip = put(P, "strip", [120, 206, 880, 424]);
  const cards = rules.map(([file, code], k) => put(strip, `abs film-card ${k % 2 ? "odd" : ""}`, [0, 0, 880, H], `<b class="m">${file}</b><pre>${code}<mark>cascade="all, delete-orphan"</mark></pre>`));
  const posAt = (t) => cuts.reduce((n, at) => n + ramp(t, at - 6 * F, 18 * F, "io"), 0);
  move(strip, a, 0.4, { o: [0, 1] }, "lin");
  onFrame((t) => {
    const p = posAt(t);
    cards.forEach((el, k) => {
      const far = Math.min(1, Math.abs(k - p));
      setStyle(el, { transform: `translateY(${TOP + (k - p) * PITCH}px) scale(${1 - 0.06 * far})`, opacity: String(1 - 0.6 * far), filter: `blur(${3 * far}px)` });
    });
  });
  lineOf(P, "M1016 418H1084", a + 0.4);
  const slot = put(P, "slot", [1120, 330, 680, 110]), why = put(P, "slot", [1120, 454, 680, 56]);
  setStyle(slot, { fontSize: "82px", lineHeight: "110px", fontWeight: "800", letterSpacing: "-.03em", color: "var(--key)" });
  setStyle(why, { fontSize: "34px", lineHeight: "56px", fontWeight: "600" });
  rules.forEach(([, , pair, reason], k) => { const from = k ? cuts[k - 1] : a + 0.2, to = cuts[k] ?? Infinity; relayWord(slot, pair, from, to); relayWord(why, reason, from, to); });
  [["ORM을 거친 삭제", 'cascade="all, delete-orphan"', 0], ["DB에서 바로 지우는 삭제", 'ondelete="CASCADE" + PRAGMA foreign_keys=ON', 0.6]].forEach(([t, s, wait], k) =>
    place(card(P, [120 + k * 855, 676, 825, 170], `<div class="t">${t}<small class="m">${s}</small></div>`, `pad ${k ? "on" : ""}`), e + wait));
});
