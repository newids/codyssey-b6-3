/* 영상에 쓰는 앱 화면(shots/*.jpg)을 다시 캡처한다. 공유 요청을 실제로 수락하므로 새 임시 DB 로 띄운 서버를 쓴다.
     DATABASE_URL=sqlite:////tmp/film.db SECRET_KEY=film uvicorn app.main:app --port 8765
     node demo/guide-film/capture.mjs http://127.0.0.1:8765
   버튼 위치가 바뀌면 scenes-result.js 의 클릭 좌표도 고친다. */
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const BASE = process.argv[2] ?? "http://127.0.0.1:8765";
const shots = join(dirname(fileURLToPath(import.meta.url)), "shots");
const core = process.env.PLAYWRIGHT_CORE;
const { chromium } = await import(core ? pathToFileURL(core).href : "playwright-core");

const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1100, height: 720 }, deviceScaleFactor: 2, locale: "ko-KR" });
  const shot = async (name) => {
    await page.waitForTimeout(250); // 버튼 전환 효과가 끝난 뒤
    await page.screenshot({ path: join(shots, `${name}.jpg`), type: "jpeg", quality: 90 });
  };
  await page.goto(`${BASE}/memos`);
  await page.fill("#username", "alice");
  await page.fill("#password", "alice1234");
  await shot("filled");
  await page.click(".card button");
  await shot("memos");
  await page.goto(`${BASE}/shares?box=received`);
  await shot("pending");
  await page.click('form[action$="/accept"] button');
  await shot("accepted");
  for (const [name, path] of [["e403", "/memos/4"], ["e404", "/nope"], ["e400", "/memos/abc"]]) {
    await page.goto(BASE + path);
    await shot(name);
  }
} finally {
  await browser.close();
}
