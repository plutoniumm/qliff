---
title: Simulate coherent noise
outline: 2
---

# Simulate coherent noise <Badge type="info" text="Tutorial 05 of 10" />

<script setup>
import BlochPlay from '../_tut/coherent/BlochPlay.svelte'
import AmpProb from '../_tut/coherent/AmpProb.svelte'
import RotWeights from '../_tut/coherent/RotWeights.svelte'
import GammaCurve from '../_tut/coherent/GammaCurve.svelte'
import Damping from '../_tut/coherent/Damping.svelte'
</script>

## Look past the coin flip

The textbook picture of quantum noise is a coin flip. With some probability a qubit suffers a random
Pauli $X$, $Y$, or $Z$. A matching or belief-propagation decoder lives in that world of independent,
*stochastic* Pauli errors.

Real hardware has two failure modes that do not fit this picture:

- **A miscalibrated gate** over- or under-rotates by a fixed angle every time. This is a **coherent**
  error $e^{-i\theta P/2}$. Nothing is random: the same small tilt happens every shot, and the tilts
  *add up*.
- **Energy leaks** to the environment. An excited $\ket 1$ decays toward $\ket 0$ with probability
  $p$. This is **amplitude damping**, and it has a preferred direction.

Neither is a random Pauli flip. A Clifford simulator such as qliff applies only Clifford gates to
stabilizer states, so at first glance it cannot run these channels at all.

The fix, and the engine of this page, is to write each channel as a **signed** mix of Cliffords.
Build the intuition on the Bloch sphere first.

## Rotate a qubit state

A single qubit's pure state is a point on the unit sphere. $\ket 0$ sits at the north pole and
$\ket 1$ at the south, with $\ket +$ and $\ket{+i}$ on the equator.

Clifford gates are *discrete* quarter and half turns of the sphere. A coherent rotation
$R_Z(\theta)$ is a *continuous* turn about the z-axis. Drag to orbit.

**Bloch playground**

<SvelteIsland :component="BlochPlay" />

Legend:
- x = $\ket +$, y = $\ket{+i}$, z = $\ket 0$ and $\ket 1$
- arrow = $\ket\psi$, ghost = the state before the rotation
- arc = the $R_Z(\theta)$ sweep

::: info Why the amplitude matters
After $R$ identical small rotations the net tilt is $R\theta$: it grows *linearly*. Model the same
gate as a random Pauli flip, and the errors add in *probability* and grow far slower. That mismatch
is the central problem, and the next section puts numbers on it.
:::

## Compare amplitude and probability

Take an over-rotation by angle $\theta$ and ask how big the error is. There are two natural ways to
measure "size", and they disagree:

- A **coherent** rotation tilts the state by an *amplitude* that grows like
  $\sin\theta \approx \theta$ for small $\theta$.
- The "equivalent" **Pauli (depolarizing) approximation** flips with a *probability* like
  $\sin^2(\theta/2) \approx \theta^2/4$, quadratically smaller for small angles.

**Amplitude against probability**

<SvelteIsland :component="AmpProb" />

Legend:
- solid = coherent amplitude $\propto \theta$
- dashed = Pauli probability $\propto \theta^2$
- marker = $\theta$

::: warning A Pauli approximation is systematically optimistic
Coherent errors grow in amplitude ($\propto\theta$), and a Pauli error of the same strength grows in
probability ($\propto\theta^2$). So "the nearest Pauli channel" *under-counts* the damage.

The gap is worst where it matters: small angles per gate that add up over thousands of rounds. A
faithful simulator keeps the coherence, and the signed mix below does that.
:::

## Split RZ(θ) into Cliffords

qliff writes the non-Clifford rotation $R_Z(\theta)=e^{-i\theta Z/2}$ as a **signed
quasiprobability mix** over the four Cliffords *diagonal in Z*. These are the identity $I$, the
phase flip $Z$, and the $\pm 90^\circ$ phase gates $S$ and $S^\dagger$:

$$
R_Z(\theta)\;=\;\sum_k w_k\,C_k,\qquad C_k\in\{\,I,\;Z,\;S,\;S^\dagger\,\}.
$$

The $w_k$ are real but may be *negative*: this is a quasiprobability, not a probability. Write
$c=\cos\theta$, $s=\sin\theta$ and the shared offset $\beta=\tfrac{1-c-s}{4}$. The four branch
weights are:

$$
w_I=\beta+c,\quad w_Z=\beta,\quad w_S=\beta+s,\quad w_{S^\dagger}=\beta.
$$

They always sum to $4\beta + c + s = 1$ (the channel preserves the trace). But *single* weights go
negative as soon as $\theta$ is large enough. The $R_X$ version is the same mix with $H$ on each
side, since $R_X = H\,R_Z\,H$.

**RZ(θ) branch weights**

<SvelteIsland :component="RotWeights" />

