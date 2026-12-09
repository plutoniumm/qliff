<script setup lang="ts">
// A ```python run block (run.mjs): its code and the build's output, then a Run button that runs the code in the page's
// one Pyodide worker (./worker.ts) and shows what it prints under the block.
import { computed, ref } from 'vue'
import { load, run as exec } from './worker'

const props = defineProps<{ code: string }>()
const out = ref('')
const state = ref<'idle' | 'loading' | 'running' | 'done'>('idle')
const label = { idle: 'Run', loading: 'Loading qliff…', running: 'Running…', done: 'Run again' }
// aria-disabled, not disabled: a disabled button drops keyboard focus
const busy = computed(() => state.value === 'loading' || state.value === 'running')

async function run() {
  if (busy.value) return
  out.value = ''
  state.value = 'loading'
  try {
    await load()
  } catch (e) {
    out.value = `Could not load qliff: ${(e as Error).message}\n`
    state.value = 'idle'
    return
  }
  state.value = 'running'
  const ms = await exec(decodeURIComponent(props.code), (text) => (out.value += text))
  out.value += `(${(ms / 1000).toFixed(2)} s in your browser)`
  state.value = 'done'
}
</script>

<template>
  <div class="live-python">
    <slot />
    <button type="button" class="live-run" :aria-disabled="busy" :aria-busy="busy" @click="run">{{ label[state] }}</button>
    <div v-if="out" class="language-output live-out">
      <span class="lang">browser</span>
      <pre role="status"><code>{{ out }}</code></pre>
    </div>
  </div>
</template>

<style>
.live-run { margin: 0 0 16px; padding: 4px 16px; border-radius: 6px; font-size: 14px; font-weight: 500;
  background: var(--vp-c-brand-1); color: var(--vp-c-white); }
.live-run:hover { background: var(--vp-c-brand-2); }
.live-run:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.live-run[aria-disabled='true'] { opacity: 0.6; cursor: progress; }
.live-out pre { white-space: pre-wrap; }
</style>
