<script setup lang="ts">
// Each decoder's guess against the truth, per kept shot: the observables that flipped, what each decoder said, and
// its miss.
import { useWindow, bit, type View } from './bits'

const props = defineProps<{ v: View; decodes: any[]; shot: number; look: (key: string) => string }>()
const emit = defineEmits<{ select: [string, number] }>()
const H = 16
const { el, read, first, last } = useWindow(() => props.v.kept, H)
const rows = () => Array.from({ length: last() - first() }, (_, k) => k + first())
const k = () => Array.from({ length: props.v.w.observables }, (_, i) => i)
const pred = (d: any) => new Uint8Array(d.predictions ?? new ArrayBuffer(0))
// the truth the decoders read: their own shots' observables (on a "separate run" the sample call's kept rows are
// other shots)
const truth = () => (props.decodes[0]?.observables ? new Uint8Array(props.decodes[0].observables) : props.v.obs)
const miss = (d: any, s: number) => (new Uint8Array(d.fails ?? new ArrayBuffer(0))[s] ?? 0) & 1
</script>

<template>
  <div v-if="!decodes.length" class="dash-empty">No decoder read these shots.</div>
  <div v-else ref="el" class="dash-decoder" @scroll="read">
    <div class="dash-dec-row head">
      <span class="n">shot</span><span class="bits">truth</span>
      <template v-for="d in decodes" :key="d.id"><span class="bits">{{ d.decoder }}</span><span class="miss">miss</span></template>
    </div>
    <div :style="{ height: `${v.kept * H}px`, paddingTop: `${first() * H}px` }">
      <div
        v-for="s in rows()"
        :key="s"
        :class="['dash-dec-row', look(`shot:${s}`), { cur: s === shot }]"
        :data-shot="s"
        @click="emit('select', `shot:${s}`, s)"
      >
        <span class="n">{{ s }}</span>
        <span class="bits"><i v-for="o in k()" :key="o" :class="{ obs: bit(truth(), v.w.observables, s, o) }" /></span>
        <template v-for="d in decodes" :key="d.id">
          <span class="bits"><i v-for="o in k()" :key="o" :class="{ obs: s < d.kept && bit(pred(d), d.width, s, o) }" /></span>
          <span class="miss"><b v-if="s < d.kept && miss(d, s)" :class="['fail', s === shot ? look(`miss:${d.id}`) : '']">✗</b></span>
        </template>
      </div>
    </div>
  </div>
</template>
