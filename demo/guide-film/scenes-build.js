/* 여는 장면 ~ 4단계: 만드는 과정 */
"use strict";

/* 여는 장면: 메모가 밥에게서 앨리스에게 건너간다 */
{
  put(0, "", [120, 150], "메모 앱에<br>로그인과 공유를 더하기", "h1");
  rise(put(0, "sub", [124, 420], "과제 수행 가이드 0~7단계, 과정과 결과"), 0.5);
  const [line] = wires(0, ["M420 760H1500"]);
  line.style.stroke = "var(--line)";
  draw(line, 0.5, 0.9);
  pop(put(0, "who", [220, 670], "<span>밥</span>보낸 사람"), 0.3);
  pop(put(0, "who", [1500, 670], "<span>앨</span>받은 사람"), 0.5);
  const memo = put(0, "card memo", [440, 670, 400, 170], "<b>제주 여행 계획</b><p>여행 계획 같이 봐줘!</p>");
  pop(memo, 0.9);
  move(memo, 1.7, 1.1, { x: [0, 640] }, "io");
  move(memo, 1.7, 0.55, { r: [0, 3] }, "io");
  move(memo, 2.25, 0.55, { r: [3, 0] }, "io");
  const wait = put(0, "pill PENDING", [860, 590, 170, 62], "대기중");
  const done = put(0, "pill ACCEPTED", [1200, 590, 170, 62], "수락됨");
  pop(wait, 1.3); hide(wait, 2.5); pop(done, 2.9);
}

/* 0단계: 상태도 */
{
  const T = STARTS[1];
  heading(1, "코드보다 상태도를 먼저 그린다", "공유 요청(Share) 하나가 거칠 수 있는 상태는 다섯 가지");
  const w = wires(1, ["M450 560H560", "M780 560H840Q870 560 870 530V400Q870 370 900 370H1080", "M780 560H1080",
    "M780 560H840Q870 560 870 590V720Q870 750 900 750H1080", "M1300 370H1600"]);
  rise(put(1, "card memo", [120, 480, 330, 160], "<b>공유 요청</b><p>작성자가 보냄</p>"), T + 0.4);
  draw(w[0], T + 1);
  pop(put(1, "pill PENDING", [560, 510, 220, 100], "대기중"), T + 1.4);
  const branch = (n, y, cls, name, act, who, at) => {
    draw(w[n], at, 0.7);
    rise(put(1, "lab", [890, y - 50, 180], act), at + 0.3, 12);
    rise(put(1, "lab s", [890, y + 8, 180], who), at + 0.3, -12);
    pop(put(1, `pill ${cls}`, [1080, y - 50, 220, 100], name), at + 0.55);
  };
  branch(1, 370, "ACCEPTED", "수락됨", "수락", "받은 사람", T + 2.2);
  branch(2, 560, "REJECTED", "거절됨", "거절", "받은 사람", T + 3.3);
  branch(3, 750, "OFF", "취소됨", "요청 취소", "보낸 사람", T + 4.4);
  draw(w[4], T + 5.5, 0.7);
  rise(put(1, "lab", [1310, 320, 280], "공유 해제"), T + 5.8, 12);
  rise(put(1, "lab s", [1310, 378, 280], "보낸 사람"), T + 5.8, -12);
  pop(put(1, "pill OFF", [1600, 320, 200, 100], "해제됨"), T + 6.05);
}

/* 1단계: 환경 */
{
  const T = STARTS[2];
  heading(2, "가상환경에 패키지 7개를 설치한다", "버전은 requirements.txt에 고정");
  const term = put(2, "term", [120, 290, 860, 500]);
  const script = "$ python3 -m venv .venv\n$ source .venv/bin/activate\n$ pip install fastapi uvicorn sqlalchemy jinja2 python-multipart itsdangerous bcrypt\n$ pip freeze | grep … > requirements.txt";
  onFrame((t) => { term.textContent = script.slice(0, Math.round(script.length * clamp((t - T - 0.3) / 2.4))); });
  [["fastapi", "0.165.0"], ["uvicorn", "0.54.0"], ["sqlalchemy", "2.1.9"], ["jinja2", "3.1.6"], ["python-multipart", "0.0.34"],
    ["itsdangerous", "2.2.0"], ["bcrypt", "5.0.0"]].forEach(([n, v], k) =>
    move(put(2, "pkg", [1080, 290 + k * 73, 720], `${n}<span>${v}</span>`), T + 2 + k * 0.16, 0.6, { o: [0, 1], x: [-120, 0] }));
  checkBar(2, 120, 846, T + 3.7, "requirements.txt 패키지 7개");
}

