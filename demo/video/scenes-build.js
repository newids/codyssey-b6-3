/* 여는 장면 ~ 4단계: 만드는 과정 */
"use strict";

/* 여는 장면: 제목을 고쳐 쓰고, 메모가 밥에게서 앨리스에게 건너간다 */
{
  put(0, "", [120, 150], "메모 앱에", "h1");
  const T = retype(put(0, "", [120, 271], "", "h1"), 0.5, "기능을 더하기", "로그인과 공유를 더하기");
  rise(put(0, "sub", [124, 420], "과제 수행 가이드 0~7단계, 과정과 결과"), T);
  const [line] = wires(0, ["M420 760H1500"]);
  line.style.stroke = "var(--line)";
  draw(line, 0.5, 0.9);
  pop(put(0, "who", [220, 670], "<span>밥</span>보낸 사람"), 0.3);
  pop(put(0, "who", [1500, 670], "<span>앨</span>받은 사람"), 0.5);
  const memo = put(0, "card memo", [440, 670, 400, 170], "<b>제주 여행 계획</b><p>여행 계획 같이 봐줘!</p>");
  pop(memo, T - 0.5);
  const liftAt = (t) => ramp(t, T + 0.3, 0.33, "cubicOut") - ramp(t, T + 1.55, 0.27, "cubicIn");
  const slideAt = (t) => 640 * ramp(t, T + 0.45, 1.1, "io");
  onFrame((t) => { memo.style.transform += ` translate(${slideAt(t)}px,${-34 * liftAt(t)}px) scale(${1 + 0.06 * liftAt(t)})`; });
  withShadow(memo, liftAt, (t) => [slideAt(t), 0]);
  const wait = put(0, "pill PENDING", [860, 570, 170, 62], "대기중");
  const done = put(0, "pill ACCEPTED", [1195, 570, 170, 62], "수락됨");
  pop(wait, T); hide(wait, T + 1.1); pop(done, T + 1.85);
}

/* 0단계: 코드 쪽지를 뒤집으면 상태도가 나온다. 상태가 한꺼번에 나타나고, 화살표가 한꺼번에 이어진다 */
{
  const T = STARTS[1];
  heading(1, "코드보다 상태도를 먼저 그린다", "공유 요청(Share) 하나가 거칠 수 있는 상태는 다섯 가지");
  const flipAt = T + 1, popAt = T + 2.3, linkAt = popAt + 10 * F;
  const label = (x, y, act, who, k) => {
    rise(put(1, "lab", [x, y - 50, 230], act), linkAt + 0.3 + k * 0.08, 12);
    rise(put(1, "lab s", [x, y + 8, 230], who), linkAt + 0.3 + k * 0.08, -12);
  };
  pipes(1, ["M760 400V350Q760 320 730 320H340", "M760 700V750Q760 780 730 780H340", "M960 550H1190", "M1400 550H1590"], () => linkAt);
  label(420, 320, "거절", "받은 사람", 0);
  label(420, 780, "요청 취소", "보낸 사람", 1);
  label(960, 550, "수락", "받은 사람", 2);
  label(1380, 550, "공유 해제", "보낸 사람", 3);
  [["REJECTED", "거절됨", 120, 270, 220], ["OFF", "취소됨", 120, 730, 220], ["ACCEPTED", "수락됨", 1190, 500, 210], ["OFF", "해제됨", 1590, 500, 210]]
    .forEach(([cls, name, x, y, w]) => pop(put(1, `pill ${cls}`, [x, y, w, 100], name), popAt));
  const holder = put(1, "eye3d", [560, 400, 400, 300]);
  const card = put(holder, "flip", [0, 0, 400, 300],
    '<div class="front">def transition(\n  self, user,\n  share_id,\n  action_name):\n  action = …</div><div class="card back"><b>공유 요청</b><span class="pill PENDING">대기중</span></div>');
  const flash = put(1, "flash", [460, 250, 600, 600]);
  onFrame((t) => {
    card.style.transform = `rotateY(${180 * ramp(t, flipAt, 35 * F, "cubicOut")}deg)`;
    const edge = flipAt + 35 * F * 0.206; // 카드가 옆면(90도)이 되는 순간
    flash.style.opacity = String(ramp(t, edge - 2 * F, 2 * F) - ramp(t, edge, 5 * F));
  });
}

