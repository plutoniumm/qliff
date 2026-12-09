---
title: Lay out the bits
outline: 2
prev:
  text: "Optimisations: Physics"
  link: /tutorials/optim-physics
next: false
---

# Lay out the bits <Badge type="info" text="Tutorial 10 of 10" />

<script setup>
import LayoutGrid from '../_tut/optim-memory/LayoutGrid.svelte'
import ScalingPlot from '../_tut/optim-memory/ScalingPlot.svelte'
import ChunkGrid from '../_tut/optim-memory/ChunkGrid.svelte'
</script>

## Meet the bit wall {#running}

The [Physics page](./optim-physics) made each shot cheaper. This page makes the shot's data cheaper:
where the bits sit, how they cross into Python, and how many cores share them.

The tableau engines live in one Rust file of the core, `crates/core/src/tableau.rs`. It holds two
layouts of the same state:

- `ColTableau`, the forward tableau of qliff 0.5, kept in the core beside the new one.
- `Inv`, the inverse tableau that every qliff 1.0 sampler runs on.

The Aaronson-Gottesman tableau for $n$ qubits has $2n+1$ Pauli rows: $n$ destabilizers, $n$
stabilizers, and one scratch row for measurement. Each row is a pair of bit-vectors (an X-part and
a Z-part) plus a sign. Pack the bits 64 to a machine word, and the whole state is a few `Vec<u64>`.

State-vector simulation cannot reach the qubit counts of a surface-code experiment. A tableau can,
but only if the bit-shuffling stays off the critical path. At $n = 65536$ the tableau is $131073$
rows, and every gate and every measurement touches it. Where the bits sit decides everything.

## Compare two layouts {#dual-layout}

Take a one-qubit gate on qubit $q$. Whatever the gate, it reads and writes $q$'s bit in **every**
row, all $2n+1$ of them. There are two ways to store those bits, and they are not equal.

Store the tableau **row-major**, row after row with each row's $n$ qubits packed left to right. Then
$q$'s bits land one cell per row, `w = ceil(n/64)` words apart. A gate is $2n+1$ strided touches,
each in a different cache line.

Once the tableau outgrows the cache, that stride costs a cache miss per row and gate. Throughput
falls off a cliff, called Wall 1 here, and it made runs at large $n$ unusable.

Store the tableau **column-major** instead, with qubit $q$'s bits as one contiguous bit-plane over
the $2n+1$ rows (`rw = ceil(rows/64)` words). The same gate becomes a single sweep over `rw` whole
words per plane.

That is $O(\text{rows}/64)$ contiguous word operations instead of $O(\text{rows})$ scattered ones:
about 64 times fewer distinct cache lines, and the sweep vectorizes. `ColTableau` calls these
planes `xc`, `zc`, and a `signc` sign plane.

But measurement wants the other layout. Its row sums walk a whole Pauli row at once, summing the
phase over 64 qubit-lanes packed into each **row** word. That is naturally row-major.

So `ColTableau` keeps **both**. A row-major engine (`inner`, a `RowTableau`) owns measurement, the
random numbers, and the record. The column-major planes own the gates.

A one-bit `layout` flag says which side holds the truth, and the tableau transposes lazily: only
when the kind of operation switches between gates and measurements, not per gate.

**Which words a gate touches**

<SvelteIsland :component="LayoutGrid" />

Legend:
- blue cells = qubit $q$'s bits (what the gate touches)
- faint bands = destabilizer, stabilizer, and scratch rows
- `column-major` and `row-major` = the two memory orders

<figure class="q-fig">
  <div class="q-fig-title">Who owns which operation in ColTableau</div>
  <ul class="q-legend">
    <li style="--c:var(--accent)">column-major planes (xc, zc, signc)</li>
    <li style="--c:var(--accent-3)">row-major engine (inner)</li>
  </ul>
  <table>
    <thead>
      <tr><th>operation</th><th>layout that holds the truth</th><th>cost per call</th></tr>
    </thead>
    <tbody>
      <tr><td>1- and 2-qubit gates</td><td style="color:var(--accent)">column-major</td><td>ceil(rows/64) word ops per plane</td></tr>
      <tr><td>measure, reset, expectation</td><td style="color:var(--accent-3)">row-major</td><td>the CHP path, phase sums by word</td></tr>
      <tr><td>switch from gates to measurements</td><td>transpose</td><td>one blocked 64x64 transpose</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">The layout flag makes the transpose lazy. A run of gates stays column-major and pays nothing, and a run of measurements stays row-major. Only the boundary costs a transpose, about once per round of a memory experiment.</div>
