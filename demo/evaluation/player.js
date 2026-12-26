/* 평가 답변 영상 재생기. Space: 재생/멈춤, ←/→: 이전/다음 질문, M: 소리.
   주소 끝에 #3-2 처럼 붙이면 그 질문부터 시작한다. #render 로 열면 render.mjs 가 시각을 직접 넘긴다. */
"use strict";
const $ = (id) => document.getElementById(id);
const SITE = "https://github.com/newids/codyssey-b6-3/blob/main/";
const MAX_DRIFT = 0.08; // 화면과 소리가 이보다 벌어지면 화면을 소리에 맞춘다(초)
const film = $("film"), stage = $("screen");
const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);
const clock = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;
const sceneAt = (t) => Math.max(0, ITEMS.findLastIndex((s) => t >= s.at));

function fit() {
  const w = stage.clientWidth, h = stage.clientHeight, k = Math.min(w / 1920, h / 1080);
  film.style.transform = `translate(${(w - 1920 * k) / 2}px,${(h - 1080 * k) / 2}px) scale(${k})`;
}

function buildChapters() {
  const groups = [...new Set(QUESTIONS.map((q) => q.id[0]))];
  $("chapters").innerHTML = groups.map((g) => `<div role="group" aria-label="항목 ${g}">${QUESTIONS.filter((q) => q.id[0] === g).map((q) =>
    `<button type="button" data-id="${q.id}" title="${escapeHtml(q.question)}" aria-label="${q.id} ${escapeHtml(q.name)}"><i><b></b></i>${q.id}</button>`).join("")}</div>`).join("");
  return [...$("chapters").querySelectorAll("button")].map((button) => ({ button, bar: button.querySelector("b"), item: ITEMS.find((s) => s.id === button.dataset.id) }));
}

function describe(item) {
  $("group").textContent = item.question ? `항목 ${item.id[0]} ${item.group}, 질문 ${item.id}` : item.name;
  $("question").textContent = item.question || `평가 질문 ${QUESTIONS.length}개와 답변`;
  $("answer").innerHTML = item.lines.map((line) => `<li><button type="button" data-at="${line.at}">${escapeHtml(line.text)}</button></li>`).join("");
  $("sources").innerHTML = item.basis.length
    ? `<h3>근거</h3><ul>${item.basis.map((path) => `<li><a href="${SITE}${encodeURI(path)}">${escapeHtml(path)}</a></li>`).join("")}</ul>` : "";
  $("notice").textContent = [item.note, "나레이션은 AI 음성입니다."].filter(Boolean).join(". ");
}

function play() {
  const audio = $("audio"), chapters = buildChapters();
  const linked = () => ITEMS.find((s) => s.question && s.id === location.hash.slice(1));
  let time = linked()?.at ?? 0, isPlaying = false, hasStarted = false, last = 0, shown = null;

  const show = () => {
    const item = ITEMS[sceneAt(time)];
    // 재생하기 전에는 빈 첫 화면 대신 제목(또는 고른 질문)이 다 나온 모습을 보여 준다
    render(hasStarted ? time : item.question ? item.at + 2 : ITEMS[0].end - 1);
    if (shown !== item) { describe(item); shown = item; }
    const k = hasStarted ? item.lines.findLastIndex((line) => time >= line.at) : -1;
    [...$("answer").querySelectorAll("button")].forEach((b, n) => b.setAttribute("aria-current", String(n === k)));
    chapters.forEach(({ button, bar, item: q }) => {
      bar.style.transform = `scaleX(${clamp((time - q.at) / (q.end - q.at))})`;
      button.setAttribute("aria-current", String(q === item));
    });
    $("time").textContent = `${clock(time)} / ${clock(DURATION)}`;
    $("play").textContent = isPlaying ? "일시 정지" : time >= DURATION ? "다시 보기" : "재생";
  };
  const frame = (now) => {
    if (!isPlaying) return;
    time = Math.min(DURATION, time + (now - last) / 1000);
    last = now;
    const isAudible = !audio.paused && !audio.seeking && audio.readyState > 2;
    if (isAudible && Math.abs(audio.currentTime - time) > MAX_DRIFT) time = Math.min(DURATION, audio.currentTime);
    if (time >= DURATION) { isPlaying = false; audio.pause(); }
    show();
    requestAnimationFrame(frame);
  };
  const start = () => {
    if (time >= DURATION) time = 0;
    audio.currentTime = time;
    audio.play().catch((error) => { if (error.name !== "AbortError") $("mute").textContent = "소리를 재생할 수 없습니다"; });
    last = performance.now();
    hasStarted = true;
    if (!isPlaying) { isPlaying = true; requestAnimationFrame(frame); }
    show();
  };
  const stop = () => { isPlaying = false; audio.pause(); show(); };
  const toggle = () => (isPlaying ? stop() : start());
  const go = (t) => { time = t; start(); };
  const step = (d) => {
    const i = sceneAt(time);
    go(ITEMS[d < 0 && time - ITEMS[i].at > 2 ? i : Math.min(ITEMS.length - 1, Math.max(0, i + d))].at);
  };
  const toggleMute = () => {
    audio.muted = !audio.muted;
    $("mute").textContent = audio.muted ? "소리 켜기" : "소리 끄기";
    $("mute").setAttribute("aria-pressed", String(audio.muted));
  };
  const toggleFull = () => (document.fullscreenElement ? document.exitFullscreen() : stage.requestFullscreen())
    .catch((error) => console.error("전체 화면으로 바꾸지 못했습니다.", error));

  stage.addEventListener("click", toggle);
  $("play").addEventListener("click", toggle);
  $("prev").addEventListener("click", () => step(-1));
  $("next").addEventListener("click", () => step(1));
  $("mute").addEventListener("click", toggleMute);
  $("full").hidden = !stage.requestFullscreen; // iPhone 은 요소 전체 화면을 지원하지 않는다
  $("full").addEventListener("click", toggleFull);
  chapters.forEach(({ button, item }) => button.addEventListener("click", () => go(item.at)));
  $("answer").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) go(Number(b.dataset.at)); });
  addEventListener("hashchange", () => { const item = linked(); if (item) go(item.at); });
  addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === " " && !e.target.closest("button,a")) { e.preventDefault(); toggle(); }
    if (e.key === "ArrowLeft") step(-1);
    if (e.key === "ArrowRight") step(1);
    if (e.code === "KeyM") toggleMute();
  });
  show();
}

new ResizeObserver(fit).observe(stage);
fit();
if (location.hash === "#render") render(0); else play();
