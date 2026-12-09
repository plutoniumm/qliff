<script setup lang="ts">
// The dash (docs/dash.md): any qliff program, run in the docs' Pyodide worker (public/qliff-worker.js) with the
// capture (capture.py) first, and what each sample and decode call it made holds, in panes that point at each other.
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { useData, withBase } from 'vitepress'
import site from '../../../versions.json'
import capture from './capture.py?raw'
import { decode, encode } from './share'
import { faultsOf, view } from './bits'
import { related } from './links'
import { piece } from './colors'
import Calls from './Calls.vue'
import Circuit from './Circuit.vue'
import Console from './Console.vue'
import Decoder from './Decoder.vue'
import Dem from './Dem.vue'
import Editor from './Editor.vue'
import Pane from './Pane.vue'
import Shot from './Shot.vue'
import Shots from './Shots.vue'
import Split from './Split.vue'
import './dash.css'

const EXAMPLE = `from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Readout

# a distance-3 surface code memory, 3 rounds, both bases at once
exp = surface(3).memory(3).noise(Depolarize(0.01) + Readout(0.01))
shots = exp.sample(5_000, seed=1)
print("logical failures per basis:", mwpm(shots).fails)
`

// the capture loads once per worker, as module dash_capture, then each run starts it afresh
const PRELUDE = `import sys as _s, types as _t
if "dash_capture" not in _s.modules:
    _m = _t.ModuleType("dash_capture")
    exec(compile(${JSON.stringify(capture)}, "dash_capture.py", "exec"), _m.__dict__)
    _s.modules["dash_capture"] = _m
    del _m
import dash_capture as _c
_c.reset()
_c.install({})
__dash_payload__ = _c.payload
del _s, _t, _c`

// this page's docs version (its base, /1.0/), or the newest under `vitepress dev`
const base = useData().site.value.base
const version = base.split('/').filter(Boolean)[0] ?? site.versions[0]
// the site root, where dash.html opens the newest version's dash (config.mts)
const root = base.endsWith(`/${version}/`) ? base.slice(0, -version.length - 1) : base
const code = ref(EXAMPLE)
const out = ref('')
const state = ref<'idle' | 'loading' | 'ready' | 'running'>('idle')
const label = { idle: 'Run', loading: 'Loading', ready: 'Run', running: 'Running' }
const payload = shallowRef<any>(null)
const selected = ref<string | null>(null) // the picked item's key, as "ins:4" (links.ts)
const current = ref<number | null>(null) // the sample call the panes show
const shot = ref(0) // the shot the panes show
const calls = computed<any[]>(() => payload.value?.calls ?? [])
const v = computed(() => (current.value == null ? null : view(calls.value[current.value])))
const decodes = computed(() => calls.value.filter((c) => c.kind === 'decode' && c.of === current.value))
const links = computed(() =>
  selected.value && v.value ? related(v.value, calls.value, decodes.value, shot.value, selected.value) : null,
)
// the class of an item: the picked one, what it comes from or leads to, or the rest (dimmed). A picked call lights
// its line only, and dims nothing.
function look(key: string): string {
  const k = selected.value
  if (!k) return ''
  if (key === k) return 'sel'
  const lit = !!links.value && (links.value.causes.has(key) || links.value.consequences.has(key))
  return lit ? 'lit' : k.startsWith('call:') ? '' : 'dim'
}
const lines = computed(() => {
  const out = new Set<number>()
  for (const k of links.value ? [...links.value.causes, ...links.value.consequences] : []) if (k.startsWith('line:')) out.add(+k.slice(5))
  return out
})
const selLine = computed(() => (selected.value?.startsWith('line:') ? +selected.value.slice(5) : null))
const n = (x: number) => x.toLocaleString('en-US')
const made = ref<string | null>(null) // the version a share link was made on, when it is not this one
const copied = ref(false)
const link = ref('') // the last share link
let worker: Worker | null = null
let queued = false

// the console keeps the last 200 kB and takes new output at most every 100 ms: a program that prints without end
// must not freeze the page before Stop
const CAP = 200_000
let pending = ''
let flushing = 0
function print(text: string) {
  pending += text
  if (pending.length > 2 * CAP) pending = pending.slice(-CAP)
  flushing ||= window.setTimeout(() => {
    out.value = (out.value + pending).slice(-CAP)
    pending = ''
    flushing = 0
  }, 100)
}

function start() {
  if (worker) return
  state.value = 'loading'
  worker = new Worker(withBase('/qliff-worker.js'))
  worker.onmessage = ({ data }) => {
    if (data.out) print(data.out)
    if (data.failed) print(`Could not load qliff: ${data.failed}\n`)
    if (data.ready) {
      state.value = 'ready'
      if (queued) send()
    }
    if (data.payload) payload.value = data.payload
    if ('done' in data) {
      print(`\n(${(data.done / 1000).toFixed(2)} s)\n`)
      state.value = 'ready'
    }
  }
}

function send() {
  queued = false
  state.value = 'running'
  out.value = pending = ''
  payload.value = null
  selected.value = null
  worker!.postMessage({ code: code.value, prelude: PRELUDE, collect: '__dash_payload__', fresh: true })
}

