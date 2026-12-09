# Try in the browser

This page runs qliff in your browser with [Pyodide](https://pyodide.org), Python built for WebAssembly. Nothing is
installed on your machine.

Edit the code and click **Run**:

<textarea v-model="code" spellcheck="false" rows="10" class="try-code"></textarea>

<button class="try-run" :disabled="state === 'loading' || state === 'running'" @click="run">{{ label[state] }}</button>

<pre class="try-out">{{ out }}</pre>

## Know the limits

The browser runs the same qliff with less room:

- One thread, so a run takes longer than on an installed qliff.
- No GPU, and nothing for `qliff tune` to tune.
- 4 GB of memory at most, since WebAssembly here is 32-bit.

## Know what loads

The page loads Pyodide 0.29, numpy, the qliff wheel and a trimmed Python standard library. Together they are
9.5 MB. `./do pyodide` refuses a build that takes them past 10 MB.

They load once the page is idle, unless your browser asks to save data or the connection is slow. Then the first
**Run** loads them. A service worker keeps them, so a second visit loads them from that cache.

## Build the browser wheel

`./do pyodide` builds the browser wheel and writes it to `docs/public/`. It needs `emcc`, `rustup` and `curl`. The
wheel's numpy has 32-bit index integers, so qliff turns indices with `qliff._util.intp` before numpy's index functions.

Every example's **Run** button on the other pages uses the same `docs/public/qliff-worker.js`: one worker per page,
cached by `docs/public/qliff-sw.js`. See [Build the docs](/developer#build-the-docs).

<script setup>
import { ref, onMounted } from 'vue'
import { load, run as exec } from './.vitepress/theme/worker'

const code = ref(`from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Readout

# a distance-3 surface code memory, 3 rounds, both bases at once
exp = surface(3).memory(3).noise(Depolarize(0.004) + Readout(0.01))
shots = exp.sample(20_000, seed=1)
print("logical failures per basis:", mwpm(shots).fails)
print("error mechanisms per basis:", {b: len(m) for b, m in exp.dem().mechanisms.items()})`)
const out = ref('')
const state = ref('idle')
const label = { idle: 'Run', loading: 'Loading…', ready: 'Run', running: 'Running…' }
let loading

// the page's one worker loads Pyodide, numpy and the wheel (.vitepress/theme/worker.ts); the page never waits on it
function start() {
  if (!loading) {
    state.value = 'loading'
    loading = load().then(
      (data) => {
        window.qliffTry = data
        state.value = 'ready'
      },
      (e) => {
        out.value += `Could not load qliff: ${e.message}\n`
        throw e
      },
    )
  }
  return loading
}

async function run() {
  await start()
  state.value = 'running'
  out.value = ''
  const ms = await exec(code.value, (text) => (out.value += text))
  out.value += `\n(${(ms / 1000).toFixed(2)} s)`
  state.value = 'ready'
}

// Pyodide (2.9 MB brotli), numpy (2.8 MB), the wheel (2.1 MB) and the docs' standard library (1.6 MB) total 9.5 MB,
// under the 10 MB that `./do pyodide` and docs/test/try.mjs hold them to: preload them once the page is idle, unless the reader
// asked to save data or the connection is slow (then the first Run loads them)
function preload() {
  const net = navigator.connection
  if (!(net && (net.saveData || /2g|3g/.test(net.effectiveType)))) start().catch(() => {})
}

onMounted(() => {
  const idle = window.requestIdleCallback ?? ((f) => setTimeout(f, 200))
  if (document.readyState === 'complete') idle(preload)
  else window.addEventListener('load', () => idle(preload), { once: true })
})
</script>

<style>
.try-code { width: 100%; font-family: var(--vp-font-family-mono); font-size: 13px; padding: 12px;
  border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg-soft); color: var(--vp-c-text-1); }
.try-run { margin: 8px 0; padding: 6px 18px; border-radius: 6px; background: var(--vp-c-brand-1); color: var(--vp-c-white); }
.try-run:disabled { opacity: 0.6; }
.try-out { white-space: pre-wrap; min-height: 4em; padding: 12px; border-radius: 8px; background: var(--vp-c-bg-soft); }
</style>
