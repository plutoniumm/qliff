// Docs service worker: Pyodide (its version in the URL), qliff's wheel and the docs' standard library (each its hash in
// the URL) come from the Cache API after their first download, so a later visit to any docs page starts
// qliff-worker.js without the network.
const CACHE = 'qliff-try-pyodide-0.29.5'
const PYODIDE = /^https:\/\/cdn\.jsdelivr\.net\/pyodide\/v[\d.]+\/full\//
const OURS = /\/(qliff\.whl|python_stdlib\.zip)\?v=/

self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (e) =>
  e.waitUntil(
    (async () => {
      for (const name of await caches.keys()) if (name.startsWith('qliff-try-') && name !== CACHE) await caches.delete(name)
      await self.clients.claim()
    })(),
  ),
)

self.addEventListener('fetch', (e) => {
  const url = e.request.url
  if (e.request.method !== 'GET' || !(PYODIDE.test(url) || OURS.test(url))) return
  e.respondWith(
    (async () => {
      const cache = await caches.open(CACHE)
      const hit = await cache.match(e.request)
      if (hit) return hit
      const got = await fetch(e.request)
      // importScripts fetches pyodide.js and pyodide.asm.js no-cors: opaque, and cached as they are
      if (got.ok || got.type === 'opaque') {
        // one copy of each of ours: a new hash drops the old one
        const path = url.split('?')[0]
        if (OURS.test(url)) for (const old of await cache.keys()) if (old.url.split('?')[0] === path) await cache.delete(old)
        await cache.put(e.request, got.clone())
      }
      return got
    })(),
  )
})
