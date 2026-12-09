// Start time of the built docs/try.md in Chromium: a cold visit (empty profile), then a cached one (the service
// worker's cache), each with one Run. It fails when a cold visit takes more than 10 MB from the network for the
// Pyodide part (every target's bytes as served, headers included), and prints the bytes the worker got of each part.
//   ./do pyodide && npm run build && node test/try.mjs
import { createServer } from "node:http";
import { readFileSync, statSync } from "node:fs";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer";

const here = fileURLToPath(new URL(".", import.meta.url));
// the version config.mts builds: its folder of the dist, and the base the pages are built for
const VERSION = process.env.DOCS_VERSION || JSON.parse(readFileSync(join(here, "..", "versions.json"), "utf8")).versions[0];
const DIST = normalize(join(here, "..", ".vitepress", "dist", VERSION));
const BASE = `/${VERSION}/`;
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
const url = `http://127.0.0.1:${server.address().port}${BASE}try`;

// the network bytes of the Pyodide part, over every target (page, worker, service worker); a response the service
// worker answers is counted where the service worker fetched it
const PART = /cdn\.jsdelivr\.net\/pyodide\/|\/(qliff\.whl|qliff\.json|python_stdlib\.zip|qliff-worker\.js|qliff-sw\.js)/;
let wire = 0;
const got = new Map();
async function watch(target) {
  const s = await target.createCDPSession().catch(() => null);
  if (!s) return;
  const urls = new Map();
  s.on("Network.responseReceived", (e) => !e.response.fromServiceWorker && urls.set(e.requestId, e.response.url));
  s.on("Network.loadingFinished", (e) => {
    const url = urls.get(e.requestId);
    if (url && PART.test(url)) (wire += e.encodedDataLength), got.set(url.split("/").pop(), e.encodedDataLength);
  });
  await s.send("Network.enable").catch(() => {});
}

async function visit(browser) {
  wire = 0;
  got.clear();
  const page = await browser.newPage();
  const t = performance.now();
  await page.goto(url);
  await page.waitForFunction(() => window.qliffTry, { timeout: 600_000 });
  const ready = performance.now() - t;
  const { ms, sizes } = await page.evaluate(() => window.qliffTry);
  const r = performance.now();
  await page.click(".try-run");
  await page.waitForFunction(() => /\(\d+\.\d+ s\)/.test(document.querySelector(".try-out").textContent), { timeout: 600_000 });
  const run = performance.now() - r;
  const out = await page.$eval(".try-out", (e) => e.textContent);
  const cached = await page.evaluate(async () => (await (await caches.open("qliff-try-pyodide-0.29.5")).keys()).map((r) => r.url.split("/").pop()));
  await page.close();
  const kb = (name) => Math.round(sizes.filter(([u]) => name.test(u)).reduce((a, [, body]) => a + body, 0) / 1e3);
  // the worker's and the service worker's own scripts, at full size when no target showed them
  for (const f of ["qliff-worker.js", "qliff-sw.js"]) if (!got.has(f)) wire += statSync(join(DIST, f)).size;
  return {
    network_bytes: wire, network: Object.fromEntries(got),
    page_to_ready_s: +(ready / 1e3).toFixed(2), worker_load_s: +(ms / 1e3).toFixed(2), run_s: +(run / 1e3).toFixed(2),
    pyodide_core_kB: kb(/pyodide\.(js|asm\.js|asm\.wasm)$|python_stdlib|pyodide-lock/), numpy_kB: kb(/numpy-/),
    qliff_wheel_kB: kb(/qliff\.whl\?/), files_in_cache: cached, out,
  };
}

// three fresh profiles: a cold visit, then a cached one, in each
const runs = [];
for (let i = 0; i < 3; i++) {
  const profile = await mkdtemp(join(here, "..", "node_modules", ".try-profile-"));
  const browser = await puppeteer.launch({ userDataDir: profile });
  browser.on("targetcreated", watch);
  runs.push({ cold: await visit(browser), cached: await visit(browser) });
  await browser.close();
  await rm(profile, { recursive: true, force: true });
}
const median = (xs) => xs.sort((a, b) => a - b)[1];
const times = (k) => Object.fromEntries(["page_to_ready_s", "worker_load_s", "run_s"].map((t) => [t, median(runs.map((r) => r[k][t]))]));
console.log(JSON.stringify({ cold_median: times("cold"), cached_median: times("cached"), last: runs[2] }, null, 1));
const over = runs.map((r) => r.cold.network_bytes).filter((b) => b > 10_000_000);
if (over.length) {
  console.error(`docs/try.md: a cold visit took ${over[0]} bytes from the network for Pyodide, over 10000000`);
  process.exitCode = 1;
}
server.close();
