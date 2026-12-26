/* 평가 영상의 틀: 질문 카드 → 답변 장면 → 자막과 근거. 시각은 모두 timeline.js(소리와 함께 만든 시간표)를 따른다.
   질문 카드가 상자로 줄어드는 동작은 video-shotcraft 의 title-demote-to-label 을 참고해 새로 구현했다. */
"use strict";
const QUESTIONS = ITEMS.filter((s) => s.question);
const DEMOTE = 0.7; // 카드가 줄어드는 시간
const BIG = { x: 0, y: 0, w: 1920, h: 1080, r: 0 }, SMALL = { x: 120, y: 48, w: 1680, h: 128, r: 24 };

const bodies = ITEMS.map((_, i) => put(i, "body", [0, 0]));

function questionCard(i, item) {
  const panel = put(i, "ask", [0, 0]);
  const group = put(i, "ask-text ask-group", [120, 210], `항목 ${item.id[0]}&nbsp;&nbsp;${item.group}`);
  const big = put(i, "ask-text ask-big", [120, 540], item.question);
  const small = put(i, "ask-text ask-small", [276, 48], item.question);
  const id = put(i, "ask-id", [0, 0], item.id);
  const nth = QUESTIONS.indexOf(item);
  const steps = put(i, "steps", [120, 968], QUESTIONS.map((q, k) =>
    `<i class="${k < nth ? "past" : k === nth ? "here" : ""}${k && q.id.endsWith("-1") ? " gap" : ""}"></i>`).join("") + `<span>${nth + 1} / ${QUESTIONS.length}</span>`);
  const S = item.card;
  onFrame((t) => {
    const p = ramp(t, S + 0.12, DEMOTE, "io");
    const box = (k) => mix(BIG[k], SMALL[k], p);
    setStyle(panel, { left: `${box("x")}px`, top: `${box("y")}px`, width: `${box("w")}px`, height: `${box("h")}px`, borderRadius: `${box("r")}px` });
    const out = String(1 - ramp(t, S, 0.16));
    [group, big, steps].forEach((el) => { el.style.opacity = out; });
    small.style.opacity = String(ramp(t, S + 0.12 + DEMOTE * 0.85, 0.2));
    id.style.transform = `translate(${mix(112, 158, p)}px,${mix(290, 88, p)}px) scale(${mix(1, 0.218, p)})`;
    bodies[i].style.visibility = t >= S + 0.12 + DEMOTE * 0.9 ? "visible" : "hidden"; // 카드가 다 줄어든 뒤에만 답이 보인다
  });
}

function footer(i, item) {
  const caption = put(bodies[i], "caption", [120, 908]);
  onFrame((t) => {
    const k = item.lines.findLastIndex((line) => t >= line.at);
    caption.textContent = k < 0 ? "" : item.lines[k].text;
    caption.style.opacity = k < 0 ? "0" : String(ramp(t, item.lines[k].at, 0.2));
  });
  const first = item.lines[0].at;
  if (item.basis.length) rise(put(bodies[i], "basis", [120, 984], `<b>근거</b>${item.basis.join(", ")}`), first, 0);
  if (item.note) {
    const plan = put(bodies[i], "pill PENDING plan", [0, 976], item.note);
    plan.style.left = "";
    rise(plan, first, 0);
  }
}

ITEMS.forEach((item, i) => {
  if (item.question) questionCard(i, item);
  footer(i, item);
});

/** 답변 장면을 그린다. draw(바탕, 문장이 시작하는 시각들) */
function answer(id, draw) {
  const i = ITEMS.findIndex((s) => s.id === id);
  if (i < 0) throw new Error(`시간표에 없는 장면: ${id}`);
  draw(bodies[i], [...ITEMS[i].lines.map((line) => line.at), ITEMS[i].end], i);
}

/* ---------- 부품 ---------- */
const card = (P, box, html, cls = "") => put(P, `card ${cls}`, box, html);
const term = (P, box, html) => put(P, "term", box, html);
const pill = (P, cls, box, text) => put(P, `pill ${cls}`, box, text);
const lineOf = (P, d, at, color = "var(--key)", dur = 0.5) => {
  const [path] = wires(P, [d]);
  path.style.stroke = color;
  return draw(path, at, dur);
};
/** 오른쪽(또는 왼쪽, 아래쪽)을 가리키는 화살표 */
const arrow = (P, [x1, y1, x2, y2], at, color, dur = 0.4) => {
  const a = Math.atan2(y2 - y1, x2 - x1), head = (d) => `${x2 - 20 * Math.cos(a + d)} ${y2 - 20 * Math.sin(a + d)}`;
  return lineOf(P, `M${x1} ${y1}L${x2} ${y2}M${head(0.75)}L${x2} ${y2}L${head(-0.75)}`, at, color, dur);
};
const lit = (el, from, to = Infinity) => el.querySelectorAll(".hl").forEach((h) => swapClass(h, "lit", from, to));

/** 실제 앱 캡처(너비 1100)의 (cx, cy) 를 왼쪽 위로 두고 k 배로 잘라 보여 준다. url 이 있으면 주소줄이 붙는다. */
function shot(P, [x, y, w, h], name, [cx, cy, k], url) {
  const bar = url ? 60 : 0;
  const win = card(P, [x, y, w, h], url ? `<div class="bar"><span style="min-width:0">${url}</span></div>` : "", "win");
  const view = put(win, "abs crop", [0, bar, w, h - bar], `<img src="shots/${name}.jpg" width="1100" alt="">`);
  view.firstChild.style.transform = `translate(${-cx * k}px,${-cy * k}px) scale(${k})`;
  return { win, at: (px, py) => [x + 2 + (px - cx) * k, y + 2 + bar + (py - cy) * k] };
}
/** 들어 올렸다 내려놓으며 나타난다(element-body-moves) */
function place(el, at) {
  move(el, at, 0.18, { o: [0, 1] }, "lin");
  withShadow(el, (t) => liftPulse(t, at, 0.25).lift);
  onFrame((t) => {
    const { lift, scale } = liftPulse(t, at, 0.25);
    el.style.transform = `translateY(${-26 * lift}px) scale(${scale})`;
  });
  return el;
}
