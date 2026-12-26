/* 평가 답변 영상을 demo/evaluation/evaluation.mp4 로 렌더링한다. 필요: ffmpeg, npm ci --prefix demo/video
   사용법: node demo/evaluation/render.mjs            전체 영상
           node demo/evaluation/render.mjs 5 12.5     해당 시각(초)의 정지 화면만 OUT_DIR 에 저장 */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { record } from "../video/record.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const audio = join(here, "evaluation.m4a");
const timeline = readFileSync(join(here, "timeline.js"), "utf8");
const read = (name) => JSON.parse(timeline.match(new RegExp(`const ${name} = (.+);`))[1]);

await record({
  page: join(here, "index.html"),
  audio,
  out: join(here, "evaluation.mp4"),
  duration: read("DURATION"),
  stills: process.argv.slice(2).map(Number),
  check() {
    if (createHash("sha256").update(readFileSync(audio)).digest("hex") !== read("AUDIO_SHA256")) {
      throw new Error("소리와 시간표가 다릅니다. uv run demo/evaluation/build_audio.py 로 다시 만드세요");
    }
  },
});