Legend:
- bar up = $w_k > 0$, bar down = $w_k < 0$
- arrow = the rotated $\ket\psi$, ghost = $\ket +$ at $\theta=0$
- arc = the sweep

::: details Decompose RZ(θ) at θ = π/8 = 22.5 deg
1. Evaluate the trig at $\theta=\pi/8$: $c=\cos\theta\approx 0.9239$ and $s=\sin\theta\approx 0.3827$.
2. Shared offset: $\beta=\tfrac{1-c-s}{4}=\tfrac{1-0.9239-0.3827}{4}\approx -0.0766$, already
   negative.
3. Branch weights from $w_I=\beta+c$, $w_Z=\beta$, $w_S=\beta+s$, $w_{S^\dagger}=\beta$:
   $w_I\approx +0.847$, $w_Z\approx -0.077$, $w_S\approx +0.306$, $w_{S^\dagger}\approx -0.077$.
4. Trace check, the signed sum is one:
   $\textstyle\sum_k w_k = 0.847-0.077+0.306-0.077 = 1.000$.
5. Negativity, the absolute values sum to more:
   $\gamma=\textstyle\sum_k|w_k| = 0.847+0.077+0.306+0.077 \approx 1.307$.

**Result.** Two of the four weights ($w_Z$ and $w_{S^\dagger}$) are negative, so no positive mix
gives this rotation. The sampler pays $\gamma\approx \mathbf{1.31}$ per such location and a variance
factor of $\gamma^2\approx \mathbf{1.71}$, already at a modest 22.5 deg tilt.

The `RZ` channel in `qliff.noise.channel` holds these branches:

```python run
from math import pi

from qliff.noise.channel import make_channel

rz = make_channel("RZ", pi / 8)
for weight, ops in rz.branches((0,)):
    label = ops[0][0] if ops else "I"
    print(f"{label:>5s}  {weight:+.4f}")
print(f"gamma  {rz.gamma:.4f}")
```
:::

::: tip A positive mix cannot do it, a signed mix is exact
A probability mix of Cliffords only ever gives another Clifford (or stochastic Pauli) channel. It
never gives a rotation.

Negative weights break that barrier: the signed sum rebuilds $R_Z(\theta)$ exactly. The price is
the negativity, named next.
:::

## Measure the negativity γ

The weights sum to $1$, but their *absolute* values sum to more. Define the **negativity**:

$$
\gamma \;=\; \sum_k |w_k| \;\ge\; 1,
$$

with equality exactly when every weight is non-negative (a true probability mix). At $\theta=0$ the
rotation is the identity, all weight sits on $I$, and $\gamma=1$: the location costs nothing. As
$\theta$ grows, weights dip negative and $\gamma$ climbs.

A T gate is $R_Z(\pi/4)$, so `Circuit.T(q)` is this mix at $\gamma = \sqrt 2$.

**Negativity γ(θ)**

<SvelteIsland :component="GammaCurve" />

::: info γ is the overhead, not the error
Negativity does not make the answer *wrong*: the estimate converges to the exact value. It makes it
*expensive*. Each non-Pauli location multiplies the variance of an estimate by about $\gamma^2$, so
you need more shots for the same error bar.

$\gamma$ measures how far from Clifford the channel is. The [noise-sampling](./noise) page shows how
each shot carries it.
:::

## Damp a qubit to |0⟩

Energy loss is unlike a rotation: it cannot be undone, and it has a direction. Amplitude damping
with loss probability $p$ splits exactly over three Cliffords. These are the identity, a phase flip
$Z$, and a **reset** $R$ to $\ket 0$:

$$
q_I=\tfrac{(1-p)+\sqrt{1-p}}{2},\quad q_Z=\tfrac{(1-p)-\sqrt{1-p}}{2},\quad q_R=p.
$$

The middle weight $q_Z$ is negative for every $0<p<1$, so damping is not a Pauli channel, like the
rotation. Its overhead is $\gamma = \sqrt{1-p} + p$, small at first ($\gamma \approx 1 +
\tfrac{p}{2}$ for small $p$).

It peaks at $\gamma = 1.25$ at $p = \tfrac34$, then falls back to $1$ as $p \to 1$. A full reset is
the Clifford $R$ alone, with no negativity.

On the sphere, damping does not rotate the state. It *shrinks* the part on the equator and *pulls*
the vector toward the north pole $\ket 0$.

**Damping branch weights**

<SvelteIsland :component="Damping" />

Legend:
- bar up = positive weight, bar down = the negative $q_Z$
- arrow = the damped $\ket\psi$, z = the $\ket 0$ pole

## Keep coherence in codes

Coherent errors compound. Each round adds the same tilt in amplitude, so the tilts can line up
across many rounds and many qubits. The logical failure rate then lands well above what the matched
depolarizing model predicts.

