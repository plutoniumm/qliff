// Reading a captured call (capture.py's payload): packed bit tables, typed views of its truth, and the rows of a long
// table that are in view.
import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

/** Bit `col` of row `row` in a packed table `width` bits wide (shot-major, little bit order). */
export const bit = (table: Uint8Array, width: number, row: number, col: number): 0 | 1 =>
  ((table[row * ((width + 7) >> 3) + (col >> 3)] >> (col & 7)) & 1) as 0 | 1

const u8 = (b?: ArrayBuffer) => new Uint8Array(b ?? new ArrayBuffer(0))
const u32 = (b?: ArrayBuffer) => new Uint32Array(b ?? new ArrayBuffer(0))

// [start, end) of each shot's rows in a table whose first column is the shot, sorted by shot
function ranges(rows: Uint32Array | Int32Array, step: number, shots: number): Uint32Array {
  const ptr = new Uint32Array(shots + 1)
  for (let i = 0; i < rows.length; i += step) ptr[rows[i] + 1]++
  for (let s = 0; s < shots; s++) ptr[s + 1] += ptr[s]
  return ptr
}

/** One sample call as typed views, made once per call. */
export function view(call: any) {
  const t = call.truth
  const kept = call.kept ?? 0
  const w = call.widths ?? { records: 0, detectors: 0, observables: 0 }
  const of = new Map<string, [number, string]>() // "site,branch" -> [mechanism, Pauli]
  for (const [s, b, m, p] of call.dem?.of_fault ?? []) of.set(`${s},${b}`, [m, p])
  const sitesOf = new Map<number, number[]>() // instruction -> its sites
  ;(call.sites ?? []).forEach(([, ins]: [number, number], s: number) => {
    if (!sitesOf.has(ins)) sitesOf.set(ins, [])
    sitesOf.get(ins)!.push(s)
  })
  const ticks: number[] = [] // the instruction row of each mark (a TICK)
  ;(call.instructions ?? []).forEach(([name]: [string], i: number) => name === 'TICK' && ticks.push(i))
  const leaks = new Int32Array(t?.leaks ?? new ArrayBuffer(0))
  const flips = u32(t?.flips)
  return {
    call,
    kept,
    w,
    rec: u8(call.tables?.records),
    det: u8(call.tables?.detectors),
    obs: u8(call.tables?.observables),
    truth: !!t,
    ptr: u32(t?.fault_ptr),
    faults: u32(t?.faults),
    fx: u8(t?.fx),
    fz: u8(t?.fz),
    marks: t?.marks ?? 0,
    chains: t?.chains ?? 0,
    states: u8(t?.states),
    leaks,
    leakPtr: ranges(leaks, 4, kept),
    flips,
    flipPtr: ranges(flips, 2, kept),
    of,
    ofFlip: (call.dem?.of_flip ?? []) as number[],
    mechs: (call.dem?.mechanisms ?? []) as [number, number[], number[]][],
    sitesOf,
    ticks,
  }
}
export type View = ReturnType<typeof view>

/** The faults shot `s` fired: [fault index, site, branch, mechanism, Pauli]. */
export function faultsOf(v: View, s: number): [number, number, number, number, string][] {
  const out: [number, number, number, number, string][] = []
  if (!v.truth || s >= v.kept) return out
  for (let j = v.ptr[s]; j < v.ptr[s + 1]; j++) {
    const [site, branch] = [v.faults[2 * j], v.faults[2 * j + 1]]
    const [m, p] = v.of.get(`${site},${branch}`) ?? [-1, '']
    out.push([j, site, branch, m, p])
  }
  return out
}

/** The mechanisms shot `s` fired an odd number of times, faults and record flips both. */
export function firedOf(v: View, s: number): Set<number> {
  const odd = new Set<number>()
  const flip = (m: number) => m >= 0 && (odd.has(m) ? odd.delete(m) : odd.add(m))
  for (const [, , , m] of faultsOf(v, s)) flip(m)
  for (let j = v.flipPtr[s]; j < v.flipPtr[s + 1]; j++) flip(v.ofFlip[v.flips[2 * j + 1]])
  return odd
}

/** An instruction as short text: its name and qubits ("CX 0 1, 2 3" for pairs). */
export function insText(ins: [string, number[], unknown, number | null]): string {
  const [name, t] = ins
  const pairs = /^(CX|CNOT|CZ|SWAP|DEPOLARIZE2|PAULI_CHANNEL_2)$/.test(name)
  const qs = pairs ? t.reduce<string[]>((a, q, i) => (i % 2 ? (a[a.length - 1] += ` ${q}`, a) : [...a, `${q}`]), []).join(', ') : t.join(' ')
  return `${name} ${qs}`.trim()
}

/**
 * The rows of a long list that are in view: `first` and `last` (end, exclusive) by the scroll of `el`, rows `size`
 * px tall (or columns `size` px wide on axis "x"), with a few more each side. Pass `el` to read one scroller on
 * both axes; `pos` and `span` are its scroll and its size on this axis.
 */
export function useWindow(count: () => number, size: number, axis: 'x' | 'y' = 'y', el: Ref<HTMLElement | undefined> = ref()) {
  const pos = ref(0)
  const span = ref(800)
  const read = () => {
    if (!el.value) return
    pos.value = axis === 'y' ? el.value.scrollTop : el.value.scrollLeft
    span.value = axis === 'y' ? el.value.clientHeight : el.value.clientWidth
  }
  let seen: ResizeObserver | undefined
  onMounted(() => {
    read()
    seen = new ResizeObserver(read)
    if (el.value) seen.observe(el.value)
  })
  onBeforeUnmount(() => seen?.disconnect())
  const first = () => Math.max(0, Math.floor(pos.value / size) - 8)
  const last = () => Math.min(count(), Math.ceil((pos.value + span.value) / size) + 8)
  return { el, read, first, last, pos, span }
}

/** [lo, hi): the columns in view of a group of `n` columns, `size` px apart, that starts `start` px in. */
export function cut(pos: number, span: number, start: number, n: number, size = 10): [number, number] {
  const lo = Math.max(0, Math.min(n, Math.floor((pos - start) / size) - 4))
  return [lo, Math.max(lo, Math.min(n, Math.ceil((pos + span - start) / size) + 4))]
}

/** The whole numbers lo, lo + 1, ..., hi - 1. */
export const upto = ([lo, hi]: [number, number]): number[] => Array.from({ length: hi - lo }, (_, k) => lo + k)
