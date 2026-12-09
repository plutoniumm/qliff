// The built dash (docs/dash.md) in Chromium: run the default example and check the panes fill and point at each
// other, a pane collapses and resizes, a share link reopens the code, Stop ends a run that never ends, and a program
// that raises keeps the calls it made. It serves the built site's root, so the root /dash is checked too.
//   ./do pyodide && npm run build && node test/dash.mjs
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer";
import { encode } from "../.vitepress/theme/dash/share.ts";

const here = fileURLToPath(new URL(".", import.meta.url));
const VERSION = process.env.DOCS_VERSION || JSON.parse(readFileSync(join(here, "..", "versions.json"), "utf8")).versions[0];
const ROOT = normalize(join(here, "..", ".vitepress", "dist"));
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".whl": "application/zip" };

// the dist root as a static host serves it (GitHub Pages: a path's .html, its index.html, else the root 404.html)
const server = createServer(async (req, res) => {
  const file = join(ROOT, decodeURIComponent(new URL(req.url, "http://x").pathname));
  for (const f of [file, file + ".html", join(file, "index.html")]) {
    try {
      const body = await readFile(f);
      res.writeHead(200, { "content-type": MIME[extname(f)] ?? "application/octet-stream" });
      return res.end(body);
    } catch {}
  }
  res.writeHead(404, { "content-type": "text/html" });
  res.end(await readFile(join(ROOT, "404.html")).catch(() => ""));
}).listen(0, "127.0.0.1");
await new Promise((r) => server.once("listening", r));
const origin = `http://127.0.0.1:${server.address().port}`;

const browser = await puppeteer.launch();
const page = await browser.newPage();
await page.setViewport({ width: 1600, height: 1000 });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const state = () => page.$eval(".dash", (e) => e.dataset.state);
const until = (f, arg) => page.waitForFunction(f, { timeout: 600_000 }, arg);
const ready = () => until(() => document.querySelector(".dash")?.dataset.state === "ready");
const count = (sel) => page.$$eval(sel, (es) => es.length);
const setCode = (code) =>
  page.$eval(".dash-src textarea", (t, code) => {
    t.value = code;
    t.dispatchEvent(new Event("input"));
  }, code);
// Run, then wait for the worker's "done" (the console's time) and the panes
async function run() {
  await page.click(".dash-run");
  await until(() => document.querySelector(".dash")?.dataset.state === "ready" && /\(\d+\.\d+ s\)/.test(document.querySelector(".dash-console").textContent));
  await wait(200);
}
const ok = [];
const failed = [];
const check = (name, f) => f().then(() => ok.push(name), (e) => failed.push(`${name}: ${e.message}`));

// the root /dash is a page of its own (not the 404 page) that opens the newest version's dash
assert.equal((await fetch(`${origin}/dash`)).status, 200, "no root /dash");
await page.goto(`${origin}/dash`);
await page.waitForSelector(".dash-run", { timeout: 60_000 });
assert.equal(new URL(page.url()).pathname, `/${VERSION}/dash`);
await ready();
const example = await page.$eval(".dash-src textarea", (t) => t.value);

await check("panes fill", async () => {
  await run();
  for (const sel of [".dash-calls tbody tr", ".dash-ins-name", ".dash-shot", ".dash-dem-row[data-mech]", ".dash-dec-row[data-shot]"])
    assert.ok((await count(sel)) > 0, `no rows: ${sel}`);
});

await check("a fault lights its instruction, line and detectors", async () => {
  const fault = '.dash-shot-detail tr[data-fault]:not([data-mech="-1"])';
  await page.click(fault);
  const site = await page.$eval(`${fault} td`, (td) => +td.textContent);
  const lit = await page.evaluate(() => ({
    ins: document.querySelectorAll(".dash-ins-name.lit").length,
    line: [...document.querySelectorAll(".dash-nums [data-line].lit")].map((e) => +e.dataset.line),
    dets: document.querySelectorAll(".dash-shot.cur i.lit[data-det]").length,
    dim: document.querySelectorAll(".dim").length,
  }));
  assert.ok(lit.ins > 0 && lit.dets > 0 && lit.dim > 0, JSON.stringify({ site, ...lit }));
  assert.deepEqual(lit.line, [6], JSON.stringify(lit)); // the surface(3).memory(3) line
});

await check("a pane collapses and resizes", async () => {
  const h = (title) => page.$eval(`.dash-pane[data-pane="${title}"]`, (e) => e.getBoundingClientRect().height);
  const before = await h("Console");
  await page.click('.dash-pane[data-pane="Console"] .dash-title');
  assert.ok((await h("Console")) < before / 2, "Console did not collapse");
  await page.click('.dash-pane[data-pane="Console"] .dash-title');
  const circuit = await h("Circuit");
  const bar = await page.$eval('.dash-pane[data-pane="Circuit"] + .dash-drag', (e) => {
    const r = e.getBoundingClientRect();
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  });
  await page.mouse.move(bar.x, bar.y);
  await page.mouse.down();
  await page.mouse.move(bar.x, bar.y + 120, { steps: 6 });
  await page.mouse.up();
  assert.ok(Math.abs((await h("Circuit")) - circuit - 120) < 8, `Circuit ${circuit} -> ${await h("Circuit")}`);
});

