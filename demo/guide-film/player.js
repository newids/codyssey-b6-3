/* 브라우저로 열면 바로 재생한다. Space: 재생/멈춤, ←/→: 2초 이동. #render 로 열면 render.mjs 가 시각을 직접 넘긴다. */
"use strict";
const film = document.getElementById("film");
const isRender = location.hash === "#render";

function fit() {
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  film.style.transform = `translate(${(innerWidth - 1920 * k) / 2}px,${(innerHeight - 1080 * k) / 2}px) scale(${k})`;
}

function play() {
  let time = 0, last = performance.now(), isPlaying = true;
  const seek = (t) => { time = Math.min(DURATION, Math.max(0, t)); };
  const toggle = () => { if (time >= DURATION) seek(0); isPlaying = !isPlaying || time === 0; };
  addEventListener("click", toggle);
  addEventListener("keydown", (e) => {
    if (e.key === " ") { e.preventDefault(); toggle(); }
    if (e.key === "ArrowRight") seek(time + 2);
    if (e.key === "ArrowLeft") seek(time - 2);
  });
  const frame = (now) => {
    if (isPlaying) seek(time + (now - last) / 1000);
    if (time >= DURATION) isPlaying = false;
    last = now;
    render(time);
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

addEventListener("resize", fit);
fit();
render(0);
if (!isRender) play();
