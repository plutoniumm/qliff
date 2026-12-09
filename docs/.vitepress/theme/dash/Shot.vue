<script setup lang="ts">
// The shown shot: the faults it fired, its record flips and leaks, its Pauli frame on each qubit at each tick, and
// the state of each correlated-noise chain.
import { computed } from 'vue'
import { cut, faultsOf, insText, upto, useWindow, type View } from './bits'
import { KIND, pauli, piece } from './colors'

const props = defineProps<{ v: View; shot: number; look: (key: string) => string }>()
const emit = defineEmits<{ select: [string] }>()
const s = computed(() => props.shot)
const faults = computed(() => faultsOf(props.v, s.value))
const flips = computed(() => {
  const out: [number, number][] = [] // [flip index, record]
  for (let j = props.v.flipPtr[s.value]; j < props.v.flipPtr[s.value + 1]; j++) out.push([j, props.v.flips[2 * j + 1]])
  return out
})
const leaks = computed(() => {
  const out: [number, number, number, number][] = [] // [leak index, qubit, from instruction, back instruction]
  const L = props.v.leaks
  for (let j = props.v.leakPtr[s.value]; j < props.v.leakPtr[s.value + 1]; j++) out.push([j, L[4 * j + 1], L[4 * j + 2], L[4 * j + 3]])
  return out
})
const qubits = computed(() => props.v.call.qubits as number)
const wq = computed(() => (qubits.value + 7) >> 3)

// the color of the frame on qubit q at mark m: its Pauli, the leak color while the qubit is out, else none
function frame(m: number, q: number): string {
  const tick = props.v.ticks[m] ?? Infinity
  for (const [, lq, from, back] of leaks.value) if (lq === q && from <= tick && (back < 0 || tick < back)) return KIND.leak
  const i = (s.value * props.v.marks + m) * wq.value + (q >> 3)
  const x = (props.v.fx[i] >> (q & 7)) & 1
  const z = (props.v.fz[i] >> (q & 7)) & 1
  return x && z ? KIND.Y : x ? KIND.X : z ? KIND.Z : ''
}
const ins = (i: number) => (i >= 0 ? insText(props.v.call.instructions[i]) : 'end')
// the frame and chain grids scroll on their own and draw only the ticks in view (28 px of qubit numbers first)
const x = useWindow(() => props.v.marks, 10, 'x')
const ticks = computed(() => upto(cut(x.pos.value, x.span.value, 28, props.v.marks)))
</script>

<template>
  <div v-if="!v.truth" class="dash-empty">No truth kept for this call.</div>
  <div v-else class="dash-shot-detail">
    <table class="dash-table">
      <thead>
        <tr><th>site</th><th>instruction</th><th>piece</th><th>Pauli</th><th>mech</th></tr>
      </thead>
      <tbody>
        <tr v-for="[j, site, , m, p] in faults" :key="j" :class="look(`fault:${j}`)" :data-fault="j" :data-mech="m" @click="emit('select', `fault:${j}`)">
          <td class="num">{{ site }}</td>
          <td>{{ ins(v.call.sites[site][1]) }}</td>
          <td><i class="dash-swatch" :style="{ background: piece(v.call.sites[site][0]) }" />{{ v.call.pieces[v.call.sites[site][0]] }}</td>
          <td class="dash-pauli">
            <b v-for="(c, k) in p || '?'" :key="k" :style="{ color: pauli(c) === 'transparent' ? 'var(--vp-c-text-3)' : pauli(c) }">{{ c }}</b>
          </td>
          <td class="num">{{ m >= 0 ? m : '' }}</td>
        </tr>
        <tr v-if="!faults.length"><td colspan="5" class="dash-empty">No faults.</td></tr>
      </tbody>
    </table>
    <table v-if="flips.length" class="dash-table">
      <thead>
        <tr><th>record</th><th>flipped</th><th>mech</th></tr>
      </thead>
      <tbody>
        <tr v-for="[j, r] in flips" :key="j" :class="look(`flip:${j}`)" @click="emit('select', `flip:${j}`)">
          <td class="num">{{ r }}</td>
          <td><i class="dash-swatch" :style="{ background: KIND.flip }" /></td>
          <td class="num">{{ v.ofFlip[r] >= 0 ? v.ofFlip[r] : '' }}</td>
        </tr>
      </tbody>
    </table>
    <table v-if="leaks.length" class="dash-table">
      <thead>
        <tr><th>qubit</th><th>leaked at</th><th>back at</th></tr>
      </thead>
      <tbody>
        <tr v-for="[j, q, from, back] in leaks" :key="j" :class="look(`leak:${j}`)" @click="emit('select', `leak:${j}`)">
          <td class="num"><i class="dash-swatch" :style="{ background: KIND.leak }" />{{ q }}</td>
          <td>{{ ins(from) }}</td>
          <td>{{ back >= 0 ? ins(back) : '' }}</td>
        </tr>
      </tbody>
    </table>
    <template v-if="v.marks">
      <div class="dash-grid-title">frame: qubits by tick</div>
      <div :ref="(e: any) => (x.el.value = e)" class="dash-ticks" @scroll="x.read">
        <div :style="{ width: `${28 + v.marks * 10}px` }">
          <div v-for="q in qubits" :key="q" class="dash-row">
            <span class="n">{{ q - 1 }}</span>
            <span :style="{ width: `${(ticks[0] ?? 0) * 10}px` }" />
            <i v-for="m in ticks" :key="m" :style="{ background: frame(m, q - 1) }" />
          </div>
          <template v-if="v.chains">
            <div class="dash-grid-title">chains: state by tick</div>
            <div v-for="c in v.chains" :key="c" class="dash-row">
              <span class="n">{{ c - 1 }}</span>
              <span :style="{ width: `${(ticks[0] ?? 0) * 10}px` }" />
              <i
                v-for="m in ticks"
                :key="m"
                :class="{ one: v.states[(s * v.marks + m) * v.chains + c - 1] }"
                :title="String(v.states[(s * v.marks + m) * v.chains + c - 1])"
              />
            </div>
          </template>
        </div>
      </div>
    </template>
  </div>
</template>