await check("a share link reopens the code", async () => {
  const code = example + "# shared\n";
  await setCode(code);
  await page.click(".dash-share");
  await until(() => document.querySelector(".dash-share").dataset.link);
  // the link opens the newest dash: the root /dash, its hash kept through the redirect
  const link = await page.$eval(".dash-share", (b) => b.dataset.link);
  assert.match(link, /^http:\/\/127\.0\.0\.1:\d+\/dash#[A-Za-z0-9_-]+$/);
  const other = await browser.newPage();
  await other.goto(link);
  await other.waitForFunction((c) => document.querySelector(".dash-src textarea")?.value === c, { timeout: 60_000 }, code);
  await other.close();
  await setCode(example);
});

await check("an old or broken link opens with a mark or the example", async () => {
  let other = await browser.newPage();
  await other.goto(`${origin}/dash#${await encode("print(1)\n", "0.9")}`);
  await other.waitForFunction(() => document.querySelector(".dash-src textarea")?.value === "print(1)\n", { timeout: 60_000 });
  assert.equal(await other.$eval(".dash-made", (e) => e.textContent), "made on 0.9");
  await other.close();
  other = await browser.newPage(); // a new page: a hash change alone does not load the page again
  await other.goto(`${origin}/${VERSION}/dash#%%%`);
  await other.waitForSelector(".dash-src textarea");
  await wait(500);
  assert.equal(await other.$eval(".dash-src textarea", (t) => t.value), example);
  assert.equal(await other.$(".dash-made"), null);
  await other.close();
});

await check("a long, wide program draws few cells", async () => {
  // 64 qubits, 300 ticks: 19,200 records a shot; 8 calls pass the 50 MB cap, so the last calls lose their parts
  await setCode(`from qliff import Circuit
from qliff.noise import Depolarize
c = Circuit(64)
for _ in range(300):
    c.H(*range(64)).M(*range(64)).tick()
for k in range(8):
    c.noise(Depolarize(0.001)).sample(1000, seed=k)
`);
  await run();
  const cells = await page.evaluate(() => [document.querySelectorAll(".dash-shot i").length, document.querySelectorAll(".dash-shot-detail .dash-row i").length]);
  assert.ok(cells.every((n) => n > 0 && n < 10_000), `cells drawn: ${cells}`);
});

await check("a call past the size cap still shows", async () => {
  errors.length = 0;
  await page.click('.dash-calls tr[data-call="7"]');
  await wait(300);
  assert.ok(await page.$('.dash-pane[data-pane="Circuit"] .dash-title'), "no Circuit pane");
  assert.match(await page.$eval('.dash-pane[data-pane="Shots"]', (e) => e.textContent), /size/);
  assert.deepEqual(errors, []);
});

await check("a run that prints forever keeps a short console, and Stop ends it", async () => {
  await setCode("while True:\n    print(1)\n");
  await page.click(".dash-run");
  await until(() => document.querySelector(".dash")?.dataset.state === "running");
  await wait(3000);
  const kept = await page.$eval(".dash-console", (e) => e.textContent.length);
  assert.ok(kept > 0 && kept <= 210_000, `console holds ${kept} characters`);
  await page.click(".dash-stop");
  await ready();
});

await check("Stop ends a run that never ends", async () => {
  await setCode("while True:\n    pass\n");
  await page.click(".dash-run");
  await until(() => document.querySelector(".dash")?.dataset.state === "running");
  await wait(1000);
  await page.click(".dash-stop");
  await ready();
  await setCode(example);
  await run();
  assert.ok((await count(".dash-calls tbody tr")) === 4, "the example after Stop did not fill the calls");
});

await check("a program that raises keeps its calls", async () => {
  await setCode(`from qliff import Circuit
from qliff.noise import Depolarize
Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Depolarize(0.01)).sample(100, seed=1)
raise ValueError("boom")
`);
  await run();
  assert.match(await page.$eval(".dash-console", (e) => e.textContent), /ValueError: boom/);
  assert.equal(await count(".dash-calls tbody tr"), 1);
});

await check("no calls, no panes", async () => {
  await setCode("x = 1 + 1\n");
  await run();
  assert.match(await page.$eval('.dash-pane[data-pane="Calls"]', (e) => e.textContent), /No sample or decode calls/);
});

await browser.close();
server.close();
console.log(`dash: ${ok.length} checks pass (${ok.join("; ")})`);
if (failed.length) {
  console.error(`dash: ${failed.length} fail\n${failed.join("\n")}`);
  process.exitCode = 1;
}