</figure>

Measured, the column layout does what it promises: gate cost per plane-word stays flat as the plane
grows past the cache. The plot is a qliff 0.5 measurement of `ColTableau` (one core, Apple silicon,
2026-07), not a 1.0 one.

**Gate throughput across sizes**

<SvelteIsland :component="ScalingPlot" />

Legend:
- purple `ns per plane-word` = time per word of a plane (the cache-cliff test)
- red `ns per gate` = time for the whole gate, $O(\text{rows}/64)$ word ops
- dashed line = the floor of about 14 ns per word that the memory bandwidth sets

## Make the transpose cheap {#transpose}

The dual layout pays only if the transpose between the two is nearly free. It is, for three reasons.

First, the transpose itself. `transpose64` flips a 64x64 bit matrix, held as 64 `u64` rows, in
place. It uses the divide-and-conquer of Hacker's Delight: six mask-and-shift passes, halving the
block size each time, each output word written once.

That is $O(64 \log 64)$ word operations instead of $64 \times 64$ single bit moves. `to_col` and
`to_row` tile the whole tableau into 64x64 blocks and transpose each once.

One subtlety remains. Hacker's Delight transposes a matrix whose first column is the high bit, and
`ColTableau` stores bit $b$ of word $r$ as column $b$. So the shifted operand is flipped to get that
form. qliff 1.0's frame sampler uses the same `transpose64` to pack its rows of shots.

Second, a fresh tableau skips the transpose entirely. `ColTableau::new` builds
$|0\ldots0\rangle$ **directly in the column planes** and starts column-major. So a circuit of gates
alone is already in place and never pays a transpose to get going.

Third, the gate kernels are written to vectorize. Each kernel (`k_h`, `k_s`, `k_sdag`, `k_x`, `k_y`,
`k_z`, `k_cx`, `k_cz`) takes plain `&mut [u64]` slices and walks them with `zip`. So LLVM proves the
bounds, drops the checks, and vectorizes the loop to NEON.

The two-qubit kernels get their two disjoint planes from a `split_at_mut` helper (`planes_mut`), so
they stay free of bounds checks like the one-qubit ones. No hand-written intrinsics are involved.

<figure class="q-fig">
  <div class="q-fig-title">transpose64: six divide-and-conquer passes</div>
  <ul class="q-legend">
    <li style="--c:var(--accent)">block size j, halving each pass</li>
    <li style="--c:var(--muted)">each pass swaps j x j block pairs across the diagonal</li>
  </ul>
  <table>
    <thead>
      <tr><th>pass</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>6</th></tr>
    </thead>
    <tbody>
      <tr><td>block size j</td><td>32</td><td>16</td><td>8</td><td>4</td><td>2</td><td>1</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">Six passes in all, O(64 log 64) word ops, and each of the 64 output words is written once. The kernels below run between transposes, one sweep of a whole plane each.</div>
</figure>

<figure class="q-fig">
  <div class="q-fig-title">The column-major gate kernels (no bounds checks, vectorized)</div>
  <ul class="q-legend">
    <li style="--c:var(--accent)">a sweep over the ceil(rows/64) words of a plane</li>
    <li style="--c:var(--z)">writes the sign plane</li>
  </ul>
  <table>
    <thead>
      <tr><th>kernel</th><th>gate</th><th>op per word</th></tr>
    </thead>
    <tbody>
      <tr><td>k_h</td><td>H</td><td><code>sign ^= x &amp; z</code><br><code>swap x, z</code></td></tr>
      <tr><td>k_s, k_sdag</td><td>S, S&dagger;</td><td><code>sign ^= x &amp; z (or x &amp; !z)</code><br><code>z ^= x</code></td></tr>
      <tr><td>k_x, k_y, k_z</td><td>Pauli</td><td><code>sign ^= z</code>, <code>x ^ z</code>, <code>x</code></td></tr>
      <tr><td>k_cx</td><td>CX a-&gt;b</td><td><code>x_b ^= x_a</code><br><code>z_a ^= z_b</code><br><code>sign update</code></td></tr>
      <tr><td>k_cz</td><td>CZ</td><td><code>z_a ^= x_b</code><br><code>z_b ^= x_a</code><br><code>sign update</code></td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">SWAP is three CX kernels. Each op is one pass over the words of a plane, so a gate costs the ceil(rows/64) factor and nothing else. The kernels are inlined into the loop that runs them, with no call per gate.</div>
