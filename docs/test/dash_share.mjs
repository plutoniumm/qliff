// The dash's share link (docs/.vitepress/theme/dash/share.ts) in Node: a round trip, a URL-safe hash, and null for
// anything malformed.   node test/dash_share.mjs
import assert from "node:assert/strict";
import { decode, encode } from "../.vitepress/theme/dash/share.ts";

const code = Array.from({ length: 60 }, (_, i) => `c = Circuit(${i}).H(0).CX(0, 1)  # line ${i} é\n`).join("").slice(0, 2048);
const hash = await encode(code, "1.0");
assert.match(hash, /^[A-Za-z0-9_-]+$/);
assert.ok(hash.length < code.length, `${hash.length} >= ${code.length}`);
assert.deepEqual(await decode(hash), { code, v: "1.0" });
assert.equal(await decode("%%%"), null);
assert.equal(await decode(""), null);
assert.equal(await decode(hash.slice(0, 20)), null); // cut short
assert.equal(await decode(await encode("x", "1.0").then((h) => h.replace(/^./, "A"))), null);
console.log(`dash_share: ok (${code.length} chars of code, a hash of ${hash.length})`);
