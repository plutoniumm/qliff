<script setup lang="ts">
// The call's detector error model: one row per mechanism, a mark where the shown shot fired it, its probability,
// detectors and observables.
import { computed } from 'vue'
import { firedOf, useWindow, type View } from './bits'

const props = defineProps<{ v: View; shot: number; look: (key: string) => string }>()
const emit = defineEmits<{ select: [string] }>()
const H = 18
const { el, read, first, last } = useWindow(() => props.v.mechs.length, H)
const fired = computed(() => firedOf(props.v, props.shot))
const rows = () => Array.from({ length: last() - first() }, (_, k) => k + first())
</script>

<template>
  <div v-if="!v.mechs.length" class="dash-empty">No error model for this call.</div>
  <div v-else ref="el" class="dash-dem" @scroll="read">
    <div class="dash-dem-row head"><span class="num">#</span><span>fired</span><span class="num">p</span><span>detectors</span><span>observables</span></div>
    <div :style="{ height: `${v.mechs.length * H}px`, paddingTop: `${first() * H}px` }">
      <div v-for="m in rows()" :key="m" :class="['dash-dem-row', look(`mech:${m}`)]" :data-mech="m" @click="emit('select', `mech:${m}`)">
        <span class="num">{{ m }}</span>
        <span><i v-if="fired.has(m)" class="dash-dot" /></span>
        <span class="num">{{ v.mechs[m][0].toExponential(1) }}</span>
        <span class="dets">{{ v.mechs[m][1].join(' ') }}</span>
        <span class="obss">{{ v.mechs[m][2].join(' ') }}</span>
      </div>
    </div>
  </div>
</template>
