---
title: Sample non-Pauli noise
outline: 2
---

# Sample non-Pauli noise <Badge type="info" text="Tutorial 06 of 10" />

<script setup>
import Trajectory from '../_tut/noise/Trajectory.svelte'
</script>

## Start from amplitude damping

Every section of this page uses one channel: **amplitude damping** (AD). A qubit stores energy.
$\ket 1$ is the excited state and $\ket 0$ the ground state. Left alone, an excited qubit gives its
energy to the environment and relaxes toward $\ket 0$.

One number $p$ sets the strength: over the time step, an excited qubit decays with probability $p$.
The standard description is a pair of **Kraus operators**:

$$
K_0=\begin{pmatrix}1&0\\0&\sqrt{1-p}\end{pmatrix},\qquad
K_1=\begin{pmatrix}0&\sqrt{p}\\0&0\end{pmatrix},\qquad
\mathcal E(\rho)=K_0\,\rho\,K_0^\dagger+K_1\,\rho\,K_1^\dagger .
$$

$K_1$ is the decay event: it maps $\ket 1$ to $\sqrt p\,\ket 0$. $K_0$ is the no-decay case: it
keeps $\ket 0$ and shrinks the $\ket 1$ amplitude by $\sqrt{1-p}$. Seeing no decay is information
too, so the state still changes.

Fix $p = 0.1$ for the whole page. Hold on to one target number. Start in $\ket 1$ and apply the
channel once. The qubit decays with probability $0.1$ and stays with probability $0.9$, so:

$$
\langle Z\rangle \;=\; (+1)\,p+(-1)(1-p) \;=\; 2p-1 \;=\; -0.8 .
$$

By the end of the page a stabilizer simulator computes this number, and you see every step it takes.

## Hit the tableau's limit

A QEC experiment has hundreds of qubits and needs millions of shots. The full quantum state, $2^n$
complex amplitudes, does not fit past a few dozen qubits:

<figure class="q-fig">
  <div class="q-fig-title">Memory: state vector against stabilizer tableau</div>
  <ul class="q-legend">
    <li style="--c:var(--bad)">state vector: 2<sup>n</sup> amplitudes</li>
    <li style="--c:var(--ok)">stabilizer tableau: about n<sup>2</sup> bits</li>
  </ul>
  <table>
    <thead>
      <tr><th>qubits n</th><th style="color:var(--bad)">state vector</th><th style="color:var(--ok)">tableau</th></tr>
    </thead>
    <tbody>
      <tr><td>10</td><td style="color:var(--bad)">~10<sup>3</sup></td><td style="color:var(--ok)">420</td></tr>
      <tr><td>40</td><td style="color:var(--bad)">~10<sup>12</sup></td><td style="color:var(--ok)">6,480</td></tr>
      <tr><td>100</td><td style="color:var(--bad)">~10<sup>30</sup></td><td style="color:var(--ok)">40,200</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">The state vector needs 2<sup>n</sup> amplitudes. A stabilizer tableau needs about n<sup>2</sup> bits (2n rows of 2n bits, plus a sign each). At n = 100 that is about 10<sup>30</sup> numbers against 40,200 bits.</div>
</figure>

The way out is the **Gottesman-Knill theorem**. A circuit of **Clifford** operations alone (H, S,
CX, Pauli gates, measurement, reset) on stabilizer states runs on a tableau of about $n^2$ bits.
qliff's core is such a simulator.

This is what makes QEC-scale simulation possible at all. It is also the constraint: only Clifford
operations move the tableau.

$K_0$ is not one of them. It is not even unitary: it scales the two basis amplitudes by different
factors, and no Clifford gate shrinks an amplitude. There is no gate to call.

A Pauli channel avoids the problem. `X_ERROR(p)` means: with probability $1-p$ do nothing, and with
probability $p$ apply $X$. Both options are Clifford gates and both probabilities are non-negative.
So the simulator flips a coin per shot and applies one of them.

AD does not split that way. Expand each Kraus operator in the Pauli basis, and at $p=0.1$ you get
$K_0 = 0.974\,I + 0.026\,Z$ and $K_1 = 0.158\,(X + iY)$. Neither is a single Pauli times a number,
so no set of flip probabilities gives the channel.

[Tutorial 05](./coherent) makes the same point on the Bloch sphere.