function run() {
  if (state.value === 'running') return
  if (state.value === 'ready') return send()
  queued = true
  start()
}

// a run that never ends: end its worker, and start the next one (its files come from the service worker's cache)
function stop() {
  worker?.terminate()
  worker = null
  queued = false
  print('\nStopped.\n')
  start()
}

// the first kept shot with a fault that reaches a detector, else shot 0
function busy(): number {
  const w = v.value
  if (!w) return 0
  for (let s = 0; s < w.kept; s++) if (faultsOf(w, s).some(([, , , m]) => m >= 0 && w.mechs[m][1].length)) return s
  return 0
}

watch(payload, (p) => {
  current.value = p?.calls.find((c: any) => c.kind === 'sample')?.id ?? null
  shot.value = busy()
})

function pick(id: number) {
  const c = calls.value[id]
  current.value = c.kind === 'decode' ? c.of ?? null : id
  shot.value = busy()
  selected.value = `call:${id}`
}

// a second click on the picked item lets it go
function select(key: string, s?: number) {
  const same = key === selected.value && (s == null || s === shot.value)
  if (s != null) shot.value = s
  selected.value = same ? null : key
}

// the link opens on the newest dash (the root's /dash), and the version it was made on rides along
async function share() {
  const hash = await encode(code.value, version)
  history.replaceState(null, '', '#' + hash)
  link.value = `${location.origin}${root}dash#${hash}`
  try {
    await navigator.clipboard.writeText(link.value)
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {}
}

function keys(e: KeyboardEvent) {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault()
    run()
  } else if (e.key === 'Escape') selected.value = null
}

onMounted(async () => {
  window.addEventListener('keydown', keys)
  const got = location.hash.length > 1 ? await decode(location.hash.slice(1)) : null
  if (got) {
    code.value = got.code
    if (got.v !== version) made.value = got.v
  }
  if ('serviceWorker' in navigator) {
    const registered = navigator.serviceWorker.register(withBase('/qliff-sw.js')).catch(() => {})
    // the worker's downloads go through the service worker only once it controls this page
    if (!navigator.serviceWorker.controller) {
      await registered
      await Promise.race([
        new Promise((r) => navigator.serviceWorker.addEventListener('controllerchange', r, { once: true })),
        new Promise((r) => setTimeout(r, 3000)),
      ])
    }
  }
  start()
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', keys)
  worker?.terminate()
})
</script>

<template>
  <div class="dash" :data-state="state">
    <div class="dash-bar">
      <button class="dash-run" :disabled="state === 'running'" @click="run">{{ label[state] }}</button>
      <button class="dash-stop" :disabled="state !== 'running'" @click="stop">Stop</button>
      <button class="dash-share" :data-link="link" @click="share">{{ copied ? 'Copied' : 'Share' }}</button>
      <span v-if="made" class="dash-made" :title="`This link was made on the ${made} docs`">made on {{ made }}</span>
    </div>
    <Split dir="row" :sizes="[35, 65]" name="main">
      <Split dir="col" :sizes="[50, 20, 30]" name="left">
        <Pane title="Code"><Editor v-model="code" :lit="lines" :sel="selLine" @select="(n: number) => select(`line:${n}`)" /></Pane>
        <Pane title="Console"><Console :text="out" /></Pane>
        <Pane title="Calls"><Calls v-if="payload" :calls="calls" :current="current" :look="look" @pick="pick" /></Pane>
      </Split>
      <Split dir="col" :sizes="[30, 35, 35]" name="right">
        <Pane title="Circuit">
          <template v-if="v" #note>
            <span v-if="v.call.basis">basis {{ v.call.basis }}</span>
            <template v-for="(name, i) in v.call.pieces ?? []" :key="i">
              <span v-if="(v.call.sites ?? []).some((x: number[]) => x[0] === i)"><i class="dash-swatch" :style="{ background: piece(i) }" />{{ name }}</span>
            </template>
          </template>
          <Circuit v-if="v && v.call.layers" :v="v" :shot="shot" :look="look" @select="select" />
        </Pane>
        <Pane title="Shots">
          <template v-if="v" #note>
            <span>{{ n(v.kept) }} of {{ n(v.call.shots) }} shots</span>
            <span v-for="m in v.call.capped" :key="m" class="dash-chip">{{ m }}</span>
          </template>
          <Shots v-if="v && v.call.tables" :v="v" :decodes="decodes" :shot="shot" :look="look" @select="select" />
        </Pane>
        <Split dir="row" :sizes="[40, 35, 25]" name="bottom">
          <Pane title="Shot">
            <template v-if="v" #note><span>shot {{ shot }}</span></template>
            <Shot v-if="v" :v="v" :shot="shot" :look="look" @select="select" />
          </Pane>
          <Pane title="DEM">
            <template v-if="v" #note><span>{{ n(v.mechs.length) }} mechanisms</span></template>
            <Dem v-if="v" :v="v" :shot="shot" :look="look" @select="select" />
          </Pane>
          <Pane title="Decoder"><Decoder v-if="v" :v="v" :decodes="decodes" :shot="shot" :look="look" @select="select" /></Pane>
        </Split>
      </Split>
    </Split>
  </div>
</template>
