---
title: Logical Error Rate & Fidelity
outline: 2
---

# Measure a logical error rate <Badge type="info" text="Tutorial 08 of 10" />

<script setup>
import ShotsDemo from '../_tut/ler/ShotsDemo.svelte'
import TruthTable from '../_tut/ler/TruthTable.svelte'
import ConvergeDemo from '../_tut/ler/ConvergeDemo.svelte'
import WeightedDemo from '../_tut/ler/WeightedDemo.svelte'
import SweepDemo from '../_tut/ler/SweepDemo.svelte'
import ThresholdDemo from '../_tut/ler/ThresholdDemo.svelte'
</script>

## Judge one shot {#verdict}

A round of error correction ends with one yes-or-no question: *did the logical qubit survive?* To answer it:

1. Run the noisy circuit and read out the syndrome.
2. Hand the syndrome to a [decoder](/decoders). It announces which logical observables it thinks flipped: its **prediction**.
3. Compare with the **truth**. In simulation you know it, because the true errors were tracked.

The shot is a **logical error** when the prediction disagrees with the truth.

That is the whole verdict: $\text{shot is wrong} \iff \text{predicted} \neq \text{true}$. Below is a grid of shots. Each cell shows `predicted / true` for the logical observable. Click a cell to flip the decoder's guess and watch the running rate.

**Shot verdicts**

<SvelteIsland :component="ShotsDemo" />

Legend:
- green = survived (predicted = true)
- red = logical error (predicted != true)

## Count the failures {#fidelity}

Stack up many shots, and the rate of red cells is the **logical error rate**. Its complement is the **logical fidelity**, the fraction of shots that came through clean:

$$P_L = \frac{1}{N}\sum_{i=1}^{N} \mathbf{1}\!\left[\text{pred}_i \neq \text{obs}_i\right] = \frac{\text{fails}}{N}, \qquad F = 1 - P_L.$$

Here $P_L$ is the logical error rate, $F$ the fidelity, and $N$ the number of shots. $\mathbf{1}[\cdot]$ is 1 when shot $i$ fails (predicted $\neq$ observed) and 0 otherwise, so the sum is the failure count. In qliff, a decoder's [`Result`](/api/decoders.base#Result) holds it: `fails` is the count and `rate` is $P_L$.

A code can protect more than one logical qubit (the toric code has two). Each shot then has a *row* of observables. qliff's rule is strict: the shot fails if **any** column disagrees. `Result.wrong` is $\texttt{np.any}(\text{pred} \neq \text{obs},\, \text{axis}=1)$. Getting most observables right earns no partial credit.

**Try the np.any rule**

<SvelteIsland :component="TruthTable" />

## Add error bars {#montecarlo}

You never see the true logical error rate directly. You *estimate* it by sampling a finite number of shots $N$. That makes the reported rate a sample mean, and sample means jitter.

For Pauli noise the verdict of each shot is a coin flip. So the spread of the estimate is the textbook **binomial standard error**:

$$\mathrm{stderr} = \sqrt{\dfrac{\mathrm{LER}\,(1-\mathrm{LER})}{N}} \;\propto\; \dfrac{1}{\sqrt{N}}.$$

The demo below runs a seeded Monte Carlo in your browser: the distance-$d$ repetition code under bit-flip noise, decoded by majority vote. A logical error happens when more than $d/2$ of the $d$ bits flip, and that probability is a binomial tail (the green line).

Watch the estimate converge and the $\pm\,\mathrm{stderr}$ band taper as $N$ grows.

**Convergence with N**

<SvelteIsland :component="ConvergeDemo" />

Legend:
- purple line = running LER estimate
- band = $\pm 1\sigma$ binomial
- green dash = exact LER

::: details An error bar from 37 failures in N = 4000 shots

