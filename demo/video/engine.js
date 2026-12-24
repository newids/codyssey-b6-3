/* 시각 t(초)만으로 화면이 정해지는 작은 타임라인. 같은 t 는 항상 같은 그림이라 프레임 단위로 렌더링할 수 있다. */
"use strict";
const DURATION = 90;
const STARTS = [0, 6.5, 13.5, 20.5, 32.5, 47, 57, 70, 78, 83]; // 여는 장면, 0~7단계, 맺음
const STEPS = ["상태", "환경", "모델", "인증", "계층", "화면", "예외", "검증"];
const PAN = 0.9;
const TICK = '<svg viewBox="0 0 24 24"><path d="M5 13l5 5L20 7"/></svg>';

const clamp = (v) => Math.min(1, Math.max(0, v));
const EASE = {
  out: (p) => 1 - Math.pow(1 - p, 4),
  io: (p) => (p < 0.5 ? 8 * p ** 4 : 1 - Math.pow(-2 * p + 2, 4) / 2),
  pop: (p) => 1 + 2.2 * Math.pow(p - 1, 3) + 1.2 * Math.pow(p - 1, 2),
  lin: (p) => p,
  smooth: (p) => p * p * (3 - 2 * p),
  sine: (p) => (1 - Math.cos(Math.PI * p)) / 2,
  cubicOut: (p) => 1 - (1 - p) ** 3,
  cubicIn: (p) => p ** 3,
  quint: (p) => 1 - (1 - p) ** 5,
  back: (p) => 1 + 2.70158 * (p - 1) ** 3 + 1.70158 * (p - 1) ** 2,
  land: (p) => 1 - (1 - p) ** 3 + 0.09 * Math.sin(Math.PI * p) * p, // 끝에서 살짝 지나쳤다 돌아온다
  fall: (p) => (p < 0.7 ? 1.3 * p * p : 1 - 4.0333 * (1 - p) ** 2), // 빨라지다가 바닥에서만 짧게 멈춘다
};
const BASE = { x: 0, y: 0, s: 1, r: 0, o: 1, d: 1 };

const world = document.getElementById("world");
const tracks = new Map(); // 요소 -> 속성 -> 구간 목록
const hooks = [];

const scenes = STARTS.map((_, i) => {
  const el = document.createElement("section");
  el.className = "scene";
  el.style.left = `${i * 1920}px`;
  world.append(el);
  return el;
});

/** 장면 i 에 요소를 놓는다. box = [x, y, w, h] */
function put(parent, cls, box, html = "", tag = "div") {
  const el = document.createElement(tag);
  el.className = cls;
  const [x, y, w, h] = box;
  Object.assign(el.style, { left: `${x}px`, top: `${y}px` });
  if (w) el.style.width = `${w}px`;
  if (h) el.style.height = `${h}px`;
  el.innerHTML = html;
  (typeof parent === "number" ? scenes[parent] : parent).append(el);
  return el;
}

/** i = 장면 번호 또는 부모 요소 */
function wires(i, paths) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "wire");
  (typeof i === "number" ? scenes[i] : i).append(svg);
  return paths.map((d) => {
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", d);
    p.setAttribute("pathLength", "1");
    svg.append(p);
    return p;
  });
}

/** props = { x:[from,to], o:[0,1] ... } 를 at 초부터 dur 초 동안 움직인다. */
function move(el, at, dur, props, ease = "out") {
  const byProp = tracks.get(el) ?? new Map();
  for (const [key, [from, to]] of Object.entries(props)) {
    const next = [...(byProp.get(key) ?? []), { at, dur, from, to, ease: EASE[ease] }];
    byProp.set(key, next.sort((a, b) => a.at - b.at));
  }
  tracks.set(el, byProp);
  return el;
}
const rise = (el, at, dy = 40) => move(el, at, 0.6, { o: [0, 1], y: [dy, 0] });
const pop = (el, at) => { move(el, at, 0.18, { o: [0, 1] }, "lin"); return move(el, at, 0.45, { s: [0.7, 1] }, "pop"); };
const hide = (el, at, dur = 0.3) => move(el, at, dur, { o: [1, 0] }, "lin");
const draw = (el, at, dur = 0.6) => move(el, at, dur, { d: [0, 1] }, "io");
const onFrame = (fn) => hooks.push(fn);
const swapClass = (el, cls, from, to = Infinity) => onFrame((t) => el.classList.toggle(cls, t >= from && t < to));

function valueAt(list, t) {
  const cur = list.findLast((k) => t >= k.at);
  if (!cur) return list[0].from;
  return cur.from + (cur.to - cur.from) * cur.ease(clamp((t - cur.at) / cur.dur));
}

function applyTracks(t) {
  for (const [el, byProp] of tracks) {
    const v = { ...BASE };
    for (const [key, list] of byProp) v[key] = valueAt(list, t);
    if (byProp.has("d")) {
      el.style.strokeDasharray = "1 1";
      el.style.strokeDashoffset = String(1 - v.d);
      el.style.visibility = v.d > 0.001 ? "visible" : "hidden";
    } else {
      el.style.transform = `translate(${v.x}px,${v.y}px) rotate(${v.r}deg) scale(${v.s})`;
    }
    el.style.opacity = String(v.o);
  }
}

function cameraAt(t) {
  return STARTS.slice(1).reduce((x, at) => x + 1920 * EASE.io(clamp((t - at + PAN / 2) / PAN)), 0);
}

const rail = document.getElementById("rail");
rail.innerHTML = STEPS.map((s, i) => `<li><i><span>${i}</span>${TICK}</i>${s}</li>`).join("");
const railItems = [...rail.children];

function applyRail(t) {
  const current = STARTS.findLastIndex((at) => t >= at) - 1;
  railItems.forEach((li, i) => {
    li.classList.toggle("now", i === current);
    li.classList.toggle("done", i < current);
  });
  rail.style.opacity = String(clamp((t - STARTS[1] + 0.6) / 0.5));
}

function render(t) {
  const x = cameraAt(t);
  world.style.transform = `translateX(${-x}px)`;
  scenes.forEach((el, i) => { el.style.display = Math.abs(i * 1920 - x) < 1920 ? "" : "none"; }); // 화면 밖 장면은 그리지 않는다
  applyRail(t);
  applyTracks(t);
  hooks.forEach((fn) => fn(t));
}

/** 단계 제목 + 한 줄 설명 */
function heading(i, title, sub) {
  put(i, "", [120, 84], title, "h2");
  put(i, "sub", [120, 176], sub);
}
const checkBar = (i, x, y, at, text) => pop(put(i, "check", [x, y], `<span class="tick">${TICK}</span><b>확인</b>${text}`), at);