A simulator that swaps its noise for Pauli noise reports a threshold that is too optimistic. qliff
runs the `RX`, `RY`, `RZ` and `AMPLITUDE_DAMP` channel instructions exactly, as the signed mixes on
this page, and pays the negativity $\gamma$ in full. Two parts make that work:

- [`Circuit.sample`](/api/circuit#Circuit-sample) draws one branch per location with probability
  $|w|/\gamma$. Each shot carries a **signed weight** in
  [`Shots.weights`](/api/shots#Shots-weights): the product of $\pm\gamma$ over its locations. So
  a Clifford simulator gives the non-Pauli channel on average.
  [`Circuit.expect`](/api/circuit#Circuit-expect) runs that estimator for you.
- The [`coherent` decoder](/decoders) reads the circuit's own channels. A
  [detector error model](/dem) holds Pauli faults and resets, and it has no slot for the amplitudes
  of a rotation. So `Circuit.dem()` refuses `RX`, `RY` and `RZ`, and no decoder that reads a map
  can use them.

To put over-rotations on every gate of a circuit, use the `Turn` [noise piece](/noise) instead. It
walks the turns in stabilizer form, so its shots stay plain and a decoder gets a map. The channels
on this page are the exact, signed path.

## Build it yourself {#implementation}

Below is the same pipeline at three levels of detail: pseudocode, a NumPy rebuild you can check by hand, and the qliff API.

### Read the pseudocode

One noise location runs in two phases. First, split $R_Z(\theta)$ once into signed
weights over $\{I, Z, S, S^\dagger\}$. Then sample and reweight in every shot. The signed average is
unbiased, and its variance grows with $\gamma$.

```text
split RZ(theta) over the Cliffords diagonal in Z:
    c = cos(theta)
    s = sin(theta)
    beta = (1 - c - s) / 4
    w[I] = beta + c
    w[Z] = beta
    w[S] = beta + s
    w[S_dag] = beta
    # signed weights, sum(w) = 1
gamma = sum over k of |w[k]|       # negativity >= 1, and 1 iff all w[k] >= 0

estimate <O> with N shots:
    total = 0
    repeat N times:
        draw branch k with probability |w[k]| / gamma
        apply Clifford C_k in the stabilizer simulator
        total += sign(w[k]) * gamma * <O after C_k>
    return total / N
    # unbiased for any theta. Values per shot reach +-gamma,
    # so the variance grows like gamma^2 once weights go negative
```

### Run it without qliff

A one-qubit channel is a real $4\times 4$ Pauli transfer matrix (PTM), so
$\sum_k w_k\,C_k = R_Z(\theta)$ is a linear system for the weights. The four Clifford PTMs span only
three directions.

The symmetry constraint $w_Z = w_{S^\dagger}$ (the closed form's choice) pins the unique answer. A
seeded Monte Carlo then shows the signed estimator reaching the exact $\langle X\rangle$, at a
variance cost.

```python run
import numpy as np

# Pauli transfer matrix of a 1-qubit unitary U: R[i, j] = tr(P_i U P_j U^dag) / 2.
# A channel is a 4x4 real matrix in this basis, so "sum_k w_k C_k = RZ(theta)"
# becomes an ordinary linear system for the weights w_k.
PAULIS = [
    np.eye(2, dtype=complex),
    np.array([[0.0, 1.0], [1.0, 0.0]], dtype=complex),
    np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=complex),
    np.array([[1.0, 0.0], [0.0, -1.0]], dtype=complex),
]

def ptm(u):
    r = np.zeros((4, 4))
    for i in range(4):
        for j in range(4):
            val = np.trace(PAULIS[i] @ u @ PAULIS[j] @ u.conj().T)
            r[i, j] = np.real(val) / 2.0

    return r

theta = np.pi / 8
rz = np.diag([np.exp(-0.5j * theta), np.exp(0.5j * theta)])

# the four Cliffords diagonal in Z: {I, Z, S, S_dag}
basis = [
    ("I", PAULIS[0]),
    ("Z", PAULIS[3]),
    ("S", np.diag([1.0, 1.0j])),
    ("S_DAG", np.diag([1.0, -1.0j])),
]

# 16 stacked PTM equations in 4 unknowns. The four PTMs are linearly dependent
# (rank 3), so the split has one free parameter. Append the symmetric
# constraint w_Z = w_S_DAG that the closed form uses, which makes it unique.
a = np.stack([ptm(u).ravel() for _name, u in basis], axis=1)
b = ptm(rz).ravel()
a = np.vstack([a, [0.0, 1.0, 0.0, -1.0]])
b = np.append(b, 0.0)
weights, _res, _rank, _sv = np.linalg.lstsq(a, b, rcond=None)

for (name, _u), w in zip(basis, weights):
    print(f"w_{name:<5s} = {w:+.4f}")

# the solve lands on the closed form beta = (1 - cos - sin) / 4
c, s = np.cos(theta), np.sin(theta)
beta = (1.0 - c - s) / 4.0
closed = np.array([beta + c, beta, beta + s, beta])
print("matches closed form:", bool(np.allclose(weights, closed)))
print("rebuilds RZ:", bool(np.allclose(a[:16] @ weights, b[:16])))

gamma = float(np.sum(np.abs(weights)))
print(f"sum w = {weights.sum():+.4f}   gamma = {gamma:.4f}")

# signed Monte Carlo: <X> on |+> after RZ(theta). The exact value is cos(theta).
# Draw branch k with probability |w_k| / gamma, evaluate <X> on C_k |+>, and
# average sign(w_k) * gamma * outcome.
rng = np.random.default_rng(7)
plus = np.array([1.0, 1.0], dtype=complex) / np.sqrt(2.0)
x_op = PAULIS[1]

outcomes = np.zeros(4)
for k, (_name, u) in enumerate(basis):
    psi = u @ plus
    outcomes[k] = np.real(psi.conj() @ x_op @ psi)

probs = np.abs(weights) / gamma
signs = np.sign(weights)
shots = 200000
draws = rng.choice(4, size=shots, p=probs)
values = signs[draws] * gamma * outcomes[draws]

print(f"exact <X>  = {np.cos(theta):.4f}")
print(f"signed MC  = {values.mean():.4f}")
print(f"std/shot   = {values.std():.4f}  (direct measurement: {np.sin(theta):.4f})")
print(f"E[v^2] = {np.mean(values ** 2):.4f} <= gamma^2 = {gamma ** 2:.4f}")
```

### Run it with qliff

The `RZ` instruction is the same mix. `Circuit.expect` estimates $\langle X\rangle$
under it, and the signed shots of `Circuit.sample` give the same answer as a weighted mean:

```python run
import math

import numpy as np

from qliff import Circuit

theta = math.pi / 8
circuit = Circuit(1).H(0).RZ(0, theta)
value, error = circuit.expect("X", shots=20_000, seed=1, error=True)
print(f"<X> = {value:.4f} +- {error:.4f}  (exact {math.cos(theta):.4f})")

# the same answer from signed shots: read X as a Z record after an H
shots = Circuit(1).H(0).RZ(0, theta).H(0).M(0).sample(20_000, seed=1)
print("weights:", np.unique(shots.weights.round(4)))
x = 1 - 2 * shots.records[:, 0].astype(int)
print(f"mean of weight * x = {np.mean(shots.weights * x):.4f}")
```

Every shot weighs $\pm\gamma = \pm 1.3066$, and only the sign changes from shot to shot.

The `coherent` decoder reads a circuit with these channels directly. Here it decodes a 3-qubit
repetition memory with a coherent turn on each code qubit, in both bases. `Circuit.dem()` refuses
the same circuit:

```python run
from qliff import Both, Circuit
from qliff.decoders import coherent
from qliff.errors import Unsupported


def memory(basis: str, theta: float) -> Circuit:
    # a 3-qubit repetition memory, one round, a coherent turn on each code qubit
    # about the axis that flips it (Z: RX on the bit-flip code, X: RZ on its dual)
    c = Circuit(5)
    if basis == "X":
        c.H(0, 1, 2)
    for q in range(3):
        c.RX(q, theta) if basis == "Z" else c.RZ(q, theta)
    if basis == "Z":
        c.CX(0, 3).CX(1, 3).CX(1, 4).CX(2, 4).M(3, 4)
    else:
        c.H(3, 4).CX(3, 0).CX(3, 1).CX(4, 1).CX(4, 2).H(3, 4).M(3, 4).H(0, 1, 2)
    c.M(0, 1, 2)
    c.detector(0).detector(1).detector(0, 2, 3).detector(1, 3, 4)
    c.observable(0, 2)

    return c


experiment = Both({basis: memory(basis, 0.45) for basis in "XZ"})
try:
    experiment["Z"].dem()
except Unsupported:
    print("no detector error model holds this noise")

shots = experiment.sample(20_000, seed=1)
result = coherent(shots)
for basis in "XZ":
    flipped = shots[basis].weights[shots[basis].observables[:, 0] == 1].sum() / 20_000
    print(f"{basis}: coherent fails {result[basis].rate:.4f}, never correcting fails {flipped:.4f}")
```

::: tip What to remember
Coherent rotations and amplitude damping cannot be a *positive* mix of Cliffords, but they *can* be
a **signed** one. The weights still sum to 1, and $\sum|w|=\gamma\ge 1$ measures how far from
Clifford the channel is.

Coherent errors add up in amplitude ($\propto\theta$), faster than a Pauli flip of the same size
($\propto\theta^2$). So a QEC simulator must model them exactly, not flatten them into coin flips.
:::
