/* 브라우저로 열면 바로 재생한다. Space: 재생/멈춤, ←/→: 2초 이동, M: 소리 켜기/끄기.
   브라우저가 소리 자동 재생을 막으므로 소리는 단추를 누른 뒤에 나온다. #render 로 열면 render.mjs 가 시각을 직접 넘긴다. */
"use strict";
const film = document.getElementById("film");
const isRender = location.hash === "#render";

function fit() {
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  film.style.transform = `translate(${(innerWidth - 1920 * k) / 2}px,${(innerHeight - 1080 * k) / 2}px) scale(${k})`;
}

const MAX_DRIFT = 0.08; // 화면과 소리가 이보다 벌어지면 화면을 소리에 맞춘다(초)

function play() {
  const audio = document.getElementById("audio"), button = document.getElementById("sound"), tools = document.getElementById("tools");
  let time = 0, last = performance.now(), isPlaying = true, hasSound = false;

  const syncAudio = () => {
    if (!hasSound || !isPlaying || time >= DURATION) { audio.pause(); return; }
    audio.currentTime = time;
    audio.play().catch((error) => { if (error.name !== "AbortError") setSound(false, "소리를 재생할 수 없습니다"); });
  };
  const setSound = (isOn, label = isOn ? "소리 끄기" : "소리 켜고 처음부터") => {
    hasSound = isOn;
    button.textContent = label;
    button.setAttribute("aria-pressed", String(isOn));
    if (!isOn) audio.pause();
  };
  const seek = (t) => { time = Math.min(DURATION, Math.max(0, t)); };
  const jump = (t) => { seek(t); syncAudio(); };
  const toggle = () => { if (time >= DURATION) seek(0); isPlaying = !isPlaying || time === 0; syncAudio(); };
  const toggleSound = () => {
    setSound(!hasSound);
    if (hasSound) { isPlaying = true; jump(0); }
  };

  tools.hidden = false;
  tools.addEventListener("click", (e) => e.stopPropagation()); // 화면 클릭(재생/멈춤)과 구분
  button.addEventListener("click", toggleSound);
  addEventListener("click", toggle);
  addEventListener("keydown", (e) => {
    if (e.key === " " && e.target !== button) { e.preventDefault(); toggle(); }
    if (e.key === "ArrowRight") jump(time + 2);
    if (e.key === "ArrowLeft") jump(time - 2);
    if (e.key.toLowerCase() === "m") toggleSound();
  });
  const frame = (now) => {
    if (isPlaying) seek(time + (now - last) / 1000);
    const isAudible = hasSound && !audio.paused && !audio.seeking;
    if (isAudible && Math.abs(audio.currentTime - time) > MAX_DRIFT) seek(audio.currentTime);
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
