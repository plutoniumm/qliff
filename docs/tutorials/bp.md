---
title: Belief Propagation
outline: 2
---

# Decode by belief propagation <Badge type="info" text="Tutorial 03 of 10" />

<script setup>
import TannerDemo from '../_tut/bp/TannerDemo.svelte'
import PriorGauge from '../_tut/bp/PriorGauge.svelte'
import DanceDemo from '../_tut/bp/DanceDemo.svelte'
import BeliefsDemo from '../_tut/bp/BeliefsDemo.svelte'
import StuckDemo from '../_tut/bp/StuckDemo.svelte'
</script>

## Go past matching

In the [previous chapter](./mwpm), **minimum-weight perfect matching** turned a syndrome into a graph and paired up the lit detectors. That trick works only when every possible error touches *at most two* detectors. Each error is then an *edge*, and decoding is graph matching.

Most codes are not so tidy. A single fault can flip three, four, or a dozen parity checks at once.

Then an error is no longer an edge: it is a node wired to all the checks it disturbs. Matching has nothing to match. You need a decoder that lives on the *full bipartite graph* of errors and checks.

::: tip The one-line intuition

**Belief propagation is neighbours gossiping until they agree.** Every possible error and every parity check holds an opinion ("I probably fired", "my parity is satisfied"). They trade these opinions back and forth along the edges. After a few rounds the opinions settle, with luck, on the single most likely error.
:::

qliff's [`bposd`](/api/decoders#bposd) decoder does this. It runs belief propagation on the error model. When BP's answer does not reproduce the syndrome, a cleanup step called **OSD** takes over. By the end of this page you have run both, live, on an example where plain matching does not apply.

## Draw the Tanner graph

Everything BP does happens on one picture: the **Tanner graph** (a "factor graph"). It has two kinds of node:

- **Variables** (circles, top): one per *error mechanism*, a possible fault like "qubit 3 picked up an X."
- **Checks** (squares, bottom): one per *detector*, a parity measurement that lights up if an odd number of its neighbouring errors fired.

An edge joins error $e_m$ to detector $d_c$ exactly when $H_{cm}=1$, so when mechanism $m$ flips detector $c$. qliff builds that matrix $H$ from the circuit: [`dem.check_matrix()`](/api/dem#Dem-check_matrix) returns $H$, the priors, and the observable map.

Click a detector to light it. The lit pattern is a **syndrome**, the only thing the decoder observes. The readout under the graph then does the decoder's whole job by brute force:

1. It tests all $2^5 = 32$ subsets of mechanisms against $H\,e = s$.
2. It keeps the consistent ones.
3. It ranks them by probability.

Hover any node to see who it talks to.

**Tanner graph**

<SvelteIsland :component="TannerDemo" />

Legend:
- circle = error mechanism
- square = detector
- lit square = syndrome bit 1
- edge = mechanism flips detector
- highlighted row = likeliest explanation

Notice two things:

- Light all three detectors and the top of the list becomes a *tie*: two explanations with the same weight, so the same probability. That is **degeneracy**, and it returns later as the thing that traps BP.
- The brute-force ranking works only because this toy has 32 candidates. A real code has thousands of mechanisms and $2^{\text{thousands}}$ subsets. BP exists to find the same winner without listing them.

::: info Contrast with matching

Detector $d_1$ here touches *three* error mechanisms. Matching cannot handle it. BP does not care how many edges a node has: it keeps gossiping along all of them.
:::

## Write beliefs as log-odds

Before any gossip, each error mechanism has a **prior**: the channel probability $p$ that it fired. BP does not pass probabilities around directly. It passes their **log-likelihood ratio** (LLR):

$$
\ell = \log\frac{1-p}{p} = \log\frac{P(\text{no error})}{P(\text{error})}.
$$

Why log-odds? Along the way BP needs to *combine independent evidence*, and in log space combining evidence is **addition**. The sign and size carry all the meaning:

- $\ell \gg 0$: confident there is **no error** (small $p$).
- $\ell \approx 0$: a coin flip, the mechanism is undecided.
- $\ell < 0$: the evidence now favours an **error**.

Two lines of NumPy compute it. Note $p=0.06$, the prior of the repetition-code demos on this page:

```python run
import numpy as np

p = np.array([0.5, 0.1, 0.06, 0.01])
print(np.round(np.log((1 - p) / p), 3))
```

**Prior p to LLR**

<SvelteIsland :component="PriorGauge" />

Legend:
- $\ell < 0$ = favours error
- $\ell > 0$ = favours no error

::: tip Posterior, the other direction

After gossiping, BP has a *posterior* LLR per mechanism. Convert back with $p = \tfrac{1}{1+e^{\ell}}$. The hard decision is a threshold at zero: declare an error whenever the posterior LLR goes **negative**.
:::

## Pass the messages

Now the gossip itself. A **message** is a single number: a log-odds opinion about one mechanism, sent along one edge of the Tanner graph. Each iteration has two half-steps:

1. Every mechanism tells each of its detectors how likely it is to have fired.
2. Every detector replies with what its measured parity says about that mechanism.

One rule governs both directions. A node talking to a neighbour sums everything it heard *except* what that neighbour said. So no opinion echoes back to its source and counts twice as fresh evidence. Repeat until the numbers stop changing.

Here are the two half-steps as update rules. The demo underneath runs them live on a 7-bit repetition code. A true error sits on one bit (cyan ring), and the decoder observes only the lit detectors.

**Variable to check.** A mechanism tells each neighbouring detector its log-odds, *using its prior plus what every* other *detector told it* (never echoing a check's own message back):

$$
m_{m\to c} \;=\; \ell_m \;+\!\!\sum_{c'\neq c} m_{c'\to m}.
$$

**Check to variable** is the harder update. A detector enforces a parity constraint, and the exact rule for combining log-odds through an XOR is the **tanh rule**:

$$
\tanh\frac{m_{c\to m}}{2} \;=\; (-1)^{s_c}\!\!\prod_{m'\neq m}\tanh\frac{m_{m'\to c}}{2},
$$

where $s_c$ is that detector's syndrome bit. A lit detector flips the sign, pushing its neighbours toward *disagreeing*. Solving for the outgoing message gives the rule the demo's `bp.ts` evaluates:

$$
m_{c\to m} \;=\; 2\,\mathrm{atanh}\!\Big[(-1)^{s_c}\!\!\prod_{m'\neq m}\tanh\tfrac{m_{m'\to c}}{2}\Big].
$$