## List the Clifford branches

You can still write the channel as a weighted sum of Clifford operations, if the weights may be
negative:

$$
\mathcal E(\rho)\;=\;\sum_k q_k\, C_k\,\rho\,C_k^\dagger,\qquad \sum_k q_k = 1 .
$$

Think of it as a menu. Each line (a **branch**) is a weight $q_k$ plus a short list of Clifford
gates $C_k$. For AD three lines are enough: the identity, the phase flip $Z$, and the reset $R$ to
$\ket 0$.

| branch | gates | weight $q_k$ | at $p=0.1$ |
| --- | --- | --- | --- |
| no fault | none | $\big((1-p)+\sqrt{1-p}\big)/2$ | $+0.9243$ |
| phase flip | $Z$ | $\big((1-p)-\sqrt{1-p}\big)/2$ | $-0.0243$ |
| reset | $R$ | $p$ | $+0.1000$ |

Why these numbers? The reset branch moves population from $\ket 1$ to $\ket 0$ at rate $p$, which
is $K_1$'s job. The $I$ and $Z$ branches then meet two conditions:

- The coherences (the entries of $\rho$ off the diagonal) shrink by $q_I - q_Z = \sqrt{1-p}$.
- The populations that remain scale by $q_I + q_Z = 1-p$.

Solving those two equations gives the formulas in the table. Since $\sqrt{1-p} > 1-p$ for any
$0 < p < 1$, the answer forces $q_Z < 0$.

The negative weight is not a trick. It is the only way the sum can shrink an amplitude by
$\sqrt{1-p}$ while every part is Clifford. With it, the menu of three branches gives the Kraus form
exactly.

<figure class="q-fig">
  <div class="q-fig-title">The AD menu at p = 0.1</div>
  <ul class="q-legend">
    <li style="--c:var(--ok)">positive weight</li>
    <li style="--c:var(--bad)">negative weight</li>
  </ul>
  <ul class="q-bars">
    <li style="--v:.9243;--c:var(--ok)"><b>I (no fault)</b><span class="q-track"></span><i>+0.9243</i></li>
    <li style="--v:.0243;--c:var(--bad)"><b>Z (phase flip)</b><span class="q-track"></span><i>-0.0243</i></li>
    <li style="--v:.1;--c:var(--ok)"><b>R (reset)</b><span class="q-track"></span><i>+0.1000</i></li>
  </ul>
  <div class="q-fig-note">Bar length is |q_k|, color is the sign. The signed weights sum to 1, and their absolute values sum to gamma = 1.0487.</div>
</figure>

qliff builds this menu for the `AMPLITUDE_DAMP` instruction, and you can read it from
`qliff.noise.channel`:

```python run
from qliff.noise.channel import make_channel

ad = make_channel("AMPLITUDE_DAMP", 0.1)
for weight, ops in ad.branches((0,)):
    label = ops[0][0] if ops else "I"
    print(f"{label}  {weight:+.4f}")
print(f"gamma  {ad.gamma:.4f}")
```

The weights sum to $1$, but they are not probabilities. One is below zero, so you cannot draw a
branch "with probability $q_k$". This number measures how far the menu is from a probability
distribution:

$$
\gamma \;=\; \sum_k |q_k| \;=\; \sqrt{1-p}+p \;=\; 1.0487 \quad (p=0.1),
$$

with $\gamma = 1$ if and only if all weights are non-negative. The rest of the page samples from
this menu anyway, and pays for it with $\gamma$.

## Pick a branch per location

Here is the sampling rule in full. At **every noise location, in every shot**, the simulator does
five things:

1. Compute $\gamma = \sum_k |q_k|$. For AD at $p=0.1$: $\gamma = 0.9243 + 0.0243 + 0.1 = 1.0487$.
2. Cut $[0, \gamma)$ into one slot per branch, of length $|q_k|$. The $I$ slot is
   $[0,\,0.9243]$, the $Z$ slot $(0.9243,\,0.9487]$, and the $R$ slot $(0.9487,\,1.0487]$.
3. Draw a uniform random number $u \in [0,1)$ and scale it: $t = u\,\gamma$.
4. Apply the gates of the branch whose slot holds $t$. One branch, and only that branch: the
   simulation never forks.
