/* 5단계 ~ 맺음: 실행 결과. 화면 이미지는 실제 앱을 캡처한 것이다(capture.mjs). */
"use strict";
const SHOT_W = 1100; // 캡처할 때의 화면 너비(px)

/** 브라우저 창. view(at, x, y, zoom) 로 캡처 안의 한 지점을 확대한다. */
function browser(i, x, y, w, h) {
  const win = put(i, "card win", [x, y, w, h + 64], '<div class="bar"><span></span></div>');
  const port = put(win, "abs port", [0, 60, w, h]);
  const base = w / SHOT_W;
  const url = win.querySelector("span");
  const urls = [];
  onFrame((t) => { url.textContent = urls.findLast((u) => t >= u.at)?.text ?? urls[0].text; });
  return {
    win, port,
    show(name, at, text) {
      const img = document.createElement("img");
      img.src = `shots/${name}.jpg`; img.width = w; img.alt = "";
      port.append(img);
      urls.push({ at, text });
      if (urls.length > 1) move(img, at, 0.18, { o: [0, 1] }, "lin");
      return img;
    },
    /** 캡처 좌표 (cx, cy) 가 창 가운데로 오도록 zoom 배 확대 */
    zoom(img, at, cx, cy, z) {
      const lim = (v, size, full) => Math.min(0, Math.max(size - full * z, v));
      const tx = lim(w / 2 - cx * base * z, w, w);
      const ty = lim(h / 2 - cy * base * z, h, w * 720 / SHOT_W);
      move(img, at, 0.9, { x: [0, tx], y: [0, ty], s: [1, z] }, "io");
      return (px, py) => [x + tx + px * base * z, y + 60 + ty + py * base * z]; // 확대 뒤 캡처 좌표 → 장면 좌표
    },
  };
}

/* 5단계: 실제 화면. 로그인한 뒤 내 메모 화면을 낮게 훑고, 받은 공유 요청을 수락한다 */
{
  const T = STARTS[6];
  heading(6, "화면에는 지금 할 수 있는 것만 보인다", "앨리스로 로그인해 밥의 공유 요청을 수락");
  const b = browser(6, 120, 270, 1140, 590);
  const TOUR = T + 2, TOUR_END = TOUR + 4.4, CLICK = T + 8.6;
  const login = b.show("filled", T, "/login?next=/memos");
  const pending = b.show("pending", TOUR + 0.6, "/shares?box=received");
  const accepted = b.show("accepted", CLICK + 0.3, "/shares?box=received");
  b.zoom(accepted, CLICK + 0.7, 550, 270, 1.28);
  const [lx, ly] = b.zoom(login, T - 0.3, 550, 380, 1.35)(550, 457);
  const [ax, ay] = b.zoom(pending, TOUR + 0.7, 550, 270, 1.28)(829.7, 360);
  const ring = (x, y, at) => {
    const r = put(6, "ring", [x - 45, y - 45]);
    move(r, at, 0.05, { o: [0, 1] }, "lin"); move(r, at, 0.5, { s: [0.3, 1.3] }); hide(r, at + 0.2);
  };
  ring(lx, ly, T + 1.7); ring(ax, ay, CLICK);
  const cur = put(6, "cur", [lx - 6, ly - 4], '<svg viewBox="0 0 24 24"><path d="M3 2l7 19 3-8 8-3z"/></svg>');
  move(cur, T + 0.7, 0.9, { x: [260, 0], y: [180, 0] }, "io");
  move(cur, T + 0.6, 0.2, { o: [0, 1] }, "lin"); hide(cur, T + 2, 0.2);
  move(cur, CLICK - 1.4, 0.2, { o: [0, 1] }, "lin");
  move(cur, CLICK - 1.4, 1.2, { x: [ax - lx - 300, ax - lx], y: [ay - ly + 170, ay - ly] }, "io");
  hide(cur, CLICK + 0.6, 0.2);

  const say = (y, at, text, small) => rise(put(6, "say", [1330, y, 470], `${text}<small>${small}</small>`), at);
  say(370, TOUR_END + 0.3, "가능한 버튼만 그린다", "서비스가 계산한<br>available_actions");
  say(600, CLICK + 0.9, "대기중 → 수락됨", "POST 요청으로만<br>상태가 바뀐다");

  const view = put(6, "card tour", [120, 270, 1680, 654]);
  graze(view, "memos", [[655, 8, 296, 46, "#fff"], [958, 8, 124, 46, "#fff"], [168, 102, 764, 52], [168, 176, 90, 40], [817, 171, 115, 47],
    [168, 235, 692, 51], [864, 235, 68, 51], [168, 304, 764, 83], [168, 393, 764, 83], [168, 504, 180, 32], [168, 546, 764, 67]],
    [[760, 130], [520, 400]], TOUR, TOUR_END - TOUR);
  put(view, "abs haze", [0, 0, 1680, 654]);
  move(view, TOUR, 0.3, { o: [0, 1] }, "lin"); hide(view, TOUR_END, 0.35);
  const caption = put(view, "abs check", [36, 544], `<span class="tick">${TICK}</span>로그인하면 메뉴가 바뀌고 내 메모가 채워진다`);
  caption.style.font = "700 30px/1 var(--sans)";
  rise(caption, TOUR + 0.8, 24);
}

