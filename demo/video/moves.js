/* 여러 장면이 쓰는 동작 모음. 모두 시각 t 만으로 정해진다.
   video-shotcraft(https://github.com/Vincentwei1021/video-shotcraft, Apache-2.0)의 샷 설명을 참고해 새로 구현했다. */
"use strict";
const F = 1 / 30; // 참고한 샷의 시간 단위(30fps 의 한 프레임)
const ramp = (t, at, dur, ease = "lin") => EASE[ease](clamp((t - at) / dur));
const mix = (a, b, p) => a + (b - a) * p;
const setStyle = (el, style) => Object.assign(el.style, style);

/** typewriter-moves: 쳤다가 멈칫하고, 지우고, 더 빠르게 고쳐 쓴다. 다 쓴 시각을 돌려준다. */
function retype(el, at, wrong, right) {
  el.innerHTML = '<span></span><i class="caret"></i>';
  const [text, caret] = el.children;
  const typed = at + wrong.length * 3 * F;
  const erase = typed + 16 * F;
  const again = erase + wrong.length * 2 * F;
  const done = again + right.length * 2 * F;
  const count = (t, from, step) => Math.max(0, Math.floor((t - from) / (step * F) + 1e-6));
  const blink = (t, from) => Math.floor((t - from) / (4 * F)) % 2 === 0;
  onFrame((t) => {
    text.textContent = t < erase ? wrong.slice(0, count(t, at, 3))
      : t < again ? wrong.slice(0, Math.max(0, wrong.length - count(t, erase, 2)))
        : right.slice(0, count(t, again, 2));
    const isPaused = t >= typed && t < erase;
    const isAfter = t >= done;
    const isOn = isPaused ? blink(t, typed) : isAfter ? t < done + 16 * F && blink(t, done) : true;
    caret.style.opacity = isOn ? "1" : "0";
  });
  return done;
}

/** element-body-moves: 카드는 떠오르고 그림자 두 겹은 바닥에 남는다. liftAt(t) = 0(바닥)~1(공중) */
function withShadow(card, liftAt, followAt = () => [0, 0]) {
  const box = ["left", "top", "width", "height"];
  const shadow = (cls) => {
    const el = document.createElement("div");
    el.className = `shadow ${cls}`;
    box.forEach((k) => { el.style[k] = card.style[k]; });
    card.before(el);
    return el;
  };
  const ambient = shadow("ambient"), contact = shadow("contact");
  onFrame((t) => {
    const l = liftAt(t), [x, y] = followAt(t), o = Number(card.style.opacity || 1);
    setStyle(ambient, { opacity: String(o * mix(0.07, 0.2, l)), filter: `blur(${mix(14, 48, l)}px)`,
      transform: `translate(${x + mix(6, 44, l)}px,${y + mix(10, 66, l)}px) scale(${mix(1, 1.06, l)})` });
    setStyle(contact, { opacity: String(o * mix(0.2, 0.1, l)), filter: `blur(${mix(3, 24, l)}px)`,
      transform: `translate(${x + mix(1, 18, l)}px,${y + mix(3, 36, l)}px) scale(${mix(0.99, 1.03, l)})` });
  });
}
/** 떠올랐다가 hold 초 뒤에 내려앉는 정도. 내려앉으면 2프레임 눌린다. */
function liftPulse(t, at, hold) {
  const down = at + 10 * F + hold;
  const lift = ramp(t, at, 10 * F, "cubicOut") - ramp(t, down, 8 * F, "cubicIn");
  const land = down + 8 * F;
  const squash = t >= land - F && t < land + 5 * F ? 0.012 * (1 - ramp(t, land, 5 * F, "cubicOut")) : 0;
  return { lift, scale: 1 + 0.05 * lift - squash };
}