/* 1단계: 환경. 패키지가 아래에서 날아와 쌓이고 계수기가 같이 넘어간다 */
{
  const T = STARTS[2];
  heading(2, "가상환경에 패키지 7개를 설치한다", "버전은 requirements.txt에 고정");
  const term = put(2, "term", [120, 290, 860, 500]);
  const script = "$ python3 -m venv .venv\n$ source .venv/bin/activate\n$ pip install fastapi uvicorn sqlalchemy jinja2 python-multipart itsdangerous bcrypt\n$ pip freeze | grep … > requirements.txt";
  onFrame((t) => { term.textContent = script.slice(0, Math.round(script.length * clamp((t - T - 0.3) / 2.2))); });
  const packages = [["fastapi", "0.165.0"], ["uvicorn", "0.54.0"], ["sqlalchemy", "2.1.9"], ["jinja2", "3.1.6"], ["python-multipart", "0.0.34"],
    ["itsdangerous", "2.2.0"], ["bcrypt", "5.0.0"]];
  const FLY = 22 * F;
  const cues = packages.map((_, k) => T + 1.5 + k * 12 * F);
  const landings = cues.map((at) => at + FLY * 0.8);
  const stack = put(2, "", [1080, 290, 720, 502]);
  packages.forEach(([n, v], k) => {
    const el = put(stack, "abs pkg", [0, k * 73, 720], `<em>${n}</em><span>${v}</span>`);
    const mark = el.querySelector("em"), tilt = k % 2 ? -2 : 2;
    move(el, cues[k], 0.12, { o: [0, 1] }, "lin");
    move(el, cues[k], FLY, { y: [600, 0], r: [tilt, 0], s: [1.06, 1] }, "land");
    onFrame((t) => { mark.style.backgroundSize = `${100 * ramp(t, cues[k] + FLY + 3 * F, 7 * F, "cubicOut")}% 100%`; });
  });
  pressOn(stack, landings);
  const glaze = put(put(stack, "abs glazebox", [0, 0, 720, 502]), "glaze", [0, -100, 160, 720]);
  onFrame((t) => { glaze.style.transform = `translateX(${mix(-300, 900, ramp(t, T + 4.7, 0.7, "smooth"))}px) rotate(14deg)`; });
  const counter = put(2, "counter", [1500, 104], '<div class="roll"></div><span>개 설치</span>');
  pop(counter, T + 1.2);
  digitRoll(counter.firstChild, landings);
  checkBar(2, 120, 846, T + 4.8, "requirements.txt 패키지 7개");
}

/* 2단계: 모델과 연관관계, cascade */
{
  const T = STARTS[3];
  heading(3, "모델 3개를 양방향으로 연결한다", "back_populates로 양쪽이 서로를 알고, 부모를 지우면 자식도 지워진다");
  // 비스듬한 책상 위에서 모델을 하나씩 들어 보인 뒤, 책상을 바로 세우고 관계를 잇는다
  const desk = put(put(3, "eye3d wide", [0, 0, 1920, 1080]), "desk", [0, 0, 1920, 1080], '<div class="dots"></div>');
  const LEVEL = T + 3.9;
  onFrame((t) => {
    const flat = ramp(t, LEVEL, 0.9, "smooth");
    desk.style.transform = flat === 1 ? "none" : `rotateX(${mix(26, 0, flat)}deg)`;
    desk.firstChild.style.opacity = String(1 - flat);
  });
  const table = (x, y, w, h, name, fields, at) => {
    const el = put(desk, "abs card table", [x, y, w, h], `<h3>${name}</h3>${fields.map((f) => `<p>${f}</p>`).join("")}`);
    const HOLD = 14 * F;
    withShadow(el, (t) => liftPulse(t, at, HOLD).lift);
    onFrame((t) => {
      const { lift, scale } = liftPulse(t, at, HOLD);
      el.style.transform = lift || scale !== 1 ? `translateZ(${96 * lift}px) scale(${scale})` : "none";
      el.style.borderColor = lift > 0.3 ? "var(--key)" : "";
    });
  };
  table(120, 290, 390, 510, "User 회원", ["username", "display_name", "password_hash"], T + 0.7);
  table(790, 290, 350, 330, "Memo 메모", ["author_id", "title"], T + 1.75);
  table(1420, 290, 380, 510, "Share 공유", ["memo_id", "sender_id", "receiver_id", "status", "responded_at"], T + 2.8);
  const w = wires(3, ["M510 420H790", "M1140 420H1420", "M510 695H1420", "M510 770H1420"]);
  const link = (n, x, y, width, text, at) => {
    draw(w[n], at, 0.7);
    rise(put(3, "lab m", [x, y - 46, width], text), at + 0.35, 12);
  };
  link(0, 510, 420, 280, "memos ↔ author", T + 4.8);
  link(1, 1140, 420, 280, "shares ↔ memo", T + 5.3);
  link(2, 510, 695, 910, "sent_shares ↔ sender", T + 5.8);
  link(3, 510, 770, 910, "received_shares ↔ receiver", T + 6.3);
  const memo = put(3, "rec", [815, 540, 300], "메모 1");
  const share = put(3, "rec", [1445, 718, 330], "메모 1의 공유");
  pop(memo, T + 7.2); pop(share, T + 7.4);
  const cut = (el, at) => {
    onFrame((t) => { const on = t >= at; el.style.background = on ? "var(--redT)" : ""; el.style.color = on ? "var(--red)" : ""; });
    move(el, at + 0.45, 0.4, { o: [1, 0], s: [1, 0.6] }, "io");
  };
  cut(memo, T + 8.4); cut(share, T + 9);
  onFrame((t) => { w[1].style.stroke = t > T + 8.6 && t < T + 9.9 ? "var(--red)" : ""; });
  const note = put(3, "lab", [1140, 446, 280], "함께 삭제");
  note.style.color = "var(--red)";
  rise(note, T + 8.7, 12);
  checkBar(3, 120, 846, T + 9.7, "관계 동기화 테스트 ok, cascade 테스트 ok");
}