</figure>

::: info One transpose per round is the floor
The lazy transpose already collapses a whole syndrome round to a single flush. Going below that,
with fewer transposes over several rounds, is blocked by ancilla reuse.

The next round's CX ladder touches the ancillas the last round measured, which forces a flush. So
one transpose per boundary between gates and measurements, about one per round, is as far as this
goes.
:::

## Use the inverse tableau {#inverse}

qliff 1.0 goes one step further and keeps no transpose at all. Its samplers run on `Inv`, the
inverse tableau, as stim keeps it. Row $2q$ holds $U^{-1} X_q U$ and row $2q+1$ holds
$U^{-1} Z_q U$, so a qubit's two rows sit next to each other in memory.

That trades the layout question for a better one. A shot of a memory circuit is mostly measurements
whose outcome is fixed:

- **A fixed outcome is one row read.** $Z_a$ is fixed exactly when its row has no X part, and its
  sign is the outcome. The forward tableau needs the row layout for this, transposes twice a round,
  and scans $n$ rows per measurement.
- **A gate is one or two row operations.** An H swaps the two rows of its qubit. A CX or CZ
  multiplies one row into another twice, each one AND and one parity per word (`inv_mul`, on the
  [Physics page](./optim-physics#measure)).
- **Only a random outcome sweeps the tableau.** Above 384 qubits, `Inv` also keeps which words of
  each row are not zero. A random outcome then visits only the rows that hold its word.

Every 1.0 path runs on it: one `Inv` per shot in `crates/shot`, the frame sampler's reference run,
and `qliff.Simulator`. Its records match the forward tableau bit for bit, coin for coin.

On an Apple M4 Max, release build of qliff 1.0:

| case | qliff | stim |
| --- | --- | --- |
| GHZ on 1000 qubits, gates then measure all | 0.042 ms | 1.29 ms |
| random Clifford on 1000 qubits, 20,000 gates, then measure all | 13.7 ms | 23.8 ms |
| surface d = 13, 50 rounds, noiseless, both bases, gate by gate | 0.97 ms | 2.05 ms |

On the GHZ case the move to `Inv` took qliff from 24.9 ms to 0.042 ms.

## Read output in place {#zero-copy}

Once a batch of shots is sampled, the results cross back into Python. They cross as little-endian
`bytes` only, never as Python lists. A bit table is shot-major and packed eight bits a byte, low bit
first.

The frame sampler writes its rows straight into the `bytes` it returns, so there is no copy and no
buffer per chunk. Python views those bytes in place, and
[`Shots`](/api/shots#Shots) unpacks a table to one byte per bit only when you first read it:

```python run
from qliff.codes import surface
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(1e-3)).sample(10_000, seed=1)
for basis, s in shots.items():
    packed = s.packed("detectors")  # the bytes the core wrote, viewed in place
    print(f"{basis}: packed {packed.shape} {packed.dtype}, a view: {not packed.flags.writeable}, unpacked {s.detectors.shape}")
```

There is no boxing per element and no loop in Python. A nested Python structure would cost one
Python integer per measurement per shot, about `shots * num_meas` small allocations. One flat
buffer costs none: the bytes the Rust side wrote are the array's memory.

<figure class="q-fig">
  <div class="q-fig-title">Crossing into Python, per batch of S shots x M measurements</div>
  <ul class="q-legend">
    <li style="--c:var(--bad)">nested Python ints</li>
    <li style="--c:var(--accent)">one packed buffer, viewed</li>
  </ul>
  <table>
    <thead>
      <tr><th></th><th style="color:var(--bad)">nested ints</th><th style="color:var(--accent)">packed buffer, viewed</th></tr>
    </thead>
    <tbody>
      <tr><td>Python allocations</td><td style="color:var(--bad)">about S x M</td><td style="color:var(--accent)">0 (a view)</td></tr>
      <tr><td>bytes copied out</td><td style="color:var(--bad)">S x M, boxed</td><td style="color:var(--accent)">0</td></tr>
      <tr><td>bits per byte</td><td style="color:var(--bad)">one per object</td><td style="color:var(--accent)">8</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">The frame sampler folds detectors and observables in Rust, as each record is read, before it packs them. A decoder reads the packed table as it is.</div>
</figure>

## Spread shots over cores {#multicore}

The samplers are parallel, and the parallelism is built so the answer does not depend on how many
cores ran it. That is a deliberate constraint, not an accident.

The seeded unit is small and fixed ([Repeat a run](/sampling#repeat-a-run) holds the rule):

- On the frame path each **unit** of 64 shots draws from two streams of its own, keyed by the seed
  and the unit's number (`qliff_core::rng::unit_seeds`).
- On the tableau path each shot draws from two streams of its own, keyed the same way by its
  number.

How the shots are cut into work is separate from the seed. The frame sampler runs blocks of 64 to
2048 shots, picked from the shot count and the core count, and the tableau path takes up to 32
shots a task.

Since a unit draws only from its own streams, no block size and no thread count moves a bit. The
same seed gives the same bytes on one core or sixteen.

**Shots in seeded pieces, whatever the core count**

<SvelteIsland :component="ChunkGrid" />

Legend:
- colored left border = the core that ran a tile
- mono value = the tile's seed, made from its number alone
- `output digest` = a fold of the seeds that ignores the schedule

## Compute the reference once {#reference}

The frame sampler needs one thing before it can run: the noiseless record that every shot's
detection events are XORed against.

The reference run makes it. Every random outcome comes from a seed-0 noiseless shot and is kept as
a kick the frames replay with a coin per shot (see the [Physics page](./optim-physics#frame)).

That reference depends only on the circuit, not on the seed or the shot count. So qliff computes it
**once per compiled program** and keeps it there with the sampler's plan.

A program of the same structure at other rates shares them too, so a refit at new rates finds
ready what the rates do not change. Across many `sample()` calls on one circuit, the serial reference pass is paid once, not every
time.

The reference run is a full replay of the circuit, so it runs on the fast engine, `Inv`. A circuit
of gates, then plain `M` on distinct qubits (a graph state read out), takes a shortcut: union-find
resolves every outcome, in place of collapsing one qubit at a time.

<figure class="q-fig">
  <div class="q-fig-title">sample(1) on a compiled circuit</div>
  <ul class="q-legend">
    <li style="--c:var(--accent)">qliff 1.0, reference and plan kept on the program</li>
    <li style="--c:var(--muted)">stim</li>
  </ul>
  <table>
    <thead>
      <tr><th>case</th><th style="color:var(--accent)">qliff</th><th>stim</th></tr>
    </thead>
    <tbody>
      <tr><td>surface d = 13, 50 rounds, Depolarize, both bases</td><td style="color:var(--accent)">0.71 ms</td><td>0.42 ms</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">Round 5 of the speed report (2026-11-15), Apple M4 Max, release build. Keeping the reference and the plan on the program made sample(1) 28 times faster in round 4. What is left is the cost of one call, not of the reference.</div>
</figure>

## Work an example {#worked-example}

Take $n = 1024$, one H gate, and follow the memory.

The forward tableau has $2n+1 = 2049$ rows. Column-major, qubit $q$'s plane is
`ceil(2049/64) = 33` words, so the H kernel sweeps 33 words on each of the X, Z, and sign planes:
99 word operations, all contiguous.

Row-major, the same H would touch $q$'s bit in every one of the 2049 rows, `w = ceil(1024/64) = 16`
words apart, for 2049 strided touches. The ratio is `2049 / 33 = 62`. So the column layout does
about a 62nd of the cache-line work here, rising toward 64 as $n$ grows.

When this circuit next measures, `to_row` transposes the planes back into the row engine. It walks
`ceil(2049/64) x ceil(1024/64) = 33 x 16 = 528` blocks of 64x64 bits, each block six passes of
`transpose64`.

That one transpose is spread over the whole round of gates before it. A circuit of gates alone
never transposes at all, because `ColTableau::new` started column-major.

On `Inv` the same H swaps qubit $q$'s two rows: two runs of $2w = 32$ contiguous words, 64 words in
all, and no transpose before the next measurement.
