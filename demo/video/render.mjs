/* 모션 그래픽을 docs/walkthrough.mp4 로 렌더링한다. 필요: ffmpeg, playwright-core
   사용법: node demo/video/render.mjs            전체 영상
           node demo/video/render.mjs 5 12.5     해당 시각(초)의 정지 화면만 OUT_DIR 에 저장
   준비: npm ci --prefix demo/video  (이 폴더의 node_modules 를 자동으로 찾는다)
   playwright-core 가 다른 곳에 있으면 PLAYWRIGHT_CORE=/경로/playwright-core/index.mjs */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { record } from "./record.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const timing = JSON.parse(readFileSync(join(here, "audio/timing.json"), "utf8"));

await record({
  page: join(here, "index.html"),
  audio: join(here, "audio/guide-film.m4a"),
  out: join(here, "../../docs/walkthrough.mp4"),
  duration: timing.duration,
  stills: process.argv.slice(2).map(Number),
  check(film) {
    if (JSON.stringify(timing.starts) !== JSON.stringify(film.starts)) {
      throw new Error("장면 시각이 소리와 다릅니다. uv run demo/video/audio/build_audio.py 로 소리를 다시 만드세요");
    }
  },
});
