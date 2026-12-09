// What a picked item comes from and leads to. Items are keys in the shown call and shot: "line:6", "call:2",
// "ins:12", "site:44", "rec:17" (a record), "fault:3", "flip:0", "leak:0", "mech:13", "det:5", "obs:0",
// "miss:2" (decode call 2's miss), "shot:4". The chain runs code line, instruction, site (or record), fault (or record
// flip), mechanism, detector and observable, then each decoder's answer.
import { bit, faultsOf, firedOf, type View } from './bits'

export type Links = { causes: Set<string>; consequences: Set<string> }

// per call: the instructions of each line, each record's instruction, the sites and detectors of each mechanism
const index = new WeakMap<View, ReturnType<typeof build>>()
function build(v: View) {
  const push = <K>(m: Map<K, number[]>, k: K, x: number) => (m.get(k) ?? m.set(k, []).get(k)!).push(x)
  const insOfLine = new Map<number, number[]>()
  const recIns: number[] = []
  ;(v.call.instructions ?? []).forEach(([name, t, , line]: [string, number[], unknown, number | null], i: number) => {
    if (line != null) push(insOfLine, line, i)
    if (name === 'M' || name === 'MR') for (const _ of t) recIns.push(i)
  })
  const sitesOfMech = new Map<number, number[]>()
  for (const [s, , m] of v.call.dem?.of_fault ?? []) if (m >= 0) push(sitesOfMech, m, s)
  const mechsOfDet = new Map<number, number[]>()
  const mechsOfObs = new Map<number, number[]>()
  v.mechs.forEach(([, ds, os], m) => {
    for (const d of ds) push(mechsOfDet, d, m)
    for (const o of os) push(mechsOfObs, o, m)
  })
  return { insOfLine, recIns, sitesOfMech, mechsOfDet, mechsOfObs }
}

/** The items `key` comes from (back to the code line) and leads to (on to the decoders' answers), in shot `shot`. */
export function related(v: View, calls: any[], decodes: any[], shot: number, key: string): Links {
  const ix = index.get(v) ?? index.set(v, build(v)).get(v)!
  const faults = faultsOf(v, shot)
  const fired = firedOf(v, shot)
  const flips: [number, number][] = []
  for (let j = v.flipPtr[shot]; j < v.flipPtr[shot + 1]; j++) flips.push([j, v.flips[2 * j + 1]])
  const lit = (t: Uint8Array, w: number, c: number) => v.kept > shot && t.length > 0 && bit(t, w, shot, c) === 1
  // on a "separate run" the kept rows are not the shots the decoders read: no miss is linked
  const misses = (v.call.capped?.includes('separate run') ? [] : decodes).filter((d) => shot < d.kept && new Uint8Array(d.fails ?? new ArrayBuffer(0))[shot] & 1).map((d) => `miss:${d.id}`)
  const mechOf = (j: number) => faults.find((f) => f[0] === j)?.[3] ?? -1

  function down(k: string): string[] {
    const [kind, id] = [k.slice(0, k.indexOf(':')), +k.slice(k.indexOf(':') + 1)]
    switch (kind) {
      case 'line':
        return [...(ix.insOfLine.get(id) ?? []).map((i) => `ins:${i}`), ...calls.filter((c) => c.line === id).map((c) => `call:${c.id}`)]
      case 'ins':
        return [...(v.sitesOf.get(id) ?? []).map((s) => `site:${s}`), ...ix.recIns.flatMap((i, r) => (i === id ? [`rec:${r}`] : []))]
      case 'site':
        return faults.filter((f) => f[1] === id).map((f) => `fault:${f[0]}`)
      case 'rec':
        return flips.filter(([, r]) => r === id).map(([j]) => `flip:${j}`)
      case 'fault':
        return mechOf(id) >= 0 ? [`mech:${mechOf(id)}`] : []
      case 'flip': {
        const m = v.ofFlip[v.flips[2 * id + 1]]
        return m >= 0 ? [`mech:${m}`] : []
      }
      case 'mech':
        return v.mechs[id] ? [...v.mechs[id][1].map((d) => `det:${d}`), ...v.mechs[id][2].map((o) => `obs:${o}`)] : []
      case 'det':
        return lit(v.det, v.w.detectors, id) ? misses : []
      case 'obs':
        return misses
      case 'shot':
        return [...faults.map((f) => `fault:${f[0]}`), ...flips.map(([j]) => `flip:${j}`), ...leaksOf().map((j) => `leak:${j}`)]
    }
    return []
  }

  function up(k: string): string[] {
    const [kind, id] = [k.slice(0, k.indexOf(':')), +k.slice(k.indexOf(':') + 1)]
    const lineOf = (i: number) => v.call.instructions?.[i]?.[3]
    switch (kind) {
      case 'ins':
        return lineOf(id) != null ? [`line:${lineOf(id)}`] : []
      case 'call':
        return calls[id]?.line != null ? [`line:${calls[id].line}`] : []
      case 'site': {
        const i = v.call.sites?.[id]?.[1]
        return i >= 0 ? [`ins:${i}`] : []
      }
      case 'rec':
        return ix.recIns[id] != null ? [`ins:${ix.recIns[id]}`] : []
      case 'fault': {
        const f = faults.find((x) => x[0] === id)
        return f ? [`site:${f[1]}`, `shot:${shot}`] : []
      }
      case 'flip':
        return [`rec:${v.flips[2 * id + 1]}`, `shot:${shot}`]
      case 'leak': {
        const i = v.leaks[4 * id + 2]
        return [...(i >= 0 ? [`ins:${i}`] : []), `shot:${shot}`]
      }
      case 'mech':
        return [
          ...faults.filter((f) => f[3] === id).map((f) => `fault:${f[0]}`),
          ...flips.filter(([, r]) => v.ofFlip[r] === id).map(([j]) => `flip:${j}`),
          ...(ix.sitesOfMech.get(id) ?? []).map((s) => `site:${s}`),
        ]
      case 'det':
      case 'obs': {
        const of = (kind === 'det' ? ix.mechsOfDet : ix.mechsOfObs).get(id) ?? []
        const hit = of.filter((m) => fired.has(m))
        return (hit.length ? hit : of).map((m) => `mech:${m}`)
      }
      case 'miss': {
        const k = v.w.observables
        const out = [`shot:${shot}`]
        for (let o = 0; o < k; o++) if (lit(v.obs, k, o)) out.push(`obs:${o}`)
        for (let d = 0; d < v.w.detectors; d++) if (lit(v.det, v.w.detectors, d)) out.push(`det:${d}`)
        return out
      }
    }
    return []
  }

  function leaksOf(): number[] {
    const out: number[] = []
    for (let j = v.leakPtr[shot]; j < v.leakPtr[shot + 1]; j++) out.push(j)
    return out
  }

  function reach(from: string, next: (k: string) => string[]): Set<string> {
    const seen = new Set<string>()
    const todo = [from]
    while (todo.length) for (const k of next(todo.pop()!)) if (!seen.has(k) && k !== from) seen.add(k), todo.push(k)
    return seen
  }

  return { causes: reach(key, up), consequences: reach(key, down) }
}