This is sum-product BP in the log domain. qliff's `bp` and `bposd` run this rule (`crates/bp`). `bp(shots, min_sum=True)` swaps in the cheaper min-sum rule.

::: details One check-to-variable message by hand

Take an unlit detector $s_c = 0$ with three neighbours sending in messages $m_{1\to c}=1.2$, $m_{2\to c}=-0.8$, $m_{3\to c}=2.0$. What does it tell neighbour 1?

1. Drop the back-edge: combine only the *other* two, $m_{2\to c}$ and $m_{3\to c}$.
2. Take $\tanh(m/2)$ of each: $\tanh(-0.4)=-0.3799$, $\tanh(1.0)=0.7616$.
3. Multiply (the check is unlit, so the sign is $+1$): $(-0.3799)(0.7616)=-0.2894$.
4. Invert: $m_{c\to 1}=2\,\mathrm{atanh}(-0.2894)=-0.5958$.

**Result:** The outgoing message is **-0.60**. It is *negative*, so this detector nudges neighbour 1 toward "you fired." The nudge is weak (small magnitude) because the -0.8 message was itself unsure. Had the detector been *lit* ($s_c=1$), the sign flips and it sends **+0.5958** instead.
:::

**Message passing**

<SvelteIsland :component="DanceDemo" />

Legend:
- dot = live message (size and heat = |LLR|)
- belief ring = posterior P(error)
- cyan ring = true error mechanism
- red ring or label = called an error

Iteration **0** shows the priors alone: every belief is the same positive number. As messages flow, the detectors next to the true error report strong evidence of a flip. The beliefs of the mechanisms between two lit detectors collapse toward error.

## Read the answer

Once the messages stop changing, BP has *converged*. Each mechanism's **posterior LLR** sums its prior and *all* incoming check messages (no back-edge dropped this time). A threshold at zero gives the hard decision $\hat e$:

$$
L_m \;=\; \ell_m + \sum_{c} m_{c\to m}, \qquad \hat e_m = \begin{cases}1 & L_m < 0\\ 0 & L_m \ge 0\end{cases}
$$

The self-consistency check: feed $\hat e$ back through $H$ and confirm it reproduces the syndrome you started with.

::: details One mechanism's posterior and hard decision

A mechanism with prior $p=0.06$ (so $\ell = \log\frac{0.94}{0.06} = 2.752$) sits between two lit detectors. They now send it strong "error" messages $-2.0$ and $-1.6$.

