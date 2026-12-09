// The one Pyodide of a docs page: docs/try.md, the dash, and every ```python run block's Run button. Pyodide, numpy and qliff's wheel load once, off the
// page's thread, with the docs' own standard library (ci/browser_stdlib.py); then each message's code runs here, its
// stdout and stderr sent back as it prints.
const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.29.5/full/'
importScripts(PYODIDE + 'pyodide.js')

const t0 = performance.now()
let show
// output leaves in one message at most every 50 ms, and keeps the last 200 kB between them: a program that prints
// without end must not flood the page (setTimeout cannot flush it: the run holds this thread)
let said = ''
let last = 0
const flush = () => {
  if (said) postMessage({ out: said })
  said = ''
  last = performance.now()
}
const say = (text) => {
  said += text + '\n'
  if (said.length > 400_000) said = said.slice(-200_000)
  if (performance.now() - last > 50) flush()
}
const get = async (url, init) => {
  const r = await fetch(url, init)
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`)
  return r
}

const ready = (async () => {
  // each file's hash in its URL keys it in the service worker's cache (qliff-sw.js)
  const v = await (await get('qliff.json', { cache: 'no-store' })).json()
  const [py, wheel] = await Promise.all([
    loadPyodide({ indexURL: PYODIDE, stdLibURL: `python_stdlib.zip?v=${v['python_stdlib.zip']}` }).then(async (py) => {
      py.runPython('import _qliff_stdlib')
      await py.loadPackage('numpy')
      return py
    }),
    get(`qliff.whl?v=${v['qliff.whl']}`).then((r) => r.arrayBuffer()),
  ])
  py.unpackArchive(wheel, 'wheel')
  py.setStdout({ batched: say })
  py.setStderr({ batched: say })
  const version = py.runPython('import qliff; qliff.__version__')
  // show(code, globals) runs code as the REPL does: its last value prints as repr, and a traceback starts at its own
  // first line, not in Pyodide's
  show = py.runPython(`import traceback
from pyodide.code import eval_code_async
async def show(code, globals):
    try:
        value = await eval_code_async(code, globals, filename="<example>")
    except BaseException as e:
        tb = e.__traceback__
        while tb and tb.tb_frame.f_code.co_filename != "<example>":
            tb = tb.tb_next
        traceback.print_exception(type(e), e, tb)
    else:
        if value is not None:
            print(repr(value))
show`)
  // compressed bytes of each download (0 when it came from a cache), for docs/test/try.mjs
  const sizes = performance.getEntriesByType('resource').map((e) => [e.name, e.encodedBodySize, e.transferSize])
  flush()
  postMessage({ ready: version, ms: performance.now() - t0, sizes })
  return py
})()
ready.catch((e) => postMessage({ failed: String(e) }))

// {code} runs in the worker's one globals; `show` runs it with show() (docs/.vitepress/theme/worker.ts sends it with
// `fresh`). The dash (docs/dash.md) also sends `fresh` (globals of the code's own),
// `prelude` (runs first, in the same globals) and `collect` (a callable in them, called after the code even when it
// raised: its result comes back as {payload}, each bytes as an ArrayBuffer, transferred).
onmessage = async ({ data }) => {
  const py = await ready
  const t = performance.now()
  const globals = data.fresh ? py.toPy({ __name__: '__main__' }) : py.globals
  try {
    if (data.prelude) await py.runPythonAsync(data.prelude, { globals })
    // qliff.forensics imports scipy inside the calls that need it, where loadPackagesFromImports cannot see it: load
    // scipy (once, from Pyodide's CDN) before code that uses them
    if (data.show && /\b(forensics|scipy)\b/.test(data.code)) await py.loadPackage('scipy', { messageCallback: () => {} })
    if (data.show) await show(data.code, globals)
    else await py.runPythonAsync(data.code, { globals })
  } catch (e) {
    say(String(e))
  }
  if (data.collect) {
    try {
      const f = globals.get(data.collect)
      const p = f()
      const payload = p.toJs({ dict_converter: Object.fromEntries })
      p.destroy()
      f.destroy()
      const moved = []
      postMessage({ payload: buffers(payload, moved) }, moved)
    } catch (e) {
      say(String(e))
    }
  }
  if (data.fresh) globals.destroy()
  flush()
  postMessage({ done: performance.now() - t })
}

// each Uint8Array (a Python bytes) in x as an ArrayBuffer of its own, listed in `moved`
function buffers(x, moved) {
  if (x instanceof Uint8Array) {
    const b = x.byteOffset === 0 && x.byteLength === x.buffer.byteLength ? x.buffer : x.slice().buffer
    moved.push(b)
    return b
  }
  if (Array.isArray(x)) for (let i = 0; i < x.length; i++) x[i] = buffers(x[i], moved)
  else if (x && typeof x === 'object') for (const k in x) x[k] = buffers(x[k], moved)
  return x
}