5. Multiply the shot's running **weight** by $\operatorname{sign}(q_k)\,\gamma$. The weight starts
   at $1$, and one shot has one weight.

So each branch is picked with probability $|q_k|/\gamma$. For AD at $p=0.1$ the pick probabilities
are $0.9243/1.0487 = 0.8814$ for $I$, $0.0232$ for $Z$, and $0.0954$ for $R$.

Walk one draw by hand. Say the generator returns $u = 0.90$:

- $t = 0.90 \times 1.0487 = 0.9438$.
- Walk the slots: $0.9438 > 0.9243$, so not $I$. Then $0.9438 \le 0.9487$, so the $Z$ slot holds
  it.
- Apply $Z$ to the qubit.
- $q_Z < 0$, so the weight multiplies by $\operatorname{sign}(q_Z)\,\gamma = -1.0487$. The shot's
  weight is now negative.

The three possible outcomes of a single location, side by side:

| draw $u$ | $t = u\gamma$ | slot | gates | weight factor |
| --- | --- | --- | --- | --- |
| 0.50 | 0.5243 | $I$ | none | $+1.0487$ |
| 0.90 | 0.9438 | $Z$ | $Z$ | $-1.0487$ |
| 0.97 | 1.0172 | $R$ | reset | $+1.0487$ |

The factor has magnitude $\gamma$ in every row, the no-fault one too. The sign is the only thing the
branch controls.