1. Sum prior and all incoming: $L = 2.752 + (-2.0) + (-1.6) = -0.848$.
2. Convert to a probability: $p = \tfrac{1}{1+e^{L}} = \tfrac{1}{1+e^{-0.848}} = 0.70$.
3. Threshold: $L < 0$, so the hard decision is $\hat e = 1$.

**Result:** The two detectors *outvoted* the prior. A mechanism that started 94% safe is now called an **error** ($P \approx 0.70$). One lukewarm prior is no match for two confident neighbours: that is evidence adding up in log space.
:::

**Posterior beliefs**

<SvelteIsland :component="BeliefsDemo" />

Legend:
- bar left = error ($\ell < 0$)
- bar right = no error ($\ell > 0$)
- cyan label = true mechanism

The recovered mechanism vector maps through the observable matrix ($\text{obs} = O\,\hat{e} \bmod 2$) to say which *logical* observables flipped. That is the output qliff hands back. Move the true error around in the panel above: for the repetition code, BP recovers it every time.

::: info The simple case

The repetition code is *graphlike* and has no loops near a single error, so BP settles on the answer without trouble. Next comes a case where it cannot.
:::

## Watch BP get stuck

Quantum codes are **degenerate**: distinct errors can have the same syndrome and the same likelihood. When the graph also has short cycles, BP's "independent evidence" assumption breaks. The beliefs can then **oscillate forever**, never committing to an answer.

Here is a tiny hand-built code that traps it:

- Detector $d_0$ touches all four mechanisms. $d_1$ and $d_2$ each pair two of them.
- The syndrome lights $d_0,d_1$. The obvious fix is mechanism $e_0$ alone.
- But the symmetry leaves mechanisms $e_0$ and $e_1$ tied.

Step through the iterations below.

**Degenerate trap**

<SvelteIsland :component="StuckDemo" />

Legend:
- lit check = syndrome bit 1
- unsatisfied check = residual 1
- oscillating belief ring = BP never decides

::: warning The symmetric trap

$e_0$ and $e_1$ always carry the *same* posterior, and it keeps flipping sign. BP has split its belief evenly between two stories it cannot tell apart, and it cannot break the tie.

No number of extra iterations helps. This failure mode defeats plain BP on practical quantum codes (color codes, surface codes with short cycles).
:::

## Break the tie with OSD

**BP proposes, OSD decides.** Ordered-statistics decoding keeps BP's work: it uses BP's soft output to make a *decisive* guess.

