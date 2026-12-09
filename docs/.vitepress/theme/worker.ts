// The one Pyodide worker of a docs page (public/qliff-worker.js), shared by docs/try.md and every ```python run block
// (LivePython.vue). It starts on the first load(); runs reach it one at a time, each in globals of its own, as the
// build runs a block standalone.
import { withBase } from 'vitepress'

export type Ready = { ready: string; ms: number; sizes: [string, number, number][] }

let ready: Promise<Ready> | undefined
let worker: Worker
let print = (_: string) => {}
let done = (_: number) => {}
let queue: Promise<unknown> = Promise.resolve()

// the worker's downloads go through the service worker (public/qliff-sw.js) only once it controls this page
async function cache() {
  if (!('serviceWorker' in navigator)) return
  // not awaited once it controls the page: re-registering waits on an update check (1.6 s in Chromium)
  const registered = navigator.serviceWorker.register(withBase('/qliff-sw.js')).catch(() => {})
  if (navigator.serviceWorker.controller) return
  await registered
  await Promise.race([
    new Promise((r) => navigator.serviceWorker.addEventListener('controllerchange', r, { once: true })),
    new Promise((r) => setTimeout(r, 3000)),
  ])
}

// Pyodide, numpy and the wheel, loaded once: resolves when qliff imports, rejects when a download fails
export function load(): Promise<Ready> {
  return (ready ??= cache().then(
    () =>
      new Promise<Ready>((resolve, reject) => {
        worker = new Worker(withBase('/qliff-worker.js'))
        worker.onmessage = ({ data }) => {
          if (data.out) print(data.out)
          if (data.failed) reject(new Error(data.failed))
          if (data.ready) resolve(data)
          if ('done' in data) done(data.done)
        }
      }),
  ))
}

// runs code after every run sent before it; out gets its stdout, stderr and last value as they print. Resolves to its
// time in ms.
export function run(code: string, out: (text: string) => void): Promise<number> {
  const go = () =>
    load().then(
      () =>
        new Promise<number>((resolve) => {
          print = out
          done = resolve
          worker.postMessage({ code, fresh: true, show: true })
        }),
    )
  const p = queue.then(go)
  queue = p.catch(() => {})
  return p
}
