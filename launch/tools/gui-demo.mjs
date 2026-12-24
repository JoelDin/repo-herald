// Records the web demo: real clicks on the real page, one screenshot per frame.
//   npm install playwright-core && node gui-demo.mjs http://127.0.0.1:8765/ frames
//   ffmpeg -f concat -i frames/list.txt ... demo-web.gif
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium } from "playwright-core";

const [url, out] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: "/usr/bin/google-chrome" });
const page = await browser.newPage({
  viewport: { width: 960, height: 640 },
  locale: "en-US",
  timezoneId: "UTC",
  colorScheme: "light",
  reducedMotion: "reduce",
});
const list = [];
let mouse = { x: 700, y: 560 };

async function frame(seconds) {
  const name = `${String(list.length).padStart(4, "0")}.png`;
  await page.evaluate(({ x, y }) => {
    let dot = document.getElementById("demo-pointer");
    if (!dot) {
      dot = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      dot.id = "demo-pointer";
      dot.setAttribute("viewBox", "0 0 16 24");
      dot.innerHTML = '<path d="M1 1v18l5-4 3 8 3-1-3-8h6z" fill="#111" stroke="#fff" stroke-width="1.3"/>';
      for (const [k, v] of Object.entries({ position: "fixed", width: "18px", zIndex: 99, pointerEvents: "none" })) dot.style[k] = v;
      document.body.append(dot);
    }
    dot.style.left = `${x}px`;
    dot.style.top = `${y}px`;
  }, mouse);
  await page.screenshot({ path: `${out}/${name}` });
  list.push([name, seconds]);
}
async function moveTo(locator) {
  const box = await locator.boundingBox();
  const to = { x: box.x + Math.min(box.width / 2, 120), y: box.y + box.height / 2 };
  const from = mouse;
  for (let i = 1; i <= 6; i++) {
    const t = 1 - (1 - i / 6) ** 2;
    mouse = { x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t };
    await frame(0.05);
  }
}
async function click(locator, hold) {
  await moveTo(locator);
  await locator.click();
  await frame(hold);
}
async function scroll(by, hold) {
  for (let i = 0; i < 8; i++) {
    await page.evaluate((y) => scrollBy(0, y), by / 8);
    await frame(0.05);
  }
  await frame(hold);
}

await page.goto(url);
await page.waitForSelector("html[data-ready]");
await frame(1.2);
await click(page.locator("#repo"), 0.2);
for (const part of ["Joel", "Din/", "key", "cap-", "gam", "bit"]) {
  await page.keyboard.type(part);
  await frame(0.1);
}
await moveTo(page.locator("#go"));
await page.locator("#go").click();
await page.waitForSelector(".place");
await frame(2);
await scroll(330, 2.4);
await click(page.locator("#tab-audit"), 2.4);
await click(page.locator("#tab-posts"), 0.9);
await click(page.locator(".draft summary").first(), 1.8);
await scroll(260, 1.6);
await click(page.locator("#tab-calendar"), 2.4);
await click(page.locator("#tab-kit"), 1.4);
await moveTo(page.locator("#panel .primary"));
await frame(1);
await page.evaluate(() => scrollTo(0, 0));
await frame(0.4);
await click(page.locator("#theme"), 1);
await page.locator("#tab-where").click();
await page.evaluate(() => document.querySelector(".tabs").scrollIntoView());
await frame(2.6);
const lines = list.map(([name, s]) => `file '${name}'\nduration ${s}`);
writeFileSync(`${out}/list.txt`, `${lines.join("\n")}\nfile '${list.at(-1)[0]}'\n`);
await browser.close();