/** list-stack-press: 새 카드가 닿을 때마다 쌓인 더미 전체가 눌렸다 돌아온다. */
function pressOn(group, landings, depth = 6) {
  onFrame((t) => {
    const y = landings.reduce((sum, at) => sum + depth * (ramp(t, at - 4 * F, 4 * F, "smooth") - ramp(t, at, 5 * F, "smooth")), 0);
    group.style.transform = `translateY(${y}px)`;
  });
}
/** 자릿수 하나짜리 계수기. cues 마다 한 칸씩 굴러간다. */
function digitRoll(el, cues) {
  el.innerHTML = `<div>${Array.from({ length: cues.length + 1 }, (_, n) => `<b>${n}</b>`).join("")}</div>`;
  const strip = el.firstChild;
  onFrame((t) => {
    const pos = cues.reduce((n, at) => n + ramp(t, at, 8 * F, "out"), 0);
    strip.style.transform = `translateY(${(-pos * 100) / (cues.length + 1)}%)`;
  });
}

/** integration-hub-map: 이어진 뒤에도 빛이 화살표 방향으로 계속 흐르는 관 */
function pipes(i, paths, at) {
  const all = wires(i, paths.flatMap((d) => [d, d, d]));
  return paths.map((_, k) => {
    const [glow, core, flow] = all.slice(k * 3, k * 3 + 3);
    glow.classList.add("glow");
    core.classList.add("core");
    flow.classList.add("flow");
    flow.removeAttribute("pathLength");
    draw(glow, at(k), 9 * F); draw(core, at(k), 9 * F);
    onFrame((t) => {
      flow.style.opacity = String(ramp(t, at(k) + 9 * F, 8 * F));
      flow.style.strokeDashoffset = String(-(t * 190 + k * 67));
    });
    return core;
  });
}

/** vertical-word-roll-blur-cycle: 낱말이 위로 굴러 바뀐다. 옆줄은 세로로만 흐리고, 멈춘 낱말만 색이 든다. */
const mixRgb = (a, b, p) => `rgb(${a.map((v, k) => Math.round(mix(v, b[k], p))).join(",")})`;
function wordRoll(el, words, cues, rowHeight) {
  const DIM = [156, 176, 171], KEY = [15, 118, 110];
  const blurs = words.map((_, k) => `<filter id="roll${k}" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="0 0"/></filter>`);
  el.innerHTML = `<svg width="0" height="0">${blurs.join("")}</svg><div>${words.map((w, k) => `<b style="filter:url(#roll${k})">${w}</b>`).join("")}</div>`;
  const reel = el.querySelector("div"), rows = [...reel.children], nodes = [...el.querySelectorAll("feGaussianBlur")];
  onFrame((t) => {
    const p = cues.reduce((n, at) => n + 0.7 * ramp(t, at, 0.55, "quint") + 0.3 * ramp(t, at, 0.55, "back"), 0);
    reel.style.transform = `translateY(${rowHeight * (1 - p)}px)`;
    rows.forEach((row, k) => {
      const d = Math.abs(k - p);
      nodes[k].setAttribute("stdDeviation", `0 ${d < 0.02 ? 0 : d < 1 ? 7 * d : 7 + 4 * Math.min(1, d - 1)}`);
      row.style.opacity = String(d < 1 ? 1 - 0.65 * d : Math.max(0, 0.35 - 0.35 * (d - 1)));
      row.style.color = mixRgb(DIM, KEY, clamp(1 - 2.4 * d));
    });
  });
}

/** word-relay-filmstrip 의 글자 교대: 앞 낱말이 위로 다 빠진 뒤 다음 낱말이 한 글자씩 올라온다. */
function relayWord(slot, word, from, to) {
  const el = put(slot, "relay", [0, 0], [...word].map((c) => `<span>${c === " " ? "&nbsp;" : c}</span>`).join(""));
  const letters = [...el.children];
  onFrame((t) => {
    const out = ramp(t, to, 8 * F, "cubicIn");
    el.style.visibility = t < from || out >= 1 ? "hidden" : "visible";
    letters.forEach((s, k) => { s.style.transform = `translateY(${110 * (1 - ramp(t, from + 7 * F + k * 1.2 * F, 16 * F, "out")) - 110 * out}%)`; });
  });
}