/* 6단계: 전역 예외 처리. 화면 필름이 한 칸 넘어갈 때마다 응답 코드가 바뀐다 */
{
  const T = STARTS[7];
  heading(7, "어디서 실패해도 같은 모양으로 안내한다", "예외 처리는 한 곳에 모으고, 자세한 내용은 서버 로그에만 남긴다");
  const errors = [["e403", "403", "ForbiddenError", "남의 메모를 열 때", "/memos/4"], ["e404", "404", "404 Not Found", "없는 주소로 갈 때", "/nope"],
    ["e400", "400", "RequestValidationError", "/memos/abc처럼 형식이 틀릴 때", "/memos/abc"]];
  const TOP = 95, PITCH = 505, CARD_H = 480, MID = 270 + TOP + CARD_H / 2;
  const cuts = [T + 2.9, T + 5.2]; // 낱말이 바뀌는 순간에만 필름이 한 칸 움직인다
  const strip = put(7, "strip", [120, 270, 860, 670]);
  const cards = errors.map(([img, , , , url], k) =>
    put(strip, `abs card shot ${k % 2 ? "odd" : ""}`, [0, 0, 860, CARD_H], `<div class="bar"><span>${url}</span></div><div class="pic"><img src="shots/${img}.jpg" alt=""></div>`));
  const posAt = (t) => cuts.reduce((n, at) => n + ramp(t, at - 6 * F, 18 * F, "io"), 0);
  onFrame((t) => {
    const p = posAt(t), speed = Math.abs(posAt(t + F / 2) - posAt(t - F / 2));
    cards.forEach((el, k) => {
      const d = Math.min(1, Math.abs(k - p));
      setStyle(el, { transform: `translateY(${TOP + (k - p) * PITCH}px) scale(${1 - 0.06 * d})`, opacity: String(1 - 0.6 * d), filter: `blur(${3 * d + 10 * speed}px)` });
    });
  });
  const [lead] = wires(7, [`M1000 ${MID}H1100`]);
  draw(lead, T + 0.6, 0.5);
  cuts.forEach((at) => { move(lead, at - 0.2, 0.2, { d: [1, 0] }, "io"); move(lead, at + 0.33, 0.53, { d: [0, 1] }, "io"); });
  const order = put(7, "lab m", [1140, MID - 190]);
  onFrame((t) => { order.textContent = `0${1 + cuts.filter((at) => t >= at).length} / 03`; });
  const slot = put(7, "slot code", [1140, MID - 130, 660, 260]);
  const name = put(7, "slot name", [1140, MID + 142, 660, 50]);
  const when = put(7, "slot when", [1140, MID + 200, 660, 50]);
  errors.forEach(([, code, error, reason], k) => {
    const from = k ? cuts[k - 1] : T + 0.2, to = cuts[k] ?? Infinity;
    relayWord(slot, code, from, to); relayWord(name, error, from, to); relayWord(when, reason, from, to);
  });
}

/* 7단계: 검증. 점 하나가 테스트 하나 */
{
  const T = STARTS[8];
  heading(8, "테스트 51개가 모두 통과한다", "점 하나가 테스트 하나");
  let n = 0;
  [["모델과 서비스", 13], ["공유 상태 규칙", 12], ["HTTP 경로", 18], ["시연 재생기", 8]].forEach(([name, count], row) => {
    const y = 330 + row * 116;
    put(8, "lab", [120, y - 2], name);
    for (let k = 0; k < count; k += 1, n += 1) {
      put(8, "dot0", [370 + k * 46, y]);
      pop(put(8, "dot", [370 + k * 46, y]), T + 0.5 + n * 0.035);
    }
  });
  const pass = put(8, "big", [1330, 300]);
  const cov = put(8, "big", [1330, 580]);
  onFrame((t) => {
    pass.innerHTML = `${Math.round(51 * clamp((t - T - 0.5) / 1.8))}<small>/51</small>`;
    cov.innerHTML = `${Math.round(98 * EASE.out(clamp((t - T - 1.8) / 1.2)))}<small>%</small>`;
  });
  put(8, "lab s", [1340, 500], "통과한 테스트");
  put(8, "lab s", [1340, 780], "코드 커버리지");
  checkBar(8, 120, 846, T + 2.6, "python -m unittest discover -s tests");
}

/* 맺음: 문장 속 낱말이 굴러 '나누는'에서 멈춘다 */
{
  const T = STARTS[9];
  put(9, "", [120, 220], "회원끼리 메모를", "h1");
  put(9, "", [120, 341], "서비스 완성", "h1");
  wordRoll(put(9, "wordroll", [780, 99, 700, 363]), ["적는", "찾는", "건네는", "나누는"], [T + 0.9, T + 1.9, T + 2.9], 121);
  ["로그인한 회원만 접근", "모델 3개, 양방향 관계 4개", "공유 상태 5가지", "테스트 51개 통과"].forEach((text, k) =>
    rise(put(9, "fact", [120, 590 + k * 78], `<span class="tick">${TICK}</span>${text}`), T + 3.5 + k * 0.15, 24));
  const b = browser(9, 1040, 500, 760, 396);
  b.zoom(b.show("accepted", T, "/shares?box=received"), T + 4.2, 550, 270, 1.28);
  move(b.win, T + 3.4, 0.9, { x: [160, 0], o: [0, 1] });
}