/* 2단계: 모델과 연관관계, cascade */
{
  const T = STARTS[3];
  heading(3, "모델 3개를 양방향으로 연결한다", "back_populates로 양쪽이 서로를 알고, 부모를 지우면 자식도 지워진다");
  const table = (x, y, w, h, name, fields, at) =>
    rise(put(3, "card table", [x, y, w, h], `<h3>${name}</h3>${fields.map((f) => `<p>${f}</p>`).join("")}`), at);
  table(120, 290, 390, 510, "User 회원", ["username", "display_name", "password_hash"], T + 0.4);
  table(790, 290, 350, 330, "Memo 메모", ["author_id", "title"], T + 0.7);
  table(1420, 290, 380, 510, "Share 공유", ["memo_id", "sender_id", "receiver_id", "status", "responded_at"], T + 1);
  const w = wires(3, ["M510 420H790", "M1140 420H1420", "M510 695H1420", "M510 770H1420"]);
  const link = (n, x, y, width, text, at) => {
    draw(w[n], at, 0.7);
    rise(put(3, "lab m", [x, y - 46, width], text), at + 0.35, 12);
  };
  link(0, 510, 420, 280, "memos ↔ author", T + 1.9);
  link(1, 1140, 420, 280, "shares ↔ memo", T + 2.5);
  link(2, 510, 695, 910, "sent_shares ↔ sender", T + 3.1);
  link(3, 510, 770, 910, "received_shares ↔ receiver", T + 3.7);
  const memo = put(3, "rec", [815, 540, 300], "메모 1");
  const share = put(3, "rec", [1445, 718, 330], "메모 1의 공유");
  pop(memo, T + 4.7); pop(share, T + 4.9);
  const cut = (el, at) => {
    onFrame((t) => { const on = t >= at; el.style.background = on ? "var(--redT)" : ""; el.style.color = on ? "var(--red)" : ""; });
    move(el, at + 0.45, 0.4, { o: [1, 0], s: [1, 0.6] }, "io");
  };
  cut(memo, T + 6); cut(share, T + 6.6);
  onFrame((t) => { w[1].style.stroke = t > T + 6.2 && t < T + 7.5 ? "var(--red)" : ""; });
  const note = put(3, "lab", [1140, 446, 280], "함께 삭제");
  note.style.color = "var(--red)";
  rise(note, T + 6.3, 12);
  checkBar(3, 120, 846, T + 7.3, "관계 동기화 테스트 ok, cascade 테스트 ok");
}