qliff draws by the same law, faster: it jumps straight to the next shot where a location faults
([Tutorial 09](./optim-physics#rare)). Watch the law in [`Circuit.sample`](/api/circuit#Circuit-sample).
Start in $\ket 1$, damp once, and measure. Each shot's record and the sign of its weight name the
branch it took:

```python run
from qliff import Circuit

# start in |1>, damp once, read Z: (record, sign) names the branch each shot took
shots = Circuit(1).X(0).AMPLITUDE_DAMP(0, 0.1).M(0).sample(100_000, seed=2026)
w, r = shots.weights, shots.records[:, 0]
branch = {"I": (w > 0) & (r == 1), "Z": w < 0, "R": r == 0}
for label, took in branch.items():
    print(f"{label}  picked {took.mean():.4f} of shots, weight {w[took][0]:+.4f}")
```

A circuit has many noise locations. A **trajectory** is one pass through all of them: roll at the
first location, apply its branch, roll at the second, and so on. The factors multiply into one
weight per shot, so after $L$ locations the weight is $\pm\gamma^L$.

The stepper below runs one seeded trajectory through four AD locations, one roll at a time.

**One shot through four damping locations**

<SvelteIsland :component="Trajectory" />

Legend:
- `?` = location not yet rolled
- `I` = no-fault branch (factor $+\gamma$)
- `Z` = phase-flip branch (factor $-\gamma$)
- `R` = reset branch (factor $+\gamma$)
- vertical marker = the draw $t = u\gamma$ on the slot bar
- highlighted square = the location whose roll is shown

## Average the weighted shots

One trajectory is not the channel: only the average over shots is. Say you want the expectation of
some outcome $f$ (here, the measured $Z$ value of the qubit). The estimator is the **weighted
mean**:

$$
\hat f \;=\; \frac{1}{N}\sum_{s=1}^{N} w_s\, f_s ,
$$

where $w_s$ is shot $s$'s weight and $f_s$ its outcome. It is unbiased, and the proof is one line.
A branch is picked with probability $|q_k|/\gamma$ and adds $\operatorname{sign}(q_k)\,\gamma\,f_k$,
so on average it adds:

$$
\frac{|q_k|}{\gamma}\cdot\operatorname{sign}(q_k)\,\gamma\, f_k \;=\; q_k\, f_k ,
$$

the term the channel asks for. The $\gamma$ cancels, and the sign restores the negative weight.

Check it on the target from the top of the page: $\langle Z\rangle$ of a damped $\ket 1$. The branch
outcomes are $f_I = -1$ (still $\ket 1$), $f_Z = -1$ ($Z\ket 1 = -\ket 1$, the same measured value),
and $f_R = +1$ (reset to $\ket 0$). The weighted average is:

$$
q_I(-1) + q_Z(-1) + q_R(+1) \;=\; -(1-p) + p \;=\; -0.8 .
$$

[`Circuit.expect`](/api/circuit#Circuit-expect) runs this estimator end to end. The same weighted
mean also comes straight from the shots, and the mean without the signs misses:

```python run
import numpy as np

from qliff import Circuit

damped = Circuit(1).X(0).AMPLITUDE_DAMP(0, 0.1)  # |1>, then one damping location
print("expect  ", round(damped.expect("Z", shots=50_000, seed=3, stratify=False), 3))

shots = Circuit(1).X(0).AMPLITUDE_DAMP(0, 0.1).M(0).sample(50_000, seed=3)
z = 1 - 2 * shots.records[:, 0].astype(int)  # the record read as Z = +1 or -1
print("weighted", round(float(np.mean(shots.weights * z)), 3))
print("unsigned", round(float(np.mean(z)), 3))
print("truth   ", 2 * 0.1 - 1)
```

`stratify=False` asks for the flat estimator of this page. By default `expect` sorts signed shots by
fault count ([Tutorial 07](./stratified)). Three cases are worth naming:

- **Pauli channels collapse to counting.** If every $q_k \ge 0$, then $\gamma = 1$ and every shot
  weighs $+1$, so the weighted mean is a plain frequency count. For Pauli noise
  [`Shots.weights`](/api/shots#Shots-weights) is all ones and `Shots.weighted` is False.
- **Signed shots carry their weight.** For non-Pauli noise each shot has its signed weight in
  `Shots.weights`, and every count is a weighted sum: `Shots.counts()` and a decoder's `fails` too
  ([Sample shots](/sampling)).
- **Dropping the signs gives the wrong answer.** Sample branches and average $f$ without the
  weights, and you estimate the wrong channel: the one with weights $|q_k|/\gamma$. That is the
  `unsigned` line above, and the Std Python tab below shows the same miss.

## Pay for the minus sign

The factor $\operatorname{sign}(q_k)\,\gamma$ has magnitude $\gamma$ at every location. So after $L$
noise locations every shot carries $|w| = \gamma^L$. The estimator averages numbers of size
$\gamma^L$ to make a result of size $1$, and cancellation between $+$ and $-$ shots does the work.

Its variance grows like $\gamma^{2L}$: for a fixed error bar you need about $\gamma^{2L}$ times more
shots. For AD at $p=0.1$, $\gamma^2 = 1.10$: each location costs 10% more shots. Ten locations cost
a factor of $2.6$, and a hundred cost $1.0487^{200} \approx 1.3\times 10^4$.

This exponential growth is the **sign problem**. It is a property of the method, not a bug: each
shot stays polynomial, and you pay in shot count.

The other side: Pauli channels have $\gamma = 1$ and cost nothing extra, however many locations.

A signed table of Paulis and resets, such as exact damping, runs on qliff's frame sampler too, 64
shots a word, each shot with its weight. A rotation's table holds $S$ gates, so its circuit runs one
tableau per shot ([Sample shots](/sampling)).

## Read a syndrome

A decoder never sees which branches fired. It sees **detection events**, and they come from
measurements. The recipe:

1. Run the circuit once with no noise. Every detector (a parity of measurement records,
   [Tutorial 02](./mwpm)) gets a reference value.
2. Run a noisy trajectory. The branches' gates ride along with the shot. For Pauli noise this is a
   **Pauli frame**: two bits per qubit, "an $X$ flip waits here" and "a $Z$ flip waits here". An
   $X$ or $Y$ flip on a qubit inverts its Z-basis record, and a $Z$ flip does not.
3. XOR each measured parity with its reference:

$$
\text{detection event}_d \;=\; \text{parity}_d \,\oplus\, \text{reference}_d .
$$

A detector fires when noise changed its value. The resulting bit string is the **syndrome**, the
decoder's only input.

<figure class="q-fig">
  <div class="q-fig-title">Trajectory to syndrome: repetition code, one X error on q2</div>
  <ul class="q-legend">
    <li style="--c:var(--x)">code qubit with X error</li>
    <li style="--c:var(--muted)">clean code qubit</li>
    <li style="--c:var(--bad)">Z-check lit (detection event = 1)</li>
    <li style="--c:var(--z)">Z-check quiet (0)</li>
  </ul>
  <div style="color:var(--muted);font-size:.8em;margin:.4rem 0 -.4rem">code qubits</div>
  <div class="q-cells">
    <div class="q-cell" style="--c:var(--muted)"><b>I</b><span class="q-bits">x=0 z=0</span><small>q0</small></div>
    <div class="q-cell" style="--c:var(--muted)"><b>I</b><span class="q-bits">x=0 z=0</span><small>q1</small></div>
    <div class="q-cell" style="--c:var(--x)"><b>X</b><span class="q-bits">x=1 z=0</span><small>q2</small></div>
    <div class="q-cell" style="--c:var(--muted)"><b>I</b><span class="q-bits">x=0 z=0</span><small>q3</small></div>
    <div class="q-cell" style="--c:var(--muted)"><b>I</b><span class="q-bits">x=0 z=0</span><small>q4</small></div>
  </div>
  <div style="color:var(--muted);font-size:.8em;margin:.2rem 0 -.4rem">Z-checks (parity of neighboring code qubits)</div>
  <div class="q-cells">
    <div class="q-cell" style="--c:var(--z)"><b>0</b><span class="q-bits">q0,q1</span><small>quiet</small></div>
    <div class="q-cell" style="--c:var(--bad)"><b>1</b><span class="q-bits">q1,q2</span><small>lit</small></div>
    <div class="q-cell" style="--c:var(--bad)"><b>1</b><span class="q-bits">q2,q3</span><small>lit</small></div>
    <div class="q-cell" style="--c:var(--z)"><b>0</b><span class="q-bits">q3,q4</span><small>quiet</small></div>
  </div>
  <div style="font-family:var(--vp-font-family-mono,monospace);margin-top:.6rem">syndrome = [0, 1, 1, 0]</div>
  <div class="q-fig-note">One repetition-code round with an X error on q2. Each qubit's Pauli-frame bits (x, z) are shown. A Z-check fires when its two neighbors disagree, so the lone error lights the two checks on either side of it.</div>
</figure>

In code, with the error rate set to $0.2$ so both outcomes appear:

```python run
from qliff import Circuit

rep = Circuit(5)
rep.X_ERROR(1, 0.2)            # noise on the middle of code qubits 0, 1, 2
rep.CX(0, 3).CX(1, 3)          # qubit 3 reads the parity of qubits 0 and 1
rep.CX(1, 4).CX(2, 4)          # qubit 4 reads the parity of qubits 1 and 2
rep.MR(3, 4)
rep.detector(-2).detector(-1)

dets = rep.sample(20_000, seed=5).detectors
print("both checks fire", round(float((dets.sum(axis=1) == 2).mean()), 4))
print("only one fires  ", round(float((dets.sum(axis=1) == 1).mean()), 4))
```

The error on qubit 1 fires both of its neighboring checks together (at its rate, $0.2$) or neither,
never one alone. The [matching](./mwpm), [BP](./bp), and [tensor-network](./tn) decoders use that
correlation.

How does AD fit this picture? Branch by branch:

- The $Z$ branch never flips a Z-basis record ($Z$ commutes with measuring $Z$).
- The reset branch flips the record of a qubit that held $\ket 1$.
- The no-fault branch flips nothing.

All three multiply the shot's weight by $\pm\gamma$. The syndrome and the weight are separate
ledgers: the syndrome is what the decoder reads.

The weight is how much the shot counts when you average its outcome, logical failures too. That
weighted failure average is the logical error rate, scored in [Tutorial 08](./ler).

## Build it yourself {#implementation}

Below is the page at three levels of detail: pseudocode, a NumPy rebuild of the AD algebra, and the qliff API.

### Read the pseudocode

The loop per shot: one tableau, one running weight, one branch drawn per noise
location, and detection events from the XOR with a noiseless reference run.

```text
reference = run the circuit once with no noise     # the reference record bits

for shot in 1..N:
    state  = tableau with all qubits in |0>
    weight = 1
    for instruction in circuit:
        if instruction is a noise location:        # for example AMPLITUDE_DAMP(p)
            menu  = its branches [(q_k, Clifford ops)]
            gamma = sum_k |q_k|                    # 1.0487 for AD(0.1)
            draw one k with probability |q_k| / gamma
            apply that branch's ops to state       # nothing, Z, or reset
            weight = weight * sign(q_k) * gamma
        else:
            apply the Clifford gate or measurement to state
    for each detector d:
        event[d] = parity of d's records XOR reference parity of d
    emit (events, weight)                          # |weight| = gamma^L

estimate of E[f] = (1/N) * sum over shots of weight * f(shot)
# Pauli noise: every q_k >= 0, so gamma = 1 and every weight = 1,
# and the estimate is a plain frequency count
```

### Run it without qliff

The AD algebra in NumPy: the Kraus pair, the Pauli expansion that shows no flip
model fits, the signed menu with its pick probabilities, and a weighted Monte Carlo for $\langle
Z\rangle$. The weighted mean lands on $2p-1$, and the sign-blind average misses.

```python run
import numpy as np

rng = np.random.default_rng(7)
p = 0.1

# 1. Amplitude damping as Kraus operators. K0 shrinks the |1> amplitude,
#    K1 moves it to |0> (a decay event).
K0 = np.array([[1.0, 0.0], [0.0, np.sqrt(1.0 - p)]])
K1 = np.array([[0.0, np.sqrt(p)], [0.0, 0.0]])
print("trace preserving:", np.allclose(K0.T @ K0 + K1.T @ K1, np.eye(2)))

# 2. Neither operator is a number times one Pauli, so no set of flip
#    probabilities gives the channel. Expand K = sum_P c_P P:
paulis = {
    "I": np.eye(2, dtype=complex),
    "X": np.array([[0, 1], [1, 0]], dtype=complex),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=complex),
    "Z": np.array([[1, 0], [0, -1]], dtype=complex),
}
for name, K in [("K0", K0), ("K1", K1)]:
    coeff = [np.trace(P @ K) / 2.0 for P in paulis.values()]
    print(name, np.round(coeff, 3))

# 3. The signed Clifford menu {I, Z, Reset} and its sampling table.
root = np.sqrt(1.0 - p)
q = np.array([(1.0 - p + root) / 2.0, (1.0 - p - root) / 2.0, p])
gamma = np.abs(q).sum()
print("weights", np.round(q, 4), " sum", round(q.sum(), 4), " gamma", round(gamma, 4))
print("pick probabilities", np.round(np.abs(q) / gamma, 4))

# 4. Monte Carlo for <Z> on a damped |1>. Branch outcomes: I keeps |1>
#    (Z reads -1), Z keeps |1> (-1), Reset gives |0> (+1). Truth: 2p - 1.
f = np.array([-1.0, -1.0, +1.0])
shots = 400_000
k = rng.choice(3, size=shots, p=np.abs(q) / gamma)
weighted = (np.sign(q)[k] * gamma * f[k]).mean()
naive = f[k].mean()
print("truth   ", 2 * p - 1)
print("weighted", round(float(weighted), 4))
print("naive   ", round(float(naive), 4), " (its limit:", round(float(np.abs(q) @ f / gamma), 4), ")")

# 5. The sign-blind miss is small here because gamma is near 1. At p = 0.5
#    the truth is 0 and dropping the signs misses by 0.17.
p2 = 0.5
root2 = np.sqrt(1.0 - p2)
q2 = np.array([(1.0 - p2 + root2) / 2.0, (1.0 - p2 - root2) / 2.0, p2])
print("truth", 2 * p2 - 1, " naive limit", round(float(np.abs(q2) @ f / np.abs(q2).sum()), 4))
```

### Run it with qliff

The menu, the draws and the weighted mean are the examples above. The last case is a
Pauli channel: its weights are all 1, so sampling is plain counting and the flip rate comes back as
a frequency.

```python run
from qliff import Circuit

shots = Circuit(1).X_ERROR(0, 0.2).M(0).sample(50_000, seed=7)
print("weighted:", shots.weighted)
print("flip rate", round(float(shots.records.mean()), 4))
print(shots.counts())
```

One channel, one path through the machine:

1. AD's Kraus pair cannot run on a tableau, and its signed menu of three branches can.
2. The sampler draws one branch per location with probability $|q|/\gamma$ and multiplies
   $\operatorname{sign}(q)\,\gamma$ into the shot's weight.
3. The weighted mean returns the channel's true expectations, at a cost of $\gamma^{2L}$ in shots.

[Tutorial 07](./stratified) sorts the trajectories by fault count. That computes the weights of the
fault counts, but every shot still carries the $\gamma^{L}$ factor, so the cost stays.
