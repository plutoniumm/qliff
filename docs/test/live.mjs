// Every Run button of the built docs, pressed in Chromium: each ```python run block runs in the page's Pyodide worker.
// It fails when a block raises, cannot load qliff, or takes past LIVE_LIMIT seconds (default 120), and lists the
// blocks whose browser output differs from the build's. LIVE_JOBS pages at once (default 4); LIVE_PAGES=a,b limits it.
//   npm run build && node test/live.mjs
import { createServer } from "node:http";
import { readFileSync, readdirSync } from "node:fs";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer";

const here = fileURLToPath(new URL(".", import.meta.url));
const VERSION = process.env.DOCS_VERSION || JSON.parse(readFileSync(join(here, "..", "versions.json"), "utf8")).versions[0];
const DIST = normalize(join(here, "..", ".vitepress", "dist", VERSION));
const BASE = `/${VERSION}/`;
const LIMIT = 1000 * (Number(process.env.LIVE_LIMIT) || 120);
const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".whl": "application/zip" };

const server = createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, "http://x").pathname);
  const file = join(DIST, path.slice(BASE.length));
  for (const f of [file, file + ".html", join(file, "index.html")]) {
    try {
      const body = await readFile(f);
      res.writeHead(200, { "content-type": MIME[extname(f)] ?? "application/octet-stream" });
      return res.end(body);
    } catch {}
  }
  res.writeHead(404);
  res.end();
}).listen(0, "127.0.0.1");
await new Promise((r) => server.once("listening", r));
const site = `http://127.0.0.1:${server.address().port}${BASE}`;

const html = (sub = "") => readdirSync(join(DIST, sub), { withFileTypes: true }).flatMap((d) =>
  d.isDirectory() ? (d.name === "assets" ? [] : html(join(sub, d.name))) : d.name.endsWith(".html") ? [join(sub, d.name)] : []);
const only = process.env.LIVE_PAGES?.split(",");
const pages = html().filter((p) => readFileSync(join(DIST, p), "utf8").includes('class="live-run"'))
  .map((p) => p.slice(0, -5)).filter((p) => !only || only.includes(p));

const DONE = /\((\d+\.\d+) s in your browser\)$|Could not load qliff/;
const FAILED = /Traceback \(most recent call last\)|File "<example>"|Could not load qliff/;

async function check(browser, path) {
  const page = await browser.newPage();
  const open = () => page.goto(site + path, { waitUntil: "load" });
  await open();
  const n = await page.$$eval(".live-run", (b) => b.length);
  const rows = [];
  for (let i = 0; i < n; i++) {
    await page.evaluate((i) => document.querySelectorAll(".live-run")[i].click(), i);
    try {
      await page.waitForFunction((i, done) => new RegExp(done).test(document.querySelectorAll(".live-python")[i].querySelector(".live-out")?.textContent ?? ""),
        { timeout: LIMIT, polling: 200 }, i, DONE.source);
    } catch {
      rows.push({ page: path, block: i + 1, status: "timeout" });
      await open(); // the worker is stuck on it: a new page, a new worker
      continue;
    }
    const { out, want } = await page.evaluate((i) => {
      const b = document.querySelectorAll(".live-python")[i];
      return { out: b.querySelector(".live-out pre").textContent, want: b.querySelector(".language-output:not(.live-out) pre")?.textContent ?? "" };
    }, i);
    const s = out.match(DONE)[1];
    const got = out.replace(DONE, "").trim();
    rows.push({ page: path, block: i + 1, s: s && +s, status: FAILED.test(out) ? "failed" : got === want.trim() ? "same" : "differs", ...(got === want.trim() ? {} : { out: got.slice(-600), want: want.trim().slice(-600) }) });
  }
  await page.close();
  return rows;
}

const profile = await mkdtemp(join(here, "..", "node_modules", ".live-profile-"));
const browser = await puppeteer.launch({ userDataDir: profile, protocolTimeout: LIMIT + 60_000 });
const rows = [];
const queue = [...pages];
await Promise.all(Array.from({ length: Math.min(Number(process.env.LIVE_JOBS) || 4, queue.length) }, async () => {
  for (let p; (p = queue.shift());) rows.push(...(await check(browser, p)));
}));
await browser.close();
await rm(profile, { recursive: true, force: true });
server.close();

rows.sort((a, b) => a.page.localeCompare(b.page) || a.block - b.block);
for (const r of rows) console.log(JSON.stringify(r));
const count = (s) => rows.filter((r) => r.status === s).length;
console.log(`${rows.length} blocks on ${pages.length} pages: ${count("same")} same as the build, ${count("differs")} differ, ${count("failed")} failed, ${count("timeout")} past ${LIMIT / 1000} s`);
if (count("failed") || count("timeout")) process.exitCode = 1;
