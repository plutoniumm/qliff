---
title: Minimum-Weight Perfect Matching
outline: 2
---

# Decode by matching pairs <Badge type="info" text="Tutorial 02 of 10" />

<script setup>
import Fig1Problem from '../_tut/mwpm/Fig1Problem.svelte'
import Fig2Pairs from '../_tut/mwpm/Fig2Pairs.svelte'
import Fig3Graph from '../_tut/mwpm/Fig3Graph.svelte'
import Fig4Weights from '../_tut/mwpm/Fig4Weights.svelte'
import Fig5Match from '../_tut/mwpm/Fig5Match.svelte'
import Fig6Correction from '../_tut/mwpm/Fig6Correction.svelte'
import Fig7Ler from '../_tut/mwpm/Fig7Ler.svelte'
import Fig7Replay from '../_tut/mwpm/Fig7Replay.svelte'
</script>

This page is about minimum-weight perfect matching (MWPM), the decoder behind qliff's [`mwpm`](/api/decoders#mwpm).

## Measure checks, not qubits

A quantum memory stores information in fragile qubits. You cannot read them directly: measuring a qubit destroys the superposition it holds. Instead a code measures *parity checks*. Each check reports whether a small group of qubits has an even or odd number of errors, without revealing the data.

The simplest example is the **repetition code**. Lay data qubits in a line and put a Z-check in every gap. Each check compares its two neighbours.

Click a qubit below to inject an X error. A check between a flipped and an unflipped qubit disagrees and lights up. That lit check is a **detection event**, or *defect*.

**Repetition code**

<SvelteIsland :component="Fig1Problem" />

*Legend: data qubit, X error = flipped qubit, Z-check = quiet, lit check = defect, L or R = boundary node.*

::: tip A whole chain lights only its endpoints

Try *make a chain*: three adjacent errors, yet only two checks fire. Every interior check sees *two* flips and cancels. The syndrome never tells you the chain, only where it *starts and ends*. That is the problem a decoder must solve.
:::

## Pick an explanation

Each error toggles the checks on its two sides, so defects always come in **pairs**. An end of the line acts as a silent partner, the *boundary*. The syndrome is only a *set of lit defects*. The catch: different error patterns produce the same set.

Here the syndrome is fixed: defects at the two highlighted gaps. Flip between two different error chains that both explain it. They differ by flipping the whole register: the code's logical operator.

**Degenerate syndrome**

<SvelteIsland :component="Fig2Pairs" />

*Legend: X error = flipped qubit, lit check = defect, untouched qubit.*

All consistent, all different. To *decode*, you must commit to one. The guiding principle: pick the **most likely** error.

Under independent noise with small error probability $p$, fewer flips are exponentially more likely. So you want the explanation that flips the *fewest* qubits. That is a **minimum-weight** choice, and the next sections make "weight" precise.

## Draw the matching graph

Forget the qubits for a moment and keep only the lit defects:

1. Make each defect a **node**.
2. Add one virtual **boundary** node at each end of the line.
3. Draw an **edge** between any two nodes. An edge stands for the error chain that connects them: flipping that chain removes both defects at once.

