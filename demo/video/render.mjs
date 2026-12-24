/* 모션 그래픽을 docs/guide-motion.mp4 로 렌더링한다. 필요: ffmpeg, playwright-core
   사용법: node demo/video/render.mjs            전체 영상
           node demo/video/render.mjs 5 12.5     해당 시각(초)의 정지 화면만 OUT_DIR 에 저장
   준비: npm ci --prefix demo/video  (이 폴더의 node_modules 를 자동으로 찾는다)
   playwright-core 가 다른 곳에 있으면 PLAYWRIGHT_CORE=/경로/playwright-core/index.mjs */
import { execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const FPS = 30;
const WORKERS = 6;
const here = dirname(fileURLToPath(import.meta.url));
const core = process.env.PLAYWRIGHT_CORE;
const { chromium } = await import(core ? pathToFileURL(core).href : "playwright-core");

const stills = process.argv.slice(2).map(Number);
const dir = process.env.OUT_DIR ?? mkdtempSync(join(tmpdir(), "guide-film-"));
mkdirSync(dir, { recursive: true });

async function worker(index, jobs) {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
    page.on("pageerror", (e) => { throw e; });
    await page.goto(`${pathToFileURL(join(here, "index.html")).href}#render`, { waitUntil: "load" });
    await page.waitForFunction(() => document.documentElement.dataset.ready);
    if (await page.evaluate(() => document.documentElement.dataset.fontError)) throw new Error("fonts/ 의 글꼴을 불러오지 못했습니다");
    await page.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map((i) => i.decode())]));
    for (let k = index; k < jobs.length; k += WORKERS) {
      await page.evaluate((t) => render(t), jobs[k].t);
      await page.screenshot({ path: join(dir, jobs[k].name), type: "jpeg", quality: 94 });
    }
    return await page.evaluate(() => ({ duration: DURATION, starts: STARTS }));
  } finally {
    await browser.close();
  }
}

const DURATION = 90;
const jobs = stills.length
  ? stills.map((t) => ({ t, name: `still-${String(t).padStart(5, "0")}.jpg` }))
  : Array.from({ length: DURATION * FPS }, (_, k) => ({ t: k / FPS, name: `${String(k).padStart(5, "0")}.jpg` }));
const [film] = await Promise.all(Array.from({ length: WORKERS }, (_, i) => worker(i, jobs)));
if (film.duration !== DURATION) throw new Error(`길이가 다릅니다: engine.js ${film.duration}초, render.mjs ${DURATION}초`);
const timing = JSON.parse(readFileSync(join(here, "audio/timing.json"), "utf8"));
if (timing.duration !== film.duration || JSON.stringify(timing.starts) !== JSON.stringify(film.starts)) {
  throw new Error("장면 시각이 소리와 다릅니다. uv run demo/video/audio/build_audio.py 로 소리를 다시 만드세요");
}

if (stills.length) {
  console.log(dir);
} else {
  const out = join(here, "../../docs/guide-motion.mp4");
  execFileSync("ffmpeg", ["-v", "error", "-y", "-framerate", String(FPS), "-i", join(dir, "%05d.jpg"),
    "-i", join(here, "audio/guide-film.m4a"), "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-t", String(DURATION), "-c:v", "libx264", "-crf", "19",
    "-preset", "medium", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out], { stdio: "inherit" });
  if (!process.env.OUT_DIR) rmSync(dir, { recursive: true });
  console.log(out);
}
