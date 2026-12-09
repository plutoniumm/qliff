// Executed examples. A ```python run fence runs once per code hash, standalone in a fresh directory, under the
// active python (the env qliff1); its stdout and any image it saves there go under the block. warm() runs every
// uncached one in a pool before the build; a failing example fails it with page:line.
// Each one is also wrapped in <LivePython>, whose Run button runs it in the browser (Pyodide), unless its fence says
// nolive (```python run nolive): it needs a file, a package or a run time the browser does not have.
import { execFile, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { cpus } from 'node:os';
import { extname, join } from 'node:path';
import { promisify } from 'node:util';
import { createMarkdownRenderer, disposeMdItInstance } from 'vitepress';

export const PY = process.env.PYTHON || 'python';
const RUN = /^python\b.*\brun\b/;
const NOLIVE = /\bnolive\b/;
const MIME = { '.png': 'image/png', '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.gif': 'image/gif' };
const pexec = promisify(execFile);

// the fence's line in the file: VitePress parses the page with its frontmatter cut off
const line = (t, src, env) => t.map[0] + 1 + src.split('\n').length - (env.content ?? src).split('\n').length;

const pages = (dir, sub = '') => readdirSync(join(dir, sub), { withFileTypes: true }).flatMap((d) =>
  d.name.startsWith('.') || d.name === 'node_modules' ? []
    : d.isDirectory() ? pages(dir, join(sub, d.name))
      : d.name.endsWith('.md') ? [join(sub, d.name)] : []);

export function examples(docs, root) {
  const cache = join(docs, '.cache', 'run');
  mkdirSync(cache, { recursive: true });
  const env = {
    ...process.env, MPLBACKEND: 'Agg', MPLCONFIGDIR: join(docs, '.cache', 'mpl'),
    PYTHONPATH: [root, process.env.PYTHONPATH].filter(Boolean).join(':'),
  };
  // keyed by the code alone, so a qliff change does not rerun an example; rm -rf docs/.cache/run to refresh
  const file = (code) => join(cache, createHash('sha256').update(code).digest('hex').slice(0, 16) + '.json');

  // sync for a cache miss while rendering (an edit under `vitepress dev`), async for the warm pool
  function run(code, where, sync) {
    const dir = mkdtempSync(join(cache, 'cwd-'));
    const opts = { cwd: dir, env, encoding: 'utf8', maxBuffer: 1 << 26 };
    const done = (out) => {
      // images inline as data URIs; write them under public/ if pages get heavy
      const images = readdirSync(dir).filter((f) => MIME[extname(f)]).sort()
        .map((f) => `data:${MIME[extname(f)]};base64,${readFileSync(join(dir, f)).toString('base64')}`);
      writeFileSync(file(code), JSON.stringify({ out, images }));
      return { out, images };
    };
    const fail = (e) => {
      const n = [...String(e.stderr).matchAll(/File "<string>", line (\d+)/g)].pop();
      return new Error(`${where.page}:${where.line + (n ? +n[1] : 0)}: example failed\n${e.stderr || e.message}`);
    };
    const clean = () => rmSync(dir, { recursive: true, force: true });
    if (sync) {
      try { return done(execFileSync(PY, ['-c', code], opts)); } catch (e) { throw fail(e); } finally { clean(); }
    }
    return pexec(PY, ['-c', code], opts).then((r) => done(r.stdout), (e) => { throw fail(e); }).finally(clean);
  }

  async function warm() {
    const todo = new Map();
    const md = await createMarkdownRenderer(docs);
    for (const page of pages(docs)) {
      const src = readFileSync(join(docs, page), 'utf8'), env = {};
      for (const t of md.parse(src, env)) {
        if (t.type === 'fence' && RUN.test(t.info) && !existsSync(file(t.content))) todo.set(t.content, { page, line: line(t, src, env) });
      }
    }
    disposeMdItInstance(); // VitePress keeps one renderer: let the build make its own, with plugin()
    const queue = [...todo], errors = [];
    const jobs = Number(process.env.DOCS_JOBS) || Math.max(1, cpus().length >> 1);
    await Promise.all(Array.from({ length: Math.min(jobs, queue.length) }, async () => {
      for (let job; (job = queue.shift());) await run(job[0], job[1]).catch((e) => errors.push(e.message));
    }));
    if (errors.length) throw new Error(`${errors.length} example(s) failed\n\n${errors.join('\n\n')}`);
    return todo.size;
  }

  function plugin(md) {
    const fence = md.renderer.rules.fence;
    md.renderer.rules.fence = (tokens, idx, options, env, self) => {
      const t = tokens[idx];
      let html = fence(tokens, idx, options, env, self);
      if (RUN.test(t.info)) {
        const f = file(t.content);
        const r = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : run(t.content, { page: env.relativePath, line: line(t, readFileSync(join(docs, env.relativePath), 'utf8'), env) }, true);
        if (r.out) html += `<div class="language-output"><span class="lang">output</span><pre v-pre><code>${md.utils.escapeHtml(r.out)}</code></pre></div>`;
        html += r.images.map((src) => `<p><img src="${src}" alt="output of the example above"></p>`).join('');
      }
      return RUN.test(t.info) && !NOLIVE.test(t.info) ? `<LivePython code="${encodeURIComponent(t.content)}">${html}</LivePython>` : html;
    };
  }

  return { warm, plugin };
}
