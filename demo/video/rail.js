/* 화면 아래의 0~7단계 표시 */
"use strict";
const STEPS = ["상태", "환경", "모델", "인증", "계층", "화면", "예외", "검증"];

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
onFrame(applyRail);
