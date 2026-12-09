// The dash's share link, the Svelte playground's way: {code, v} as JSON, gzipped by the browser, base64url, in the
// URL hash. Tested by docs/test/dash_share.mjs.

async function pipe(bytes: Uint8Array, through: CompressionStream | DecompressionStream): Promise<Uint8Array> {
  return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(through)).arrayBuffer())
}

/** The hash (without `#`) that opens the dash on `code`, made on version `v`. */
export async function encode(code: string, v: string): Promise<string> {
  const z = await pipe(new TextEncoder().encode(JSON.stringify({ code, v })), new CompressionStream('gzip'))
  let s = ''
  for (const b of z) s += String.fromCharCode(b)
  return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}

/** The code and version a hash holds, or null for anything malformed. */
export async function decode(hash: string): Promise<{ code: string; v: string } | null> {
  try {
    const s = atob(hash.replace(/-/g, '+').replace(/_/g, '/'))
    const z = Uint8Array.from(s, (c) => c.charCodeAt(0))
    const got = JSON.parse(new TextDecoder().decode(await pipe(z, new DecompressionStream('gzip'))))
    return typeof got?.code === 'string' && typeof got?.v === 'string' ? { code: got.code, v: got.v } : null
  } catch {
    return null
  }
}