1. Count the verdicts: the decoder was wrong on **37** of $N = 4000$ shots (a shot fails when predicted $\neq$ observed).
2. The Monte Carlo estimate is the failure fraction: $P_L = \tfrac{\text{fails}}{N} = \tfrac{37}{4000} = 0.00925$.
3. Fidelity is its complement: $F = 1 - P_L = 0.99075$.
4. The binomial standard error: $\sigma = \sqrt{\tfrac{P_L(1-P_L)}{N}} = \sqrt{\tfrac{0.00925 \cdot 0.99075}{4000}} \approx 0.00151$.
5. To *halve* the bar you need $4\times$ the shots ($\sigma \propto 1/\sqrt{N}$): $N = 16{,}000$ drops $\sigma$ to $\approx 0.00076$.

**Result:** Report $P_L = 0.0093 \pm 0.0015$ (fidelity $F \approx 0.9908$). Halving the error bar costs **4x** the shots.

:::

::: info Why rare errors are expensive

Push `p` down or `d` up, and the true rate can fall below 0.45%. With few shots you may see *zero* errors. The binomial formula then reports a rate of 0 with an error bar of 0.

qliff's [`rate`](/api/sweep#rate) floors its error bar at the Wilson bound in that case, so a zero count still has an honest bar.

To resolve a rate of $\varepsilon$ you need roughly $N \gtrsim 1/\varepsilon$ shots to see even a handful of errors. The deeper the suppression, the more shots it costs.
:::

## Weigh coherent shots {#weighted}

Coherent noise (a small over-rotation, amplitude damping) is *not* a random Pauli flip, so no detector error model exists to sample from. qliff samples it with **signed weights**: it draws stabilizer trajectories from a quasiprobability and attaches a weight $w$ to each shot.

The rate becomes a weighted mean. `rate` computes it this way:

$$\mathrm{LER} = \operatorname*{mean}_{\text{shots}}\big(w \cdot \text{error}\big), \qquad \mathrm{stderr} = \dfrac{\operatorname{std}(w \cdot \text{error})}{\sqrt{N}}.$$

