<script setup lang="ts">
// One row per kept shot: its records (a flipped one in the flip color), detectors, observables, and each decoder's
// miss. A click on a row shows that shot; a click on a cell also picks that bit.
import { computed } from 'vue'
import { bit, cut, upto, useWindow, type View } from './bits'

const props = defineProps<{ v: View; decodes: any[]; shot: number; look: (key: string) => string }>()
const emit = defineEmits<{ select: [string, number] }>()
const H = 16 // a row's height, px
const { el, read, first, last } = useWindow(() => props.v.kept, H)
const x = useWindow(() => 0, 10, 'x', el) // the columns in view: each group draws only those
const range = (n: number) => Array.from({ length: n }, (_, i) => i)
// each group's width and where it starts: the shot number (36 px), then groups 8 px apart, a bit every 10 px
const groups = computed(() => {
  const { records: r, detectors: d, observables: o } = props.v.w
  const at = [44, 52 + r * 10, 60 + (r + d) * 10]
  return { r: [at[0], r], d: [at[1], d], o: [at[2], o] } as Record<string, [number, number]>
})
const cols = computed(() => {
  const c = (g: string) => upto(cut(x.pos.value, x.span.value, ...groups.value[g]))
  return { r: c('r'), d: c('d'), o: c('o') }
})
const pad = (k: number[]) => `${(k[0] ?? 0) * 10}px`
// the kept rows are the capture's own run on a "separate run": another set of shots than the decoders read
const misses = computed(() =>
  props.v.call.capped?.includes('separate run') ? [] : props.decodes.map((d) => new Uint8Array(d.fails ?? new ArrayBuffer(0))),
)

function flipped(s: number): Set<number> {
  const out = new Set<number>()
  for (let j = props.v.flipPtr[s]; j < props.v.flipPtr[s + 1]; j++) out.add(props.v.flips[2 * j + 1])
  return out
}
const here = (s: number, key: string) => (s === props.shot ? props.look(key) : '')
</script>

<template>
  <div ref="el" class="dash-shots" @scroll="read(); x.read()">
    <div class="dash-shots-head">
      <span class="n">shot</span>
      <span class="grp" :style="{ width: `${v.w.records * 10}px` }">records</span>
      <span class="grp" :style="{ width: `${v.w.detectors * 10}px` }">detectors</span>
      <span class="grp" :style="{ width: `${Math.max(v.w.observables * 10, 70)}px` }">observables</span>
      <span v-for="(d, k) in decodes" :key="d.id" v-show="misses[k]" class="grp miss">{{ d.decoder }}</span>
    </div>
    <div :style="{ height: `${v.kept * H}px`, paddingTop: `${first() * H}px` }">
      <div
        v-for="s in range(last() - first()).map((k) => k + first())"
        :key="s"
        :class="['dash-shot', look(`shot:${s}`), { cur: s === shot }]"
        :data-shot="s"
        @click="emit('select', `shot:${s}`, s)"
      >
        <span class="n">{{ s }}</span>
        <span v-for="f in [flipped(s)]" :key="0" class="bits" :style="{ width: `${v.w.records * 10}px`, paddingLeft: pad(cols.r) }">
          <i
            v-for="r in cols.r"
            :key="r"
            :class="[f.has(r) ? 'flip' : v.rec.length && bit(v.rec, v.w.records, s, r) ? 'one' : '', here(s, `rec:${r}`)]"
          />
        </span>
        <span class="bits" :style="{ width: `${v.w.detectors * 10}px`, paddingLeft: pad(cols.d) }">
          <i
            v-for="d in cols.d"
            :key="d"
            :class="[bit(v.det, v.w.detectors, s, d) ? 'det' : '', here(s, `det:${d}`)]"
            :data-det="d"
            @click.stop="emit('select', `det:${d}`, s)"
          />
        </span>
        <span class="bits" :style="{ width: `${Math.max(v.w.observables * 10, 70)}px`, paddingLeft: pad(cols.o) }">
          <i
            v-for="o in cols.o"
            :key="o"
            :class="[bit(v.obs, v.w.observables, s, o) ? 'obs' : '', here(s, `obs:${o}`)]"
            @click.stop="emit('select', `obs:${o}`, s)"
          />
        </span>
        <span v-for="(m, k) in misses" :key="k" class="miss">
          <b v-if="s < m.length && m[s] & 1" :class="['fail', here(s, `miss:${decodes[k].id}`)]" @click.stop="emit('select', `miss:${decodes[k].id}`, s)">✗</b>
        </span>
      </div>
    </div>
  </div>
</template>
