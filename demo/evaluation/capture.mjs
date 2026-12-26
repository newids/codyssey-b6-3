/* 평가 영상에 쓰는 앱 화면(shots/*.jpg)을 다시 캡처한다. 데이터를 바꾸므로 새 임시 DB 로 띄운 서버를 쓴다.
     DATABASE_URL=sqlite:////tmp/evaluation.db SECRET_KEY=film uvicorn app.main:app --port 8766
     node demo/evaluation/capture.mjs http://127.0.0.1:8766
   playwright-core 는 demo/video 에 설치된 것을 쓴다(npm ci --prefix demo/video). */
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const BASE = process.argv[2] ?? "http://127.0.0.1:8766";
const here = dirname(fileURLToPath(import.meta.url));
const { chromium } = createRequire(join(here, "../video/package.json"))("playwright-core");

const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1100, height: 720 }, deviceScaleFactor: 2, locale: "ko-KR" });
  const shot = async (name) => {
    await page.waitForTimeout(250); // 버튼 전환 효과가 끝난 뒤
    await page.screenshot({ path: join(here, "shots", `${name}.jpg`), type: "jpeg", quality: 88 });
  };
  const open = async (path, name) => { await page.goto(BASE + path); if (name) await shot(name); };
  const login = async (password) => {
    await page.fill("#username", "alice");
    await page.fill("#password", password);
    await page.click(".card button");
  };
  await open("/", "home-out");
  await open("/memos/1", "login-needed");
  await login("wrong");
  await shot("login-failed");
  await login("alice1234");
  await open("/shares?box=received", "pending"); // 안내 문구는 한 번만 나오므로 로그인 직후 화면은 아래에서 따로 찍는다
  await page.click('form[action$="/accept"] button');
  await shot("accepted");
  await open("/", "home-in");
  await open("/memos/1", "detail");
  await page.evaluate(() => scrollTo(0, document.body.scrollHeight));
  await shot("detail-shares");
  await open("/members", "members");
  await open("/members/2", "member");
  await page.click('form[action="/logout"] button');
  await shot("logout");
  await open("/login");
  await login("alice1234");
  await shot("welcome");
} finally {
  await browser.close();
}