The estimate is unbiased, so one run can land below zero. Average raw rates, and clip them into $[0,1]$ only to show them ([`clamped`](/api/sweep#clamped)).

The weights average to one, but their spread inflates the variance. Each weight has magnitude $\gamma$, so $\operatorname{var}(w\cdot\text{error}) \approx \gamma^2 P_L$, and the error bar grows by a factor of $\gamma$ over the Pauli case:

$$\sigma_{\text{w}} \approx \gamma\,\sqrt{\dfrac{P_L}{N}} = \gamma\,\sigma_{\text{binom}} \;\Longrightarrow\; N_{\text{w}} \approx \gamma^2\,N_{\text{binom}}\ \text{for the same bar.}$$

The negativity $\gamma \ge 1$ from the [coherent-noise engine](./coherent) measures that spread. A bigger $\gamma$ means noisier weights, a wider error bar, and many more shots for the same precision.

[Tutorial 07](./stratified) sorts the trajectories by fault count. The $\gamma^{2L}$ bill stays, because every shot still carries the factor.

**Coherent shot cost**

<SvelteIsland :component="WeightedDemo" />

Legend:
- Pauli = binomial shot budget
- coherent = budget inflated by $\gamma^2$

::: details The gamma cost: how many more shots at gamma = 2?

1. Take a true rate of $P_L \approx 0.00116$ (the repetition code at $p=0.05,\ d=5$).
2. A Pauli (binomial) run needs $N_{\text{binom}} = \tfrac{1-P_L}{P_L\,(0.1)^2} \approx 86{,}247$ shots for a 10% relative bar.
3. Coherent noise carries weights of magnitude $\gamma = 2$, inflating the variance by $\gamma^2 = 4$.
4. So the same bar now costs $N_{\text{w}} = \gamma^2 N_{\text{binom}} \approx 4 \times 86{,}247 \approx 344{,}988$ shots.

**Result:** A modest $\gamma = 2$ already quadruples the shot budget. At $\gamma = 3$ the factor is **9x**. Non-Pauli noise is expensive.

:::

## Sweep the rate {#sweep}

One rate is a single dot. The interesting object is the **curve**: how the logical error rate responds as you dial the physical rate $p$ up and down.

qliff's [`sweep`](/api/sweep#sweep) draws it. `sweep(experiment, noise_at, values, decoder)` attaches the noise `noise_at(v)` at each value $v$ and runs sample, decode, compare. It returns a $(v,\ \mathrm{LER},\ \mathrm{stderr})$ triple per point. One seed serves every point (common random numbers), so the curve is smooth and repeatable.

Below, the smooth line is the exact repetition-code rate, and the points are seeded Monte Carlo with binomial error bars. At small $p$ the code *helps*: its rate sits far below the break-even dashed line $\mathrm{LER} = p$. Push $p$ too high and majority vote starts losing: the code *hurts*.

**LER vs p sweep**

<SvelteIsland :component="SweepDemo" />

Legend:
- curve = exact LER(p)
- point = Monte Carlo ($\pm 1\sigma$)

## Find the threshold {#threshold}

This plot is the central result of the field. Draw the logical error rate against $p$ on log-log axes for several code **distances** at once. The curves **cross** at a single point, the **threshold** $p_{th}$:

- **Below $p_{th}$:** a bigger $d$ gives a **lower** rate. Adding qubits drives the error rate toward zero: error correction *works*, and works better the more you scale.
- **Above $p_{th}$:** a bigger $d$ gives a **higher** rate. Your hardware is too noisy, and adding qubits only adds places to fail.

The plot below uses a standard **phenomenological model** (a model, not a fit): $\mathrm{LER}(p,d) \approx A\,(p/p_{th})^{\lceil d/2 \rceil}$, softly saturating above threshold. The crossing is not drawn by hand. It *emerges* from that exponent as you move the sliders.

**Threshold crossing**

<SvelteIsland :component="ThresholdDemo" />

Legend:
- line = one distance $d$
- $p_{th}$ = curves cross
- break-even = $\mathrm{LER} = p$

::: tip Read it off

Find the crossing. To its left, the steepest (highest-$d$) curve is at the bottom: scaling helps. To its right, that same curve is on top: scaling hurts. A qliff threshold plot is the same picture, with each point from a sample, decode, compare run instead of a formula.
:::

## Run the whole pipeline {#pipeline}

Every number on this page comes from the same five-stage loop, repeated $N$ times and averaged:

$$\underbrace{\text{noise}}_{\text{1}} \rightarrow \underbrace{\text{syndrome}}_{\text{2}} \rightarrow \underbrace{\text{decode}}_{\text{3}} \rightarrow \underbrace{\text{compare}}_{\text{4}} \rightarrow \underbrace{\mathrm{LER} = 1 - \text{fidelity}}_{\text{5}}$$

1. Stage 1 injects errors. Pauli channels sample directly. Coherent channels need the weighted sampling of [Tutorial 06](./noise), or its [stratified](./stratified) refinement.
2. Stage 2 reads the stabilizers into a syndrome.
3. Stage 3 is the decoder: [matching](./mwpm), [belief propagation](./bp), or a [tensor network](./tn).
4. Stage 4 is the one-bit verdict of the first section.
5. Stage 5 averages the verdicts into the rate and its error bar.

## Build it yourself {#implementation}

Below is the same pipeline at three levels of detail: language-free pseudocode, a NumPy miniature you can check by hand, and the qliff API.

### Read the pseudocode

Everything on this page reduces to a counting loop plus one square root. The threshold plot is that loop inside two more.

```text
estimate_ler(code, p, shots, seed):
    circuit = build_noisy_memory(code, p)       # syndrome-extraction rounds at rate p
    detectors, truth = sample(circuit, shots, seed)
    errors = 0
    for each shot s:
        prediction = decode(detectors[s])       # decoder's guess at the observable flips
        if prediction != truth[s]:              # any observable wrong -> logical error
            errors = errors + 1
    ler    = errors / shots
    stderr = sqrt(ler * (1 - ler) / shots)      # binomial error bar
    return ler, stderr

threshold_plot(code_family, distances, p_values):
    for d in distances:
        for p in p_values:
            plot(p, estimate_ler(code_family(d), p, shots, seed))
    # one curve per distance; the curves cross at the threshold p_th
```

### Run it without qliff

A miniature end-to-end pipeline with no qliff: the distance-$d$ repetition code under independent bit flips, decoded by majority vote. This is the model behind the convergence demo above. The exact rate is a binomial tail, so every Monte Carlo number can be checked against a closed form.

Every estimate lands within a couple of error bars of the exact tail, and the crossing already shows. Below this code's threshold ($p = 0.5$), $d=5$ beats $d=3$ by an order of magnitude. Above it, the order flips and more distance makes things worse.

```python run
from math import comb

import numpy as np


def repetition_ler(d, p, shots, seed):
    """Monte Carlo LER of a distance-d repetition code under independent bit flips."""
    rng = np.random.default_rng(seed)
    flips = rng.random((shots, d)) < p
    # majority vote fails exactly when more than d/2 bits flipped
    wrong = np.sum(flips, axis=1) > d / 2
    ler = float(np.mean(wrong))
    stderr = float(np.sqrt(ler * (1.0 - ler) / shots))
    return ler, stderr


def exact_ler(d, p):
    """Exact LER: the binomial tail P[more than d/2 of d bits flip]."""
    tail = 0.0
    for k in range(d // 2 + 1, d + 1):
        tail += comb(d, k) * p**k * (1.0 - p) ** (d - k)
    return tail


shots = 200000
for p in [0.05, 0.6]:
    for d in [3, 5]:
        ler, stderr = repetition_ler(d, p, shots, seed=42)
        print(f"p={p} d={d}: LER = {ler:.5f} +/- {stderr:.5f} (exact {exact_ler(d, p):.5f})")
```

### Run it with qliff

The same pipeline in qliff, on a [surface-code](/codes) memory in both bases:

- `noisy.sample(...)` and [`mwpm(shots)`](/decoders) are the pipeline by hand: sample, decode, compare.
- [`rate`](/api/sweep#rate) runs that loop for one noisy circuit and adds the error bar. It draws its own shots, by fault count where it can, so its number differs a little from the hand count.
- [`sweep`](/api/sweep#sweep) repeats `rate` across physical rates with one seed. Here `Depolarize` is the `noise_at` function: `Depolarize(p)` at each $p$.

```python run
from qliff import rate, sweep
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

# the distance-3 surface code, three rounds of checks, both bases
noisy = surface(3).memory(rounds=3).noise(Depolarize(0.01))

# by hand: sample, decode, compare
shots = noisy.sample(4000, seed=7)
result = mwpm(shots)
print(result)
print({basis: r.rate for basis, r in result.items()})

# the same point in one call, with the error bar
for basis, (r, err) in rate(noisy, mwpm, shots=4000, seed=7).items():
    print(f"{basis}: LER = {r:.4f} +/- {err:.4f}")

# the sweep: one curve per distance and basis
for d in (3, 5):
    curves = sweep(surface(d).memory(rounds=3), Depolarize, [0.005, 0.03], mwpm, shots=2000, seed=11)
    for basis, curve in curves.items():
        for p, r, err in curve:
            print(f"d={d} {basis} p={p}: LER = {r:.4f} +/- {err:.4f}")
```

At $p = 0.005$, $d = 5$ fails less often than $d = 3$ in both bases: that rate is below threshold. At $p = 0.03$ the order flips: that rate is above it.

To choose well:

- Pick several **distances** to expose the crossing.
- Use enough **shots** that the rarest rate you care about is resolved: $N \gtrsim 1/\mathrm{LER}$, and $\gamma^2$ times more for coherent noise.
- Pick a **decoder** matched to your code.
- **Fix the seed** so the whole sweep repeats.

::: info The series in summary

Three decoders turn a syndrome into a correction: **matching**, **belief propagation**, and **tensor networks**. Three noise pages model the input: **coherent channels** as signed quasiprobabilities, sampled into **weighted trajectories**, then **stratified by fault count**.

This page is the scoreboard. Feed decoder and noise into sample, decode, compare, average the verdicts, and read the **logical error rate**, its **error bar**, and the **threshold** that says whether scaling up saves you.
:::