qliff's `bposd` runs the ldpc package's OSD with the combination sweep, at `osd_order=7` by default. BP+OSD comes from Panteleev and Kalachev ([arXiv:1904.02703](https://arxiv.org/abs/1904.02703)), and the combination sweep from Roffe and others ([arXiv:2005.07016](https://arxiv.org/abs/2005.07016)). The recipe:

1. **Order by reliability.** Sort the mechanisms by $|L_m|$, most confident first. BP cannot decide *between* $e_0$ and $e_1$, but it *is* sure that $e_2,e_3$ stayed quiet.
2. **Solve a full-rank core exactly.** Walk that ordered list and Gaussian-eliminate over $\mathbb{F}_2$. This pulls out a most-reliable set of independent pivot columns $\mathcal{P}$. Solve that square system $H_{\mathcal{P}}\,\hat e_{\mathcal{P}} \;=\; s \pmod 2$, with the free columns set to 0. The answer reproduces the syndrome, and the oscillation is gone.
3. **Try small changes.** Put in each free column alone, and each pair of the first 7 free columns, then solve the pivots again around it. Keep the likeliest answer found.

<div class="qtut">
<figure class="q-fig">
  <div class="q-fig-title">BP + OSD</div>
  <p><strong>Step 1: reliability order.</strong> Columns most reliable first. Bar length is the posterior reliability |L| (heat capped at 5). BP is sure e2, e3 stayed quiet but cannot break the e0, e1 tie.</p>
  <ul class="q-bars">
    <li style="--v:.91;--c:var(--x)"><b>e2 <span class="q-chip" style="--c:var(--accent)">pivot</span></b><span class="q-track"></span><i>4.56</i></li>
    <li style="--v:.91;--c:var(--x)"><b>e3 <span class="q-chip" style="--c:var(--muted)">free</span></b><span class="q-track"></span><i>4.56</i></li>
    <li style="--v:.17;--c:var(--z)"><b>e0 <span class="q-chip" style="--c:var(--accent)">pivot</span></b><span class="q-track"></span><i>0.83</i></li>
    <li style="--v:.17;--c:var(--z)"><b>e1 <span class="q-chip" style="--c:var(--muted)">free</span></b><span class="q-track"></span><i>0.83</i></li>
  </ul>
  <p><strong>Step 2: solved recovery.</strong> Solve the pivot core exactly (free columns = 0), then try the free columns alone and in pairs (order 7).</p>
  <p>order-0 (free = 0): <code>1000</code>, weight 1</p>
  <p>after order-7 search: <code>1000</code>, weight 1</p>
  <p><span class="q-chip" style="--c:var(--ok)">reproduces syndrome 110</span> BP + OSD recovers <code>e0</code> where plain BP spun forever.</p>
  <ul class="q-legend">
    <li style="--c:var(--accent)">pivot column (solved exactly)</li>
    <li style="--c:var(--muted)">free column</li>
    <li style="--c:var(--ok)">syndrome-matching recovery</li>
  </ul>
  <div class="q-fig-note">OSD applied to BP's stuck output. Columns are listed most reliable first. Solving the pivot core exactly forces a syndrome-matching recovery.</div>
</figure>
</div>

::: tip Why qliff ships BP+OSD

OSD turns BP's *almost-an-answer* into a low-weight recovery that always matches the syndrome. BP+OSD works on the **general bipartite graph**.

That includes *non-graphlike* codes (color codes, dense LDPC codes), where a detector touches more than two errors and MWPM can only decode a split of the model. That generality is why it sits beside matching in qliff's [decoder set](/decoders).
:::

## Build it yourself {#implementation}

The demos above run sum-product BP in the browser. The same algorithm fits in a page of Python. Below are three levels: pseudocode for the message schedule, a NumPy version you can change, and the decoder qliff ships.

### Read the pseudocode

One BP decode is an initialise, iterate, read-out loop over the Tanner graph. Everything lives on the edges where $H_{cm} = 1$.

```text
BP(H, priors, syndrome, max_iter):
    for each mechanism m:                        # initialise from the priors
        llr[m] = log((1 - priors[m]) / priors[m])
        msg_v2c[m -> c] = llr[m]          for every check c with H[c, m] = 1

    for iter in 1 .. max_iter:
        for each check c:                        # check -> variable (tanh rule)
            sign = -1 if syndrome[c] = 1 else +1
            msg_c2v[c -> m] = 2 * atanh(sign * product over m' != m
                                        of tanh(msg_v2c[m' -> c] / 2))

        for each mechanism m:                    # variable -> check
            msg_v2c[m -> c] = llr[m] + sum over c' != c of msg_c2v[c' -> m]

        for each mechanism m:                    # marginals + hard decision
            L[m] = llr[m] + sum over all c of msg_c2v[c -> m]
            e_hat[m] = 1 if L[m] < 0 else 0

        if H @ e_hat = syndrome (mod 2):         # converged: stop
            return e_hat

    return e_hat                                 # stuck: hand L to OSD
```

### Run it without qliff

The same loop in NumPy. It runs first on the 7-bit repetition code from the message-passing demo (true error on bit 3), then on the degenerate trap.

The trap's transcript shows the split beliefs. $e_0$ and $e_1$ carry the same posterior, and its sign flips every iteration.

So the hard decision alternates between `1100` and `0000`. An order-0 OSD step then breaks the tie, as the figure above shows: the reliability *ranking* is stable even though the signs never settle.

```python run
import numpy as np


def run_bp(H, priors, syndrome, iters):
    """Log-domain sum-product BP; returns the posterior LLRs after each iteration."""
    n_checks, n_vars = H.shape
    prior_llr = np.log((1.0 - priors) / priors)

    # messages live on the edges of the Tanner graph (where H[c, m] == 1)
    var_to_check = np.where(H == 1, prior_llr[np.newaxis, :], 0.0)
    check_to_var = np.zeros((n_checks, n_vars))
    history = []

    for _ in range(iters):
        # check -> variable: the tanh rule, sign flipped by lit detectors
        for c in range(n_checks):
            sign = -1.0 if syndrome[c] == 1 else 1.0
            for m in range(n_vars):
                if H[c, m] == 0:
                    continue
                prod = sign
                for m2 in range(n_vars):
                    if H[c, m2] == 1 and m2 != m:
                        prod = prod * np.tanh(var_to_check[c, m2] / 2.0)
                prod = np.clip(prod, -1.0 + 1e-12, 1.0 - 1e-12)
                check_to_var[c, m] = 2.0 * np.arctanh(prod)

        # variable -> check: prior plus every OTHER check's message
        posterior = prior_llr + check_to_var.sum(axis=0)
        var_to_check = np.where(H == 1, posterior[np.newaxis, :] - check_to_var, 0.0)
        history.append(posterior)

    return history


# the 7-bit repetition code from the demo: check c compares bits c and c+1
n = 7
H_rep = np.zeros((n - 1, n), dtype=np.uint8)
for c in range(n - 1):
    H_rep[c, c] = 1
    H_rep[c, c + 1] = 1

priors = np.full(n, 0.06)
true_error = np.array([0, 0, 0, 1, 0, 0, 0], dtype=np.uint8)
syndrome = (H_rep @ true_error) % 2
print(syndrome)

history = run_bp(H_rep, priors, syndrome, iters=10)
decision = (history[-1] < 0).astype(np.uint8)
print(decision)
print(np.array_equal((H_rep @ decision) % 2, syndrome))

# the degenerate trap: d0 touches all four mechanisms, d1 and d2 pair them up
H_trap = np.array([
    [1, 1, 1, 1],
    [1, 1, 0, 0],
    [0, 0, 1, 1],
], dtype=np.uint8)
trap_priors = np.full(4, 0.08)
trap_syndrome = np.array([1, 1, 0], dtype=np.uint8)

trap_history = run_bp(H_trap, trap_priors, trap_syndrome, iters=6)
for it, L in enumerate(trap_history, start=1):
    hard = (L < 0).astype(np.uint8)
    print(it, np.round(L, 2), hard)


def osd0(H, syndrome, posterior):
    """OSD order 0: sort columns by |LLR|, GF(2)-eliminate, solve pivots (free = 0)."""
    n_checks, n_vars = H.shape
    order = np.argsort(-np.abs(posterior), kind="stable")
    rows = np.column_stack([H, syndrome]).astype(np.uint8)
    pivot_row = {}
    rank = 0

    for col in order:
        if rank == n_checks:
            break
        hits = [r for r in range(rank, n_checks) if rows[r, col] == 1]
        if len(hits) == 0:
            continue  # dependent on earlier pivots: stays a free column
        rows[[rank, hits[0]]] = rows[[hits[0], rank]]
        for r in range(n_checks):
            if r != rank and rows[r, col] == 1:
                rows[r] ^= rows[rank]
        pivot_row[col] = rank
        rank += 1

    recovery = np.zeros(n_vars, dtype=np.uint8)
    for col, r in pivot_row.items():
        recovery[col] = rows[r, n_vars]

    return recovery


# the reliability ranking is decisive even though the signs never settled
print(np.argsort(-np.abs(trap_history[-1]), kind="stable"))

recovery = osd0(H_trap, trap_syndrome, trap_history[-1])
print(recovery)
print((H_trap @ recovery) % 2)
```

### Run it with qliff

[`bposd`](/api/decoders#bposd) is the Rust port of the ldpc package's BP+OSD: product-sum BP, then OSD with the combination sweep at `osd_order=7`. [`bp`](/api/decoders#bp) is BP alone.

Below, the 6.6.6 [color code](/codes) on a torus has weight-6 checks, so one fault can flip many detectors. [`mwpm`](/decoders) decodes only `dem.graphlike()`, which leaves out the faults it cannot split into edges (it warns how many). BP alone gets stuck on some shots. BP+OSD decodes the full model.

```python run
from qliff.codes import hex_color
from qliff.decoders import bp, bposd, mwpm
from qliff.noise import Depolarize

# the 6.6.6 color code on a torus: two rounds of checks under depolarizing noise
exp = hex_color(3).memory(rounds=2).noise(Depolarize(0.003))
dem = exp.dem()
print(dem)

H, priors, observables = dem["Z"].check_matrix()
print(H.shape, dem["Z"].is_graphlike(), dem["Z"].max_degree())

shots = exp.sample(500, seed=7)
print("bposd", bposd(shots).fails)
print("bp   ", bp(shots).fails)
print("mwpm ", mwpm(shots).fails)
```

BP+OSD is general, but not *optimal*: OSD's search is a heuristic, not a sum over every error. The [next chapter](./tn) contracts a tensor network to do that sum: **exact maximum-likelihood decoding**, weighing every consistent error at once.