/* 3단계: 로그인 관문 */
{
  const T = STARTS[4] + 2.4; // 앞 2.4초는 주소 입력
  heading(4, "로그인하지 않은 요청은 관문에서 돌려보낸다", "auth_check.sh로 확인한 실제 응답");
  const stage = put(4, "", [0, 0, 1920, 1080]);
  move(stage, T + 0.3, 0.4, { o: [0, 1] }, "lin");
  // 유리 입력줄에 주소를 넣으면 그대로 줄어들어 첫 요청(GET /memos)이 된다
  const { pill, sun } = glassPill(4, [340, 474, 1240, 132], "127.0.0.1:8000/memos", STARTS[4] + 0.3);
  const ask = put(4, "sub", [340, 640, 1240], "로그인하지 않은 채 메모 주소를 연다");
  ask.style.textAlign = "center";
  rise(ask, STARTS[4] + 0.6, 20); hide(ask, T, 0.2);
  move(pill, T + 0.1, 0.6, { x: [0, -240], y: [0, -140], s: [1, 0.2] }, "io"); hide(pill, T + 0.5, 0.2);
  onFrame((t) => { sun.style.opacity = String(Number(sun.style.opacity) * (1 - ramp(t, T, 0.4))); });
  const w = wires(stage, ["M600 400H1480", "M600 680H1480"]);
  w.forEach((p) => { p.style.stroke = "var(--line)"; });
  put(stage, "abs card", [120, 290, 480, 510]);
  put(stage, "abs lab", [152, 316], "브라우저");
  const gate = put(stage, "abs card node", [1010, 320, 300, 160], "로그인 관문<small>require_login</small>");
  const pw = put(stage, "abs card node", [1010, 600, 300, 160], "비밀번호 확인<small>verify_password</small>");
  put(stage, "abs card node", [1480, 320, 320, 160], "내 메모<small>/memos</small>");
  put(stage, "abs card node", [1480, 600, 320, 160], "세션 저장<small>user_id = 1</small>");
  const result = (k, code, text, good, at) =>
    rise(put(stage, `abs res ${good ? "g" : "r"}`, [152, 396 + k * 72], `<b>${code}</b>${text}`), at, 16);
  const packet = (y, text, at, pass) => {
    const el = put(stage, "abs pill pk", [620, y - 34], text);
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
  const cookie = put(stage, "abs pill ACCEPTED", [152, 706, 416, 66], "세션 쿠키 (서명됨)");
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
  const stack = put(5, "", [0, 0, 1920, 1080]);
  pressOn(stack, layers.map((_, k) => T + 0.5 + k * 0.38 + 0.2), 8);
  const els = layers.map(([n, d], k) =>
    move(put(stack, "abs card layer", [120, 750 - k * 112, 720, 98], `<b>${n}</b><span>${d}</span>`), T + 0.5 + k * 0.38, 0.55, { o: [0, 1], y: [-110, 0] }));
  onFrame((t) => { const on = t > T + 3; els[2].style.background = on ? "var(--keyT)" : ""; els[2].style.borderColor = on ? "var(--key)" : ""; });
  const [w] = wires(5, ["M840 575H960"]);
  draw(w, T + 3.1, 0.5);
  rise(put(5, "card", [960, 302, 840, 546]), T + 3.4);
  rise(put(5, "lab mono", [1000, 334], "ShareService.transition()"), T + 3.5);
  [["아는 작업인가", "아니면 404"], ["공유 요청이 있는가", "아니면 404"], ["그 작업을 할 수 있는 사람인가", "아니면 403"],
    ["지금 상태에서 가능한가", "아니면 303 + 안내"]].forEach(([q, no], k) => {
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
