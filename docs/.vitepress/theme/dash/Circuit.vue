<script setup lang="ts">
// The circuit by layers: a column per layer, a cell per instruction, and under it a mark per noise site in its
// piece's step. A site the shown shot fired takes its Pauli's colors, a half per qubit.
import { computed } from 'vue'
import { faultsOf, insText, useWindow, type View } from './bits'
import { pauli, piece } from './colors'

const props = defineProps<{ v: View; shot: number; look: (key: string) => string }>()
const emit = defineEmits<{ select: [string] }>()
const W = 124 // a column's width, px

const cols = computed(() => {
  const layers: number[][] = props.v.call.layers ?? []
  return props.v.sitesOf.has(-1) ? [...layers, [-1]] : layers // sites at the very end: a last column
})
// an instruction whose ops span layers shows its sites once, in its first layer
const home = computed(() => {
  const at = new Map<number, number>()
  cols.value.forEach((col, k) => col.forEach((i) => at.has(i) || at.set(i, k)))
  return at
})
const fired = computed(() => {
  const by = new Map<number, [number, string]>() // site -> [fault, Pauli]
  for (const [j, site, , , p] of faultsOf(props.v, props.shot)) by.set(site, [j, p])
  return by
})
const { el, read, first, last } = useWindow(() => cols.value.length, W, 'x')

function fill(p: string) {
  return p.length === 2 ? `linear-gradient(90deg, ${pauli(p[0])} 50%, ${pauli(p[1])} 50%)` : pauli(p)
}
</script>

<template>
  <div ref="el" class="dash-circuit" @scroll="read">
    <div class="dash-layers" :style="{ width: `${cols.length * W}px`, paddingLeft: `${first() * W}px` }">
      <div v-for="(col, k) in cols.slice(first(), last())" :key="first() + k" class="dash-layer" :style="{ width: `${W}px` }">
        <div class="dash-layer-n">{{ col[0] === -1 ? 'end' : first() + k }}</div>
        <div v-for="i in col" :key="i" class="dash-ins">
          <div v-if="i >= 0" :class="['dash-ins-name', look(`ins:${i}`)]" :data-ins="i" @click="emit('select', `ins:${i}`)">
            {{ insText(v.call.instructions[i]) }}
          </div>
          <div class="dash-sites">
            <span
              v-for="s in home.get(i) === first() + k ? v.sitesOf.get(i) ?? [] : []"
              :key="s"
              :class="['dash-site', fired.has(s) ? look(`fault:${fired.get(s)![0]}`) : look(`site:${s}`), { hit: fired.has(s) }]"
              :style="{ background: fired.has(s) ? fill(fired.get(s)![1]) : piece(v.call.sites[s][0]) }"
              :title="v.call.pieces[v.call.sites[s][0]]"
              :data-site="s"
              @click="emit('select', fired.has(s) ? `fault:${fired.get(s)![0]}` : `site:${s}`)"
            />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