qliff builds this graph from the circuit. [`circuit.dem()`](/dem) finds which detectors every fault flips. [`dem.graphlike()`](/api/dem#Dem-graphlike) keeps each fault that lights at most two detectors as an edge, and a fault that lights one detector joins it to the boundary. MWPM works *only* on this graph. Hover an edge to read its chain.

**Matching graph**

<SvelteIsland :component="Fig3Graph" />

*Legend: defect node, L or R = boundary node, candidate edge, hovered edge.*

::: info Boundary node = 'L' or 'R'

A defect near an end is often cheapest to cancel with a short chain off the edge of the line. The boundary node lets a *single*, unpaired defect be matched on its own. That matters whenever an odd number of defects fire.
:::

## Weigh each edge

What makes one edge "cheaper" than another? Each edge is a chain of independent errors. A chain of length $\ell$ happens with probability $\propto p^{\ell}(1-p)^{\dots}$.

To turn a *product* of probabilities into a *sum* you can minimise, take a logarithm. qliff gives every mechanism the weight

$$w \;=\; \log\frac{1-p}{p},$$

per unit of chain length: [`Dem.weights()`](/api/dem#Dem-weights). Minimising the total matched weight $\sum \log\frac{1-p}{p}$ is the same as **maximising the product of error probabilities**. That finds the most likely error. The formula in NumPy, at the rates of this page:

```python run
import numpy as np

for p in (0.001, 0.08, 0.2, 0.5):
    print(p, round(float(np.log((1 - p) / p)), 2))
```

Slide $p$ and watch the weight move:

**Edge weight w(p)**

<SvelteIsland :component="Fig4Weights" />

*Legend: w = log((1-p)/p), defect node, candidate edge.*

::: tip Low p makes each flip cost more

At $p=0.001$ a single error carries weight $\approx 6.9$. At $p=0.2$ it carries only $\approx 1.4$. The cleaner the hardware, the more each extra flip costs, so the matcher prefers the *fewest, shortest* chains. At $p=0.5$ the weight is $0$ and every explanation is equally likely: the syndrome carries no information.
:::

## Beat the optimum

A **perfect matching** pairs up *every* defect, with another defect or with a boundary, so all of them cancel. The **minimum-weight** perfect matching is the cheapest such pairing.

qliff's `mwpm` finds it exactly, with the sparse blossom algorithm of PyMatching 2 (Higgott and Gidney, [arXiv:2303.15933](https://arxiv.org/abs/2303.15933)), written in Rust (`crates/mwpm`). For the small syndromes here, the page tries every pairing.

Your turn. Click two nodes (defects or the `L` and `R` boxes) to pair them. Match them all, then reveal the optimum and see if you beat it.

::: details Worked example: decode the default syndrome at p = 0.08

The starting errors are on qubits $\{2,6,7\}$, which fire checks at gaps $\{1,2,5,7\}$. Call them $g_1,g_2,g_5,g_7$. Each edge costs $\ell\cdot w$, the chain length times the per-step weight.

1. Per-step weight: $w=\log\frac{1-p}{p}=\log\frac{0.92}{0.08}\approx 2.44$.
2. Try matching **A**: $g_1\!-\!g_2$ ($\ell=1$, $1\cdot 2.44=2.44$) and $g_5\!-\!g_7$ ($\ell=2$, $2\cdot 2.44=4.88$): total $2.44+4.88=7.33$.
3. Try a crossing matching **C**: $g_1\!-\!L$ ($\ell=2$, 4.88) + $g_2\!-\!g_5$ ($\ell=3$, 7.33) + $g_7\!-\!R$ ($\ell=1$, 2.44): total $14.65$, far worse.
4. The long-crossing matching **D** ($g_1\!-\!g_5$, $g_2\!-\!g_7$) flips chains of length 4 and 5: total $9.77+12.21=21.98$, worse still.

**Result:** Matching **A** wins with total weight **7.33**: the fewest, shortest chains. Click *reveal optimum* below. It shows the same **7.33** and the pairs $g_1\!-\!g_2$, $g_5\!-\!g_7$.
:::

**Build a matching**

<SvelteIsland :component="Fig5Match" />

*Legend: defect node, L or R = boundary node, your pairing, optimum correction.*

## Apply the correction

The matched edges *are* the correction: flip the chain under each arc and every defect disappears. qliff reads the result off the graph. Each edge knows which observables it crosses, and `mwpm(shots).predictions` holds those flips for each shot. But removing the defects is not the same as saving the data.

Define the **residual** as real error XOR correction,

$$r \;=\; e \oplus \hat{e}, \qquad \text{logical error} \iff r = \bar{X} = (1,1,\dots,1).$$

Here $e$ is the true error, $\hat{e}$ the correction, and $\bar X$ the repetition-code logical operator (flip every qubit).

- If $r=0$, the qubit survives.
- If $r$ forms a chain that *wraps the whole line*, connecting the two boundaries, it equals $\bar X$. The logical bit is silently flipped: a logical error.

**Correction vs residual**

<SvelteIsland :component="Fig6Correction" />

*Legend: true X error, lit check = defect, matched pairing, MWPM correction chain.*

::: warning The decoder is not wrong, only unlucky

With the past-midpoint chain, the *shorter* way to cancel the defects runs off the opposite end. MWPM returns the most likely (shortest) explanation, and it is not the one that happened. No graphlike decoder can do better on this single shot.
:::

## Grow the distance

A logical error needs the residual to span the line, which takes a chain longer than half the code. So failures need roughly $\ge d/2$ errors, where $d$ is the **distance** (here the number of data qubits).

More qubits mean longer failure chains, so logical errors get exponentially rarer, as long as $p$ is below threshold. The logical error rate falls like

$$P_L \;\sim\; \binom{d}{\lceil d/2\rceil}\,p^{\,\lceil d/2\rceil}\,(1-p)^{\,\lfloor d/2\rfloor} \;\xrightarrow{p<p_{\mathrm{th}}}\; 0,$$

where $p_{\mathrm{th}}$ is the threshold below which growing $d$ wins. The estimator below is the Monte Carlo count $P_L \approx \text{fails}/N$. Over thousands of shots it samples errors, builds the syndrome, runs the same minimum-weight matching, and checks the residual.

**Logical error rate vs p**

<SvelteIsland :component="Fig7Ler" />

*Legend: LER sweep (4k to 2.5k shots), sampled p point, current p marker, decade gridline.*

::: tip When two matchings tie, it is a coin flip

At the half-way chain, the two cheapest matchings differ by a logical and have *equal* weight. MWPM must break the tie blindly, so it is right half the time: a failure floor no decoder removes. Raising $d$ moves that tie further out of reach.
:::

**Search replay**

<SvelteIsland :component="Fig7Replay" />

*Legend: candidate edge, chosen optimal pair, correction (final frame).*

## Build it yourself {#implementation}

Everything above is one pipeline:

1. Turn the syndrome into a list of defects.
2. Turn the defects into a weighted graph.
3. Find the minimum-weight matching of the graph.
4. Turn the matching into a correction.
5. Compare the correction with the error for a logical verdict.

Below the pipeline runs three times: as pseudocode, as a NumPy program, and through qliff.

### Read the pseudocode

One decode of a single shot. The scoring step compares against the true error, so it exists only in simulation. Hardware stops at the correction.

```text
decode(syndrome):
    defects <- [g for each check g that fired]
    nodes   <- defects + virtual boundary nodes (L, R)
    build the complete graph on nodes; for each pair (u, v):
        weight(u, v) <- (length of the shortest error chain joining u and v)
                        * log((1 - p) / p)
    matching   <- minimum-weight perfect matching of the graph
    correction <- XOR of the qubit chains under the matched pairs
    return correction

score(error, correction):            # simulation only
    residual <- error XOR correction
    # residual has an empty syndrome: identity or a logical operator
    logical error <- (residual == logical operator)
```

### Run it without qliff

The whole decoder for the repetition code of this page, with the boundary trick and an exhaustive (so exact) minimum-weight matching. Part 1 checks the worked example above. Part 2 estimates the logical error rate by Monte Carlo. Both rates land well below their physical rates: the code helps.

```python run
import numpy as np

D = 9                        # data qubits; checks sit in the D-1 gaps
LEFT, RIGHT = "L", "R"       # virtual boundary nodes


def syndrome(error):
    """Gap g fires iff qubits g and g+1 disagree."""
    return [g for g in range(len(error) - 1) if error[g] != error[g + 1]]


def chain_qubits(a, b, d):
    """Data qubits flipped by the shortest chain joining nodes a and b."""
    if a == LEFT or b == LEFT:
        g = b if a == LEFT else a
        return list(range(0, g + 1))

    if a == RIGHT or b == RIGHT:
        g = b if a == RIGHT else a
        return list(range(g + 1, d))

    lo, hi = sorted((a, b))
    return list(range(lo + 1, hi + 1))


def all_pairings(defects):
    """Every perfect matching: each defect pairs with a boundary or a later defect."""
    if len(defects) == 0:
        yield []
        return

    first, rest = defects[0], defects[1:]
    for boundary in (LEFT, RIGHT):
        for tail in all_pairings(rest):
            yield [(first, boundary)] + tail

    for k in range(len(rest)):
        remaining = rest[:k] + rest[k + 1:]
        for tail in all_pairings(remaining):
            yield [(first, rest[k])] + tail


def mwpm(defects, d, w):
    """Exact minimum-weight perfect matching by exhaustive search."""
    best_pairs, best_weight = [], 0.0
    for pairs in all_pairings(defects):
        weight = w * sum(len(chain_qubits(a, b, d)) for a, b in pairs)
        if len(best_pairs) == 0 or weight < best_weight:
            best_pairs, best_weight = pairs, weight

    return best_pairs, best_weight


def correction_of(pairs, d):
    """XOR together the chains under the matched pairs."""
    corr = np.zeros(d, dtype=np.uint8)
    for a, b in pairs:
        for q in chain_qubits(a, b, d):
            corr[q] ^= 1

    return corr


# part 1: the worked example (errors on qubits 2, 6, 7 at p = 0.08)
p = 0.08
w = np.log((1.0 - p) / p)
error = np.zeros(D, dtype=np.uint8)
error[[2, 6, 7]] = 1

defects = syndrome(error)
print(defects)

pairs, weight = mwpm(defects, D, w)
print(pairs, round(float(weight), 2))

# no defects left and no logical flip: decoded correctly
correction = correction_of(pairs, D)
residual = error ^ correction
print(syndrome(residual), int(residual[0]))

# part 2: Monte Carlo logical error rate
rng = np.random.default_rng(2026)
for p in (0.1, 0.2):
    w = np.log((1.0 - p) / p)
    fails = 0
    shots = 5000
    for _ in range(shots):
        error = (rng.random(D) < p).astype(np.uint8)
        pairs, _weight = mwpm(syndrome(error), D, w)
        residual = error ^ correction_of(pairs, D)
        # residual has an empty syndrome: all-zero (success) or all-one (logical X)
        if residual[0] == 1:
            fails += 1
    print(f"p={p}: LER = {fails / shots}")
```

### Run it with qliff

The same experiment through the library:

- [`repetition(9).memory(rounds=1)`](/codes) builds the memory circuit in both bases, X and Z.
- [`Pauli(x=0.08)`](/noise) flips each of the code's qubits 0 to 8 with chance 0.08, right after its reset.
- `exp.dem()` builds the [detector error model](/dem), with the per-step weight of the worked example.
- `exp.sample(...)` draws shots, and [`mwpm(shots)`](/decoders) decodes and scores them.
- [`rate`](/api/sweep#rate) runs sample, decode, compare in one call and gives an error bar.

```python run
from qliff import rate
from qliff.codes import repetition
from qliff.decoders import mwpm
from qliff.noise import Pauli


def memory(d, p):
    # one round of the distance-d repetition code; qubits 0 to d-1 flip with chance p after their reset
    return repetition(d).memory(rounds=1).noise(Pauli(x=p).at("reset").on(*range(d)))


exp = memory(9, 0.08)
dem = exp.dem()
print(dem)
print(dem["Z"].is_graphlike(), round(float(dem["Z"].weights()[0]), 2))

# sample, decode, compare
shots = exp.sample(2000, seed=7)
print(mwpm(shots))

# grow the distance at fixed p
for d in (3, 5, 9):
    for basis, (r, err) in rate(memory(d, 0.08), mwpm, shots=4000, seed=7).items():
        print(f"d={d} {basis}: {r:.5f} +/- {err:.5f}")
```

The Z memory is the bit-flip code of this page: 9 mechanisms, all graphlike, and its failures fall fast with $d$.

The X memory has no detector at all. Its H after the reset turns each bit flip into a phase flip, and no ZZ check sees a phase flip. So it fails more often as $d$ grows: the repetition code protects one basis only.

::: tip Where matching stops

MWPM is exact on a graphlike model. But it needs every fault to light at most two detectors.

In codes whose faults light three or more checks (color codes, many LDPC codes), `dem.graphlike()` splits what it can into edges and leaves out the rest, with a warning. For those, hand the same error model to **belief propagation**, the [next decoder](./bp). It reasons over probabilities instead of pairings.
:::