/** glass-pill-dictation-typing: 안쪽 빛이 글자가 채워지는 만큼 꺼지는 유리 입력줄. 입력이 끝나는 시각을 돌려준다. */
function glassPill(parent, [x, y, w, h], text, at) {
  const sun = put(parent, "sun", [x + w - 560, y - 330, 900, 800]);
  const pill = put(parent, "glass", [x, y, w, h], `<div class="lit"></div><span></span><i class="caret"></i><em>${ENTER}</em>`);
  const [lit, label, caret, button] = pill.children;
  const from = at + 8 * F, dur = text.length * 2 * F;
  onFrame((t) => {
    const p = clamp((t - from) / dur);
    const glow = 1 - ramp(t, from, dur, "smooth");
    label.textContent = text.slice(0, Math.floor(p * text.length + 1e-6));
    const isIn = ramp(t, at, 2 * F);
    pill.style.filter = `blur(${6 * (1 - ramp(t, at, 14 * F, "cubicOut"))}px)`;
    lit.style.opacity = String(glow);
    sun.style.opacity = String(isIn * (0.12 + 0.88 * glow));
    caret.style.opacity = String(1 - ramp(t, from + dur, 8 * F));
    button.style.background = `rgba(15,118,110,${mix(0.12, 1, p === 1 ? 1 : glow)})`;
    button.style.color = p < 1 && glow < 0.5 ? "var(--key)" : "#fff";
  });
  move(pill, at, 2 * F, { o: [0, 1] }, "lin");
  move(pill, at, 20 * F, { s: [1.25, 1] });
  return { pill, sun, done: from + dur };
}
const ENTER = '<svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';

/** graze-face-tour: 캡처 화면을 눕혀 낮게 훑는다. 조각은 공중에 떠 있다가 카메라가 지나는 순서대로 제자리에 내려앉는다.
    pieces = [x, y, w, h, 바탕색?] 는 캡처 좌표(너비 1100), path = 카메라가 보는 [x, y] 의 시작과 끝 */
function graze(view, shot, pieces, path, at, dur) {
  const K = 2, HEIGHT = 150, FALL = 0.9;
  const plane = put(put(view, "eye", [view.offsetWidth / 2, view.offsetHeight / 2]), "plane", [0, 0, 1100 * K, 720 * K]);
  plane.style.backgroundImage = `url(shots/${shot}.jpg)`;
  const box = ([x, y, w, h]) => [x * K, y * K, w * K, h * K];
  const parts = pieces.map((piece) => {
    put(plane, "patch", box(piece)).style.background = piece[4] ?? "#f3f7f6";
    const shade = put(plane, "shade", box(piece));
    const chip = put(plane, "chip", box(piece));
    setStyle(chip, { backgroundImage: `url(shots/${shot}.jpg)`, backgroundPosition: `${-piece[0] * K}px ${-piece[1] * K}px` });
    return { shade, chip };
  });
  onFrame((t) => {
    if (t < at - 1 || t > at + dur + 1) return;
    const u = (t - at) / dur, p = ramp(t, at, dur, "sine");
    const x = mix(path[0][0], path[1][0], p) * K, y = mix(path[0][1], path[1][1], p) * K;
    plane.style.transform = `scale(1.12) rotateX(50deg) rotateY(${mix(-9, -4, p)}deg) rotateZ(${mix(11, 7, p)}deg) translate(${-x}px,${-y}px)`;
    parts.forEach(({ shade, chip }, k) => {
      const start = 0.06 + (0.5 * k) / parts.length;
      const h = HEIGHT * (1 - EASE.fall(clamp((u - start) * dur / FALL)));
      chip.style.transform = `translateZ(${h}px)`;
      const a = h / HEIGHT;
      setStyle(shade, { opacity: String(h < 1 ? 0 : mix(0.34, 0.2, a)), filter: `blur(${mix(2, 20, a)}px)`, transform: `translate3d(${a * 34}px,${a * 46}px,1px)` });
    });
  });
}
