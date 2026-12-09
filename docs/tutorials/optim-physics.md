---
title: Make each shot cheap
outline: 2
---

# Make each shot cheap <Badge type="info" text="Tutorial 09 of 10" />

<script setup>
import FrameProp from '../_tut/optim-physics/FrameProp.svelte'
import RareSkip from '../_tut/optim-physics/RareSkip.svelte'
import SignedWeights from '../_tut/optim-physics/SignedWeights.svelte'
</script>

The earlier pages built estimators that spend shots wisely. The [noise sampler](./noise) weights
the shots, and the [stratified sampler](./stratified) sorts them by fault count. This page works
one level below, on the cost of a single shot.

Each of the four moves below is the simulator refusing to compute something it already knows. They
live in the Rust core, behind [`Circuit.sample`](/api/circuit#Circuit-sample) and
[`Circuit.expect`](/api/circuit#Circuit-expect):

- `crates/frame`: the Pauli-frame sampler, 64 shots a word.
- `crates/shot`: one tableau per shot.
- `crates/core`: the tableau engine both run on.

## Sample with Pauli frames {#frame}

The obvious way to sample a noisy Clifford circuit builds a fresh tableau for every shot, replays
every gate, and rolls the coins. But the gates never change between shots, and in many circuits the
measurements never roll a coin. Almost all of that work is redundant.

Split the run in two:

1. A single **noiseless reference** run replays the gates once and records each measurement bit.
   qliff keeps it on the compiled program, so every later call on the circuit reuses it.
2. Over the shots, carry only the **difference** the noise makes: a **Pauli frame**. It holds two
   bits per qubit (an X-frame and a Z-frame) that say which Pauli each shot carries next to the
   reference.

The frame drops the Pauli's phase, the overall $\pm1$ or $\pm i$ in front of the operator. So
carrying it is pure XOR, with no powers of $i$ and no row sums. And 64 shots pack into one `u64`,
so a whole cohort moves through a gate in a handful of word operations.

Dropping the phase is safe. A measurement outcome depends only on whether the error commutes or
anticommutes with the measured operator, and its X and Z bits set that, not its phase.

This phase is the operator's, a different thing from the signed weight of the
[noise decomposition](./noise). That weight's sign is kept, not dropped, and the
[signed-weights section](#signed) below is where it matters.

The frame rules are the [gate bit-algebra](./gates) with the phase term deleted:

<figure class="q-fig">
  <div class="q-fig-title">Every gate acting on a Pauli frame without phase</div>
  <ul class="q-legend">
    <li style="--c:var(--x)">fx: the X-frame (which shots carry an X-part)</li>
    <li style="--c:var(--z)">fz: the Z-frame (which shots carry a Z-part)</li>
  </ul>
  <table>
    <thead>
      <tr><th>gate</th><th>action on the frame</th><th>why</th></tr>
    </thead>
    <tbody>
      <tr><td><code>H(a)</code></td><td>rename fx[a] and fz[a]</td><td>X-frame and Z-frame trade places, so no shot is touched</td></tr>
      <tr><td><code>S, S&dagger;(a)</code></td><td><code>fz[a] ^= fx[a]</code></td><td>one map for both: the phase that split them is gone</td></tr>
      <tr><td><code>X, Y, Z(a)</code></td><td>(nothing)</td><td>a Pauli only changes the phase, which the frame dropped</td></tr>
      <tr><td><code>CX(a,b)</code></td><td><code>fx[b] ^= fx[a]</code><br><code>fz[a] ^= fz[b]</code></td><td>X copies forward, Z copies back</td></tr>
      <tr><td><code>CZ(a,b)</code></td><td><code>fz[a] ^= fx[b]</code><br><code>fz[b] ^= fx[a]</code></td><td>symmetric, one pass</td></tr>
      <tr><td><code>SWAP(a,b)</code></td><td>rename the frames of a and b</td><td>exchange the two columns, so no shot is touched</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">From the plan of gates the frame sampler compiles once per program. H and SWAP cost nothing per shot: the plan renames the planes. CX and CZ make the bit moves of the gates page, with no phase term.</div>
</figure>

A **deterministic** measurement is then free. Its noiseless value is a known reference bit
$b_{\text{ref}}$, and the noise flips it only when the frame carries an X-part on that qubit. So the
recorded outcome for all 64 shots in the word is one XOR:

$$
\text{record} \;=\; b_{\text{ref}} \oplus \text{fx}[q],
$$

a single word operation for the whole cohort, no tableau read. The frame sampler XORs each record's
flips straight into the parity plane of every detector and observable that reads it.

A **random** measurement stays on the frame path too. The reference run takes its outcome from a
seed-0 noiseless shot and records a **kick**: the stabilizer the measured Pauli anticommuted with.

Before that readout, every shot word XORs the kick in times a fresh coin per shot. That gives the
coin flip and its correlations with later measurements (Gidney 2021). So every circuit of Pauli
noise samples on frames, random outcomes included.

**Bit-packed frames through one syndrome check**

<SvelteIsland :component="FrameProp" />

Legend:
- colored cell = the shot carries an X-part on that qubit
- fx q0, fx q1 = X faults on the two code qubits
- record = the ancilla word, reference XOR fx[a]
- toggle off = a random final measurement (the reference records a kick, and the frame path still
  covers every shot)

Take a memory experiment. The speedup over a tableau per shot is a large constant factor, since the
cost per shot falls from "replay every gate on a tableau" to "XOR a few words":

<figure class="q-fig">
  <div class="q-fig-title">Frame path against a tableau per shot, same surface memory</div>
  <ul class="q-legend">
    <li style="--c:var(--bad)">shot path: one tableau per shot</li>
    <li style="--c:var(--ok)">frame path: bit-packed frames, 64 shots per word</li>
  </ul>
  <table>
    <thead>
      <tr><th>distance</th><th>rounds</th><th>basis</th><th>shots</th><th style="color:var(--bad)">shot path</th><th style="color:var(--ok)">frame path</th><th>ratio</th></tr>
    </thead>
    <tbody>
      <tr><td>5</td><td>17</td><td>X</td><td>20k</td><td style="color:var(--bad)">0.0182 s</td><td style="color:var(--ok)">0.0017 s</td><td>11x</td></tr>
      <tr><td>5</td><td>17</td><td>Z</td><td>20k</td><td style="color:var(--bad)">0.0180 s</td><td style="color:var(--ok)">0.0015 s</td><td>12x</td></tr>
      <tr><td>7</td><td>21</td><td>X</td><td>5k</td><td style="color:var(--bad)">0.0150 s</td><td style="color:var(--ok)">0.0021 s</td><td>7x</td></tr>
      <tr><td>7</td><td>21</td><td>Z</td><td>5k</td><td style="color:var(--bad)">0.0147 s</td><td style="color:var(--ok)">0.0020 s</td><td>7x</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">qliff 1.0 tree, round 5 of the speed report (2026-11-15): release build, Apple M4 Max on 16 cores, best of the repeats. Noise: AD as a real reset at 1e-2 per qubit per round, which the frame makes exact with no shot replayed.</div>
</figure>

::: details Worked example: a fixed reference, then a kicked one

A distance-5 repetition memory over 5 rounds ([Choose a code](/codes)) has 25 records: 20 ancilla
parities, then a final readout of 5 qubits. In the Z basis every code qubit stays in $\ket0$ and
every Z parity is even, so all 25 records are fixed and no kick is needed.

In the X basis the code qubits start in $\ket +$, so each Z parity is a coin, and every record is
random. Both bases still run on the frame path:

```python run
from qliff.codes import repetition

memory = repetition(5).memory(5)  # noiseless, both bases
for basis, circuit in memory.items():
    records = circuit.sample(1000, seed=1).records
    random = int((records.min(axis=0) != records.max(axis=0)).sum())
    print(f"{basis}: {circuit.num_measurements} records, {random} of them random, path {circuit.program().path()}")
```

Now a coin you can see. A GHZ state measured in the Z basis is a fair coin on the first qubit. The
reference records one kick at the measurement, spanning $XXX$, so every shot flips all three bits
together or none:

```python run
from qliff import Circuit

ghz = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2)
print(ghz.program().path())
print(ghz.sample(10_000, seed=1).counts())
```

**Result:** the frame path is not a special case of a special code. A fixed measurement costs one
XOR against its reference bit. A random one adds one kick, a coin word XORed into the frames it
spans.

:::

## Skip the quiet shots {#rare}

Inside the frame engine there is a second refusal to do redundant work. A one-qubit noise location
fires in each shot with some probability $\varphi$, and at QEC error rates $\varphi \sim 10^{-3}$.

Visiting all 64 shots in a word to draw a fault that almost never happens is wasteful: 999 of every
1000 draws come back "no fault".

The fix uses the fact that the faulty shots are Bernoulli($\varphi$), so the **gaps** between them
are geometric. Instead of drawing a coin per shot, draw the gap directly and jump:

$$
\text{skip} \;=\; \left\lfloor \frac{E}{-\ln(1-\varphi)} \right\rfloor,
\qquad E \sim \text{Exponential}(1),
$$

which lands on the next faulty shot without touching the quiet ones in between. It is the same law
as $\lfloor \ln(1-U)/\ln(1-\varphi) \rfloor$ for a uniform $U$. qliff computes $-\ln(1-\varphi)$
once per rate and draws $E$ from a ziggurat, so a draw takes no logarithm.

The loop does one skip and one branch draw per **faulty** shot. So it touches about
$\varphi \cdot \text{shots}$ shots, and the work drops by about $1/\varphi$. The frame draws the
faults of a layer in one such loop per rate.

The two edge cases fall out cleanly. A location with no fault mass ($\varphi = 0$) is skipped
entirely. And $\varphi = 1$ makes $-\ln(1-\varphi)$ infinite, so every skip is zero and every shot
faults.

**How few shots a rare location touches**

<SvelteIsland :component="RareSkip" />

Legend:
- lit cell = a shot the location faulted on (the only shots the loop visits)
- `uniform draws spent` = one geometric skip per faulty shot
- `work ratio` = shots over faults, tracking $1/\varphi$

Count the faults to confirm the touch rate. A lone `X_ERROR` location, measured, records a 1 on the
shots it flipped:

```python run
from qliff import Circuit

for phi in (0.001, 0.01, 0.1):
    shots = Circuit(1).X_ERROR(0, phi).M(0).sample(100_000, seed=1)
    print(f"phi={phi:<6} faulted {int(shots.records.sum()):5d} of 100000")
```

At $\varphi = 10^{-3}$ the sampler wrote 88 faults into 100,000 shots and jumped 88 times. The other
99,912 shots cost nothing but the XOR that carries their empty frame forward.

## Carry signed weights {#signed}

Pauli noise is a coin. Amplitude damping and coherent rotation are not. Both still run on **one**
tableau per shot, not a state vector, because qliff writes a non-Pauli channel as a signed
quasiprobability mix of Clifford branches.

The [noise page](./noise) builds that mix, and the [stratified page](./stratified) drives its
variance down. This section is about the sampling loop, which runs in Rust with the Python GIL
released. Which loop depends on the branches:

- A signed table of Paulis and resets (exact damping) runs on the frame path, each shot with its
  weight.
- A table with a Clifford branch (a rotation's $S$) runs on the shot path, one tableau per shot.
- `Circuit.expect` without strata runs the shot path's estimator, which reads $\langle O\rangle$
  off each shot's final tableau.

Per shot, at each noise location, draw **one** branch with probability $|w_k|/\gamma$, where
$\gamma = \sum_k |w_k|$ is the location's negativity. Apply that branch's Clifford ops, and multiply
the running weight by $\operatorname{sign}(w_k)\,\gamma$.

After the last gate, read the observable off the final tableau. The estimate is the mean of
$w\cdot\langle O\rangle$ over shots, unbiased for **any** channel:

$$
\langle O\rangle \;\approx\; \frac1N \sum_{\text{shots}} w\,\langle O\rangle_{\text{shot}},
\qquad
w \;=\; \prod_i \operatorname{sign}(w_{k_i})\,\gamma_i .
$$

Two details make it cheap:

- The branch ops are plain Clifford opcodes plus one extra, **opcode 9 = reset**. That is how
  amplitude damping's $R$ branch collapses a qubit to $\ket0$ without leaving the stabilizer
  formalism.
- Every weight has the **same magnitude** $\Gamma = \prod_i \gamma_i$, so only its sign varies from
  shot to shot. A shot starts at $\Gamma$ with the identity's signs, and each branch it draws whose
  sign is not the identity's turns the sign. The frame sampler could drop every other phase, but it
  keeps this one.

**One branch per location, weight = sign x Gamma**

<SvelteIsland :component="SignedWeights" />

Legend:
- gray chip `I` = identity (no-fault) branch
- green chip `+` = fault branch of positive weight
- red chip `-` = fault branch of negative weight
- `+Gamma / -Gamma` = the shot's weight, its sign set by how many red chips it hit

Run it against a known state, and the estimate lands where the density matrix says it should.
Exciting a qubit and damping it at rate $p$ leaves $\rho = (1-p)\ket1\bra1 + p\ket0\bra0$, so
$\langle Z\rangle = 2p-1$:

```python run
from qliff import Circuit

c = Circuit(1).X(0).AMPLITUDE_DAMP(0, 0.3)  # |1>, so damping has population to act on
print(c.program().path())
print(round(c.expect("Z", shots=200_000, seed=3, stratify=False), 4), "flat")
print(round(c.expect("Z", shots=200_000, seed=3), 4), "by fault count")
print(2 * 0.3 - 1, "exact: 2p - 1")
```

The whole loop of draw, apply, weight and evaluate ran in the Rust core. Python only handed it the
compiled program and read back two floats.

## Multiply rows in words {#measure}

The last move is under the gate algebra, where a stabilizer simulator does its real work: a
measurement. The [gates page](./gates) covers the sign bookkeeping per gate. What it does not cover
is how qliff's tableau multiplies two rows 64 qubits at a time.

qliff's engine is the inverse tableau, as stim keeps it. Row $2q$ holds $U^{-1} X_q U$ and row
$2q+1$ holds $U^{-1} Z_q U$, each written as $i^e \prod_j X_j^{x_j} Z_j^{z_j}$, with the X before
the Z on every qubit.

Two things follow:

- **A fixed outcome is one row read.** $Z_a$ is fixed exactly when its row has no X part, and then
  the row's sign is the outcome. No row sum, no scan.
- **A row product is one AND and one parity.** Multiply row $s$ into row $d$, and each $Z$ of $d$
  must pass each $X$ of $s$ on the same qubit, a sign $-1$ each time. So the sign the product adds
  is the parity of $z_d \wedge x_s$, word by word.

<figure class="q-fig">
  <div class="q-fig-title">inv_mul: one row times another, 64 qubits a word</div>
  <ul class="q-legend">
    <li style="--c:var(--z)">dst[w..2w]: the Z part of the row being changed</li>
    <li style="--c:var(--x)">src[..w]: the X part of the row multiplied in</li>
  </ul>

```rust
// row dst *= row src (2w words each: X part, then Z part); the sign bit it adds
let mut cross = 0;
for k in 0..w {
    cross ^= dst[w + k] & src[k];
}
for k in 0..2 * w {
    dst[k] ^= src[k];
}
parity(cross)
```

  <div class="q-fig-note">From the tableau engine of the core. One AND per word and one parity replace the two masks and two popcounts per word of the 0.5 row engine. Tail lanes past n are all zero and add nothing.</div>
</figure>

A test in the core, `inv_is_the_forward_tableau`, checks that this engine's records match the 0.5
forward tableau bit for bit.

The gain is large where measurements are fixed. Take a GHZ state of 1000 qubits, gates then a
measurement of every qubit. It took 0.042 ms against stim's 1.29 ms.

That is the qliff 1.0 tree in round 5 of the speed report (2026-11-15, release build, Apple M4 Max).

Four refusals to do redundant work, and they compound:

1. The frame sampler pays for the gates once and carries 64 shots per word.
2. The skip to the next fault stops it visiting shots that do nothing.
3. The signed weights keep non-Pauli noise inside one tableau.
4. The inverse tableau reads a fixed outcome off one row and multiplies rows with one AND a word.

None of them change a single number the sampler returns. They change how little it computes to
return it, which is the whole budget for scalable noise simulation.

The [logical error rate](./ler) is what all of this is spent on. The next page,
[Optimisations: Memory](./optim-memory), is about where the bits sit.