/* 3단계: 로그인 관문 */
{
  const T = STARTS[4];
  heading(4, "로그인하지 않은 요청은 관문에서 돌려보낸다", "auth_check.sh로 확인한 실제 응답");
  const w = wires(4, ["M600 400H1480", "M600 680H1480"]);
  w.forEach((p) => { p.style.stroke = "var(--line)"; });
  put(4, "card", [120, 290, 480, 510]);
  put(4, "lab", [152, 316], "브라우저");
  const gate = put(4, "card node", [1010, 320, 300, 160], "로그인 관문<small>require_login</small>");
  const pw = put(4, "card node", [1010, 600, 300, 160], "비밀번호 확인<small>verify_password</small>");
  put(4, "card node", [1480, 320, 320, 160], "내 메모<small>/memos</small>");
  put(4, "card node", [1480, 600, 320, 160], "세션 저장<small>user_id = 1</small>");
  const result = (k, code, text, good, at) =>
    rise(put(4, `res ${good ? "g" : "r"}`, [152, 396 + k * 72], `<b>${code}</b>${text}`), at, 16);
  const packet = (y, text, at, pass) => {
    const el = put(4, "pill pk", [620, y - 34], text);
    const stop = 990 - 620 - el.offsetWidth;
    move(el, at, 0.2, { o: [0, 1] }, "lin");
    move(el, at + 0.3, 0.6, { x: [0, stop] }, "io");
    if (pass) { move(el, at + 1.3, 0.8, { x: [stop, 1460 - 620 - el.offsetWidth] }, "io"); hide(el, at + 2.2); return; }
    move(el, at + 1.3, 0.6, { x: [stop, 0] }, "io"); hide(el, at + 1.9);
  };
  packet(400, "GET /memos", T + 0.7, false);
  swapClass(gate, "no", T + 1.6, T + 2.7);
  result(0, 303, "→ /login?next=/memos", false, T + 2.5);
  packet(680, "wrong", T + 3.3, false);
  swapClass(pw, "no", T + 4.2, T + 5.3);
  result(1, 401, "비밀번호 틀림", false, T + 5.1);
  packet(680, "alice1234", T + 5.8, true);
  swapClass(pw, "yes", T + 6.7, T + 8.2);
  result(2, 303, "→ /memos, 로그인 성공", true, T + 8);
  const cookie = put(4, "pill ACCEPTED", [152, 706, 416, 66], "세션 쿠키 (서명됨)");
  move(cookie, T + 7.7, 0.2, { o: [0, 1] }, "lin");
  move(cookie, T + 7.7, 0.9, { x: [1280, 0], y: [72, 0] }, "io");
  packet(400, "GET /memos + 쿠키", T + 8.7, true);
  swapClass(gate, "yes", T + 9.6, T + 13);
  result(3, 200, "내 메모 열림", true, T + 10.8);
  checkBar(4, 120, 846, T + 11, "./scripts/auth_check.sh");
}

/* 4단계: 계층과 상태 전이 */
{
  const T = STARTS[5];
  heading(5, "아래 계층부터 쌓고, 상태는 한 곳에서만 바꾼다", "각 계층은 자기 일만 안다");
  const layers = [["repositories/", "DB 조회와 저장"], ["schemas/", "폼 검증, 화면 출력"], ["services/", "권한과 상태 규칙"],
    ["dependencies.py", "계층 조립"], ["routers/", "요청 받고 응답"]];
  const els = layers.map(([n, d], k) =>
    move(put(5, "card layer", [120, 750 - k * 112, 720, 98], `<b>${n}</b><span>${d}</span>`), T + 0.5 + k * 0.38, 0.55, { o: [0, 1], y: [-110, 0] }));
  onFrame((t) => { const on = t > T + 3; els[2].style.background = on ? "var(--keyT)" : ""; els[2].style.borderColor = on ? "var(--key)" : ""; });
  const [w] = wires(5, ["M840 575H960"]);
  draw(w, T + 3.1, 0.5);
  rise(put(5, "card", [960, 302, 840, 546]), T + 3.4);
  rise(put(5, "lab mono", [1000, 334], "ShareService.transition()"), T + 3.5);
  [["아는 작업인가", "아니면 404"], ["공유 요청이 있는가", "아니면 404"], ["그 작업을 할 수 있는 사람인가", "아니면 403"],
    ["지금 상태에서 가능한가", "아니면 409"]].forEach(([q, no], k) => {
    const at = T + 4.1 + k * 0.75;
    const row = put(5, "rule", [1000, 410 + k * 76, 760, 60], `<span class="tick">${TICK}</span>${q}<em>${no}</em>`);
    rise(row, at, 20);
    pop(row.querySelector(".tick"), at + 0.3);
  });
  const y = 738;
  pop(put(5, "pill PENDING", [1000, y, 200, 76], "대기중"), T + 7.3);
  const [arrow] = wires(5, [`M1230 ${y + 38}H1350M1330 ${y + 20}L1350 ${y + 38}L1330 ${y + 56}`]);
  draw(arrow, T + 7.7, 0.4);
  pop(put(5, "pill ACCEPTED", [1380, y, 200, 76], "수락됨"), T + 8.1);
}
