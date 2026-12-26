/* 시각 t 만으로 정해지는 화면(render(t))을 프레임마다 찍어 소리와 합친 mp4 로 만든다. render.mjs 와 demo/evaluation/render.mjs 가 쓴다. */
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const FPS = 30;
const WORKERS = 6;
const CHUNK = 60; // 한 번에 맡는 연속 프레임 수. 멈춘 화면은 앞 프레임을 복사하므로 이어진 프레임을 맡긴다.
const core = process.env.PLAYWRIGHT_CORE;
const { chromium } = await import(core ? pathToFileURL(core).href : "playwright-core");

async function openPage(browser, page) {
  const tab = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  tab.on("pageerror", (e) => { throw e; });
  await tab.goto(`${pathToFileURL(page).href}#render`, { waitUntil: "load" });
  await tab.waitForFunction(() => document.documentElement.dataset.ready);
  if (await tab.evaluate(() => document.documentElement.dataset.fontError)) throw new Error("fonts/ 의 글꼴을 불러오지 못했습니다");
  await tab.evaluate(() => Promise.all([document.fonts.ready, ...[...document.images].map((i) => i.decode())]));
  return tab;
}

async function worker(page, dir, chunks) {
  const browser = await chromium.launch();
  try {
    const tab = await openPage(browser, page);
    let previous = null;
    for (let jobs = chunks.shift(); jobs; jobs = chunks.shift()) {
      for (const { t, name } of jobs) {
        const isSame = await tab.evaluate((time) => {
          render(time);
          const state = document.getElementById("film").outerHTML;
          const same = state === window.lastState;
          window.lastState = state;
          return same;
        }, t);
        const path = join(dir, name);
        if (isSame && previous) copyFileSync(previous, path);
        else await tab.screenshot({ path, type: "jpeg", quality: 94 });
        previous = path;
      }
    }
    return await tab.evaluate(() => ({ duration: DURATION, starts: STARTS }));
  } finally {
    await browser.close();
  }
}

/** page 를 녹화해 out 에 저장한다. stills(초)를 주면 그 시각의 정지 화면만 저장한다. check(film)은 영상과 소리의 시간표가 맞는지 확인한다. */
export async function record({ page, audio, out, check, duration, stills = [] }) {
  const dir = process.env.OUT_DIR ?? mkdtempSync(join(tmpdir(), "film-"));
  mkdirSync(dir, { recursive: true });
  const jobs = stills.length
    ? stills.map((t) => ({ t, name: `still-${String(t).padStart(5, "0")}.jpg` }))
    : Array.from({ length: Math.round(duration * FPS) }, (_, k) => ({ t: k / FPS, name: `${String(k).padStart(5, "0")}.jpg` }));
  const chunks = Array.from({ length: Math.ceil(jobs.length / CHUNK) }, (_, k) => jobs.slice(k * CHUNK, (k + 1) * CHUNK));
  const [film] = await Promise.all(Array.from({ length: Math.min(WORKERS, chunks.length) }, () => worker(page, dir, chunks)));
  if (film.duration !== duration) throw new Error(`길이가 다릅니다: 화면 ${film.duration}초, 녹화 ${duration}초`);
  check(film);
  if (stills.length) {
    console.log(dir);
    return;
  }
  execFileSync("ffmpeg", ["-v", "error", "-y", "-framerate", String(FPS), "-i", join(dir, "%05d.jpg"),
    "-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "copy", "-t", String(duration), "-c:v", "libx264", "-crf", "19",
    "-preset", "medium", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out], { stdio: "inherit" });
  if (!process.env.OUT_DIR) rmSync(dir, { recursive: true });
  console.log(out);
}
