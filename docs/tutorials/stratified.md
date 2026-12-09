---
title: Sort shots by fault count
outline: 2
---

# Sort shots by fault count <Badge type="info" text="Tutorial 07 of 10" />

<script setup>
import GammaWall from '../_tut/stratified/GammaWall.svelte'
import MassBars from '../_tut/stratified/MassBars.svelte'
import SignTally from '../_tut/stratified/SignTally.svelte'
</script>

## Start from a damped patch

[Tutorial 06](./noise) built a sampler for non-Pauli noise. It runs a channel a stabilizer
simulator cannot hold, such as amplitude damping, as a signed sum of branches the simulator can
run. For `AMPLITUDE_DAMP(0.05)` those branches are $I, Z$, and $R$, with weights:

$$
q_I = 0.962340, \qquad q_Z = -0.012340, \qquad q_R = 0.050000 .
$$

To take one shot, the location draws a branch with probability $|q_k|/\gamma$. It multiplies the
shot's running weight by $\operatorname{sign}(q_k)\,\gamma$, where:

$$
\gamma \;=\; \sum_k |q_k| \;=\; \sqrt{1-p}+p \;=\; 1.024679 .
$$

This $\gamma$ is what the page is about. A Pauli channel has every $q_k \ge 0$ and $\gamma = 1$. A
channel the simulator cannot hold needs a negative weight, and $\gamma$ measures how far above 1
that pushes it. It is the price of running one location.

Now put nine of them in a circuit: a distance-3 rotated surface patch ([Choose a code](/codes)),
one round, in both bases. A [`GAD`](/api/noise#GAD) noise piece at rate 0.05 (plain amplitude
damping) lands once on each of the nine code qubits, right before they are read.

Each of the nine locations multiplies the weight by its $\gamma$. So a shot that runs the whole
circuit comes back with magnitude:

$$
\Gamma \;=\; \prod_{i=1}^{9}\gamma_i \;=\; \gamma^{9} \;=\; 1.245352 .
$$

$\Gamma$ is the price of one shot. The page first shows why it is so expensive. Then it sorts the
shots by how many locations faulted. That computes the weights of the fault counts instead of
sampling them, but every shot still carries $\Gamma$, so the $\Gamma^2$ in the shot budget stays.

## Read the shot weights

Draw three thousand shots in each basis and look at the weights themselves, not their average:

```python run
import numpy as np

from qliff.codes import surface
from qliff.noise import GAD

# a distance-3 surface patch, one round, both bases: damping once on each of
# its 9 code qubits, right before they are read
memory = surface(3).memory(1).noise(GAD(0.05).at("measure").on(*range(9)))
shots = memory.sample(3000, seed=7)
for basis, s in shots.items():
    w = s.weights
    print(f"{basis}: distinct |w| {np.unique(np.abs(w).round(6))}, {(w > 0).sum()} plus, {(w < 0).sum()} minus")
```

Three thousand shots, **one** distinct magnitude. Every shot came back carrying $\Gamma = 1.245352$,
and only the sign differed between them.

<figure class="q-fig">
  <div class="q-fig-title">3000 weighted shots, one magnitude</div>
  <ul class="q-legend">
    <li style="--c:var(--ok)">weight = +&Gamma;</li>
    <li style="--c:var(--bad)">weight = -&Gamma;</li>
  </ul>
  <ul class="q-bars">
    <li style="--v:.905;--c:var(--ok)"><b>+1.245352</b><span class="q-track"></span><i>2715</i></li>
    <li style="--v:.095;--c:var(--bad)"><b>-1.245352</b><span class="q-track"></span><i>285</i></li>
  </ul>
  <div class="q-fig-note">Bar length is the shot count, color is the sign of the weight (X basis, seed 7). There is no third bar and no spread: the weights of this circuit are two spikes at &plusmn;&Gamma;.</div>
</figure>

That is no coincidence: it is the sampling rule. At every noise location the shot's weight
multiplies by $\operatorname{sign}(q_k)\,\gamma$. Its size is $\gamma$ whether the location fired
the identity branch or a fault branch. After $A$ locations:

$$
|w| \;=\; \prod_{i=1}^{A} \gamma_i \;=\; \Gamma \qquad\text{for every shot, always.}
$$

So a flat estimate of the logical error rate is the mean of $N$ numbers, each $+\Gamma$, $-\Gamma$
or $0$. The answer is a probability of order $10^{-2}$ or smaller, so the estimator asks cancellation
to do all the work.

Its standard error grows by $\Gamma$ over the Pauli case, so the shot budget grows by $\Gamma^2$
(the [LER page](./ler) uses the same rule for coherent noise):

$$
N_{\text{flat}} \;=\; \Gamma^2\,N_{\text{binom}},
\qquad
N_{\text{binom}} \;=\; \frac{1-\mathrm{LER}}{\mathrm{LER}\cdot \varepsilon^2}
\ \ \text{for a relative bar } \varepsilon .
$$

$\Gamma$ is a product over **every** noise location, so it grows exponentially with the size of
the experiment. Keep $p = 0.05$ and run $d$ rounds of a distance-$d$ patch:

<figure class="q-fig">
  <div class="q-fig-title">Gamma across surface-code sizes (amplitude damping, p = 0.05, d rounds)</div>
  <ul class="q-legend">
    <li style="--c:var(--muted)">noise locations A = d<sup>2</sup> &times; d</li>
    <li style="--c:var(--bad)">flat shot-budget factor &Gamma;<sup>2</sup></li>
  </ul>
  <table>
    <thead>
      <tr><th>distance d</th><th>locations A</th><th>&Gamma;</th><th style="color:var(--bad)">&Gamma;<sup>2</sup></th></tr>
    </thead>
    <tbody>
      <tr><td>3</td><td>27</td><td>1.93</td><td style="color:var(--bad)">3.7</td></tr>
      <tr><td>5</td><td>125</td><td>21.06</td><td style="color:var(--bad)">4.4 x 10<sup>2</sup></td></tr>
      <tr><td>7</td><td>343</td><td>4282</td><td style="color:var(--bad)">1.8 x 10<sup>7</sup></td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">&Gamma; = &gamma;<sup>A</sup> with &gamma; = 1.024679, one location on each code qubit each round. Each step in d multiplies the shot budget by orders of magnitude while the physics stays the same.</div>
</figure>

A full circuit-level model puts a noise location after every gate, not once per code qubit per
round, and that pushes the same numbers much harder.

The paper this estimator comes from ([arXiv:2512.07304](https://arxiv.org/abs/2512.07304), Myers,
Teo, Mishra, Chai and Hui Khoon Ng at CQT, NUS) reports $\Gamma = 2.83$, $141$ and $8.6\times 10^{5}$ at $d = 3, 5, 7$ for amplitude
damping.

It reports $\Gamma = 6.6\times 10^{17}$ at $d = 3$ for coherent $R_Z$ noise. At
$6.6\times 10^{17}$ there is no shot budget. That is the wall.

**The Gamma wall**

<SvelteIsland :component="GammaWall" />

Legend:
- purple curve = $\Gamma = \gamma^A$ against noise locations $A$ (log y)
- red dot = the selected $A$
- `Pauli shots` = the binomial budget at a 10% bar
- `flat shots` = `Pauli shots` times $\Gamma^2$

## Split the shots into strata

The move is to split the shots into **strata** by their **fault count** $k$: how many of the $A$
locations took a branch other than the identity.

Every shot lands in one stratum, so the answer splits with them. Write $f$ for a shot's score (1
when the decoder is wrong, or the value of a Pauli):

$$
\langle f\rangle \;=\; \sum_{k=0}^{A} m_k\,F_k ,
$$

where $m_k$ is the stratum's total **signed quasiprobability mass** and $F_k$ the **mean score given
$k$ faults**. Nothing is approximated: this is the law of total probability, written for a signed
measure.

The point is that $m_k$ need not be sampled. Sum up location $i$ by two numbers: $a_i$, the weight
of its identity branch, and $b_i$, the summed weight of all its fault branches. Every location's
weights sum to one (the channel preserves the trace), so:

$$
a_i + b_i = 1 \qquad\text{for every location.}
$$

Choosing a branch at each location is then choosing one term of the product $\prod_i (a_i + b_i)$.
Collecting the terms with $k$ fault factors reads off a polynomial coefficient:

$$
\sum_k m_k\,x^k \;=\; \prod_{i=1}^{A}\big(a_i + b_i\,x\big) ,
\qquad
m_k = [x^k]\prod_i (a_i + b_i x).
$$

qliff computes the masses this way (`qliff/expect.py`), one product per kind of location. For the
running example, $a = q_I = 0.962340$ and $b = q_Z + q_R = 0.037660$ at every location:

```python run
import numpy as np
from numpy.polynomial.polynomial import polypow

from qliff.noise.channel import make_channel

w = np.array([w for w, _ops in make_channel("AMPLITUDE_DAMP", 0.05).branches((0,))])
a, b = w[0], w[1:].sum()  # the identity's weight, the summed fault weight
gamma = np.abs(w).sum()
phi = np.abs(w[1:]).sum() / gamma  # the sampler's odds of a fault
mass = polypow([a, b], 9)  # m_k: the coefficients of (a + b x)^9
pk = polypow([1 - phi, phi], 9)  # P(k): what the sampler draws
for k in range(4):
    print(f"k={k}  mass {mass[k]:+.6f}  P(k) {pk[k]:.6f}  mean sign {mass[k] / (gamma**9 * pk[k]):.6f}")
```

Two distributions, not one, and they differ:

- $m_k$ is the **truth**: the signed mass the channel puts on $k$ faults, summing to 1.
- $P(k)$ is what the **sampler** draws: the Poisson-binomial of the fault odds
  $\varphi_i = \text{gfault}_i/\gamma_i$ of each location. Here $\text{gfault}_i = \sum_{k \ne
  I}|q_k|$ is the location's summed **absolute** fault weight.

The split between the two is the crux. The mass comes from the **signed** fault weight $b_i$, and
the sampler draws from the absolute $\text{gfault}_i$. The last column, $m_k/(\Gamma P(k))$,
measures the gap between them, and the next section is what it costs.

::: info The masses are signed in general
For amplitude damping both $a$ and $b$ come out positive, so every $m_k$ here is positive. The
masses then read like an ordinary probability distribution, but that is a property of this channel,
not of the method.

Nothing forces $a_i$ or $b_i$ to be non-negative. Where they are not, some $m_k$ are negative, and
the mean score $F_k$ is a ratio of signed masses that can fall outside $[0,1]$. Only the total
$\sum_k m_k F_k$ has to be a probability.
:::

**Where the answer lives**

<SvelteIsland :component="MassBars" />

Legend:
- purple bar = $m_k$, the signed mass of stratum $k$ (red if negative)
- gray bar = $P(k)$, what the sampler draws from
- `mean sign` = $m_k / (\Gamma\,P(k))$

## Sample inside one stratum

Now sample **inside** a stratum. Fix $k$ and draw $k$ faulty locations from the Poisson-binomial.
At each of them, draw a fault branch with probability $|w|/\text{gfault}_i$.

Write $S$ for the chosen fault set. The shot's true weight and the probability of drawing it are:

$$
w_{\text{true}} = \prod_{i\notin S} a_i \prod_{i\in S} w_{j_i},
\qquad
\Pr[\text{shot}] = \frac{1}{P(k)}\prod_{i\notin S}\frac{a_i}{\gamma_i}\prod_{i\in S}\frac{|w_{j_i}|}{\gamma_i},
$$

using $1-\varphi_i = a_i/\gamma_i$ and $\varphi_i = \text{gfault}_i/\gamma_i$. Divide, and every
$a_i$ and every $|w_{j_i}|$ cancels:

$$
\frac{w_{\text{true}}}{\Pr[\text{shot}]} \;=\; \Gamma\,P(k)\;\prod_{i\in S}\operatorname{sign}(w_{j_i}) \;=\; \Gamma\,P(k)\cdot \sigma ,
$$

with $\sigma = \pm 1$ the product of the chosen branches' signs. **Every shot in stratum $k$ carries
the same weight up to that sign.** The natural first move is to estimate $F_k$ as a **ratio**,
dividing that shared weight out:

$$
\widehat F_k^{\;\text{ratio}} \;=\; \frac{\sum_{\text{shots in }k} \sigma\, f}{\sum_{\text{shots in }k} \sigma} .
$$

The shared factor $\Gamma\,P(k)$ divides out of the top and the bottom. This is the
self-normalization, and it is why qliff's replay of a fault set hands back signs, never $\Gamma$.

The estimator takes the shots per stratum explicitly. [`neyman_counts`](/api/expect#neyman_counts)
spreads a budget over the strata: in proportion to $P(k)$ when no spreads are given, at least two
shots each, heaviest first.

```python run
from numpy.polynomial.polynomial import polypow

from qliff.expect import neyman_counts

phi = 0.062340 / 1.024679  # the fault odds of one AMPLITUDE_DAMP(0.05) location
pk = polypow([1 - phi, phi], 9)
print(neyman_counts({k: p for k, p in enumerate(pk) if p > 0.0}, None, 3000))
```

The ratio's bottom is a **sampled** sum of $\pm 1$ signs, and the next section shows it decays like
$r^k$. Once it is small, dividing by it is dividing by noise. So qliff does not take the ratio.

The expectation of the bottom is already known: $\mathbb E[\sigma] = r_k = m_k/(\Gamma P(k))$, the
mean-sign column above. Instead of dividing by a noisy estimate of $r_k$, subtract the known $r_k$
as a **control variate**:

$$
y \;=\; \sigma\, f \;-\; \beta\,(\sigma - r_k),
\qquad
\widehat{\langle f\rangle} \;=\; \sum_k \Gamma\,P(k)\;\overline{y_k} .
$$

$\mathbb E[\sigma] = r_k$ holds exactly, so $\mathbb E[y] = \mathbb E[\sigma f]$ for **any**
$\beta$. The estimate is unbiased, and there is no bottom to blow up.

The coefficient $\beta$ is the variance-optimal $\mathrm{Cov}(\sigma f,\,\sigma)/\mathrm{Var}(\sigma)$,
computed leaving one shot out, so it never scores the shot it was fit on. At $\beta = 0$ it is the
plain mean inside the stratum, $\Gamma P(k)\,\overline{\sigma f}$, and the control variate only
shrinks the variance from there.

That is [`Circuit.expect`](/api/circuit#Circuit-expect) with `stratify=True`, where $f$ is the value
of a Pauli on each shot's final state. It is the default under signed noise. Two consequences:

- **$\Gamma$ is still in the error bar.** A stratum-$k$ shot adds $\Gamma P(k)\,y$ to the estimate,
  and the strata's $\Gamma P(k)$ sum to $\Gamma$: a stratified shot weighs as much as a flat one.
  What the strata remove is the noise of the fault count itself, since $P(k)$ is computed, not
  sampled. Myers, Teo, Mishra, Chai and Ng ([arXiv:2512.07304](https://arxiv.org/abs/2512.07304))
  also find that stratification does not lower the sign cost.
- **The $k=0$ stratum is free.** Every $k=0$ shot is the same run with the identity everywhere, so
  $F_0$ is evaluated, not estimated. On the running example that one run settles 70.8% of the
  answer. The pilot still seats $k=0$ by $P(0)$, but its zero spread sends the rest of the budget to
  the strata that vary.

<figure class="q-fig">
  <div class="q-fig-title">The two ledgers, side by side</div>
  <ul class="q-legend">
    <li style="--c:var(--bad)">flat importance sampling</li>
    <li style="--c:var(--accent)">stratified, control-variate</li>
  </ul>
  <table>
    <thead>
      <tr><th></th><th style="color:var(--bad)">flat</th><th style="color:var(--accent)">stratified</th></tr>
    </thead>
    <tbody>
      <tr><td>each shot carries</td><td style="color:var(--bad)">signed weight &plusmn;&Gamma;</td><td style="color:var(--accent)">sign &plusmn;1 + stratum k</td></tr>
      <tr><td>estimator</td><td style="color:var(--bad)">mean(w &middot; f)</td><td style="color:var(--accent)">&Sigma;<sub>k</sub> &Gamma;P(k) &middot; mean(y<sub>k</sub>)</td></tr>
      <tr><td>weights of the fault counts</td><td style="color:var(--bad)">sampled</td><td style="color:var(--accent)">computed</td></tr>
      <tr><td>k = 0 stratum</td><td style="color:var(--bad)">about 57% of shots</td><td style="color:var(--accent)">pilot share only, exact</td></tr>
      <tr><td>noise that remains</td><td style="color:var(--bad)">&Gamma; across all A locations</td><td style="color:var(--accent)">the same &Gamma;, as sign cancellation across k faults</td></tr>
    </tbody>
  </table>
  <div class="q-fig-note">Both estimators are unbiased for the same quantity, and both run the same kind of shots. They differ in what each shot may carry, and so in what sets the error bar.</div>
</figure>

## Watch the signs cancel

Cancelling $\Gamma$ does not remove the sign problem: it moves it. The sign here is the
quasiprobability sign $\operatorname{sign}(q_k)$ each branch carries. The estimator keeps every one
of them, because the ratio is built from nothing else. What changes is where their cost lands.

Take the expectation of the ratio's bottom. A faulty location picks fault branch $j$ with
probability $|w_j|/\text{gfault}_i$, so its mean sign is:

$$
r_i \;=\; \sum_j \frac{|w_j|}{\text{gfault}_i}\operatorname{sign}(w_j) \;=\; \frac{b_i}{\text{gfault}_i} ,
$$

the ratio of the location's **signed** fault weight to its **absolute** one. With identical
locations the mean sign of a stratum-$k$ shot is $r^k$, the mean-sign column above:
$m_k/(\Gamma P(k)) = r^k$. For amplitude damping:

$$
r \;=\; \frac{q_R + q_Z}{q_R + |q_Z|} \;=\; \frac{0.037660}{0.062340} \;=\; 0.604114 \quad (p = 0.05),
$$

and it barely moves with $p$: 0.6008 at $p=0.01$, 0.6041 at $p = 0.05$, 0.6180 at $p=0.2$.
Coherent $R_Z$ is harsher, $r \approx 0.22$ at $\theta = 0.05$ and $0.27$ at $\theta = 0.2$,
because two of its three fault branches ($Z$ and $S^\dagger$) carry negative weight.

The measured signs match. A flat sample with `truth=True` keeps each shot's faults in
[`Shots.truth`](/api/shots#Shots-truth), so you can sort its shots by fault count:

```python run
import numpy as np

from qliff.codes import surface
from qliff.noise import GAD

memory = surface(3).memory(1).noise(GAD(0.05).at("measure").on(*range(9)))
shots = memory.sample(3000, seed=7, truth=True)
for basis, s in shots.items():
    k = np.diff(s.truth.fault_ptr)  # faults per shot
    sign = np.sign(s.weights)
    for j in range(4):
        pick = k == j
        print(f"{basis} k={j}  n {pick.sum():4d}  sum(sign) {sign[pick].sum():+5.0f}  mean {sign[pick].mean():+.4f}")
```

At $k=1$ the signs lean about $+0.62$ against an expected $0.60$, and the stratum is well resolved.
By $k=3$ the 34 to 38 shots net $+8$ to $+12$, and past that $r^k$ sinks into the sampling noise.

The control variate removes the ratio's failure of dividing by a number that vanishes. But it cannot
make information the signs no longer carry. As $r^k \to 0$ each $y$ is almost pure sign and little
signal, so $\mathrm{Var}(y)$ climbs and the stratum's part turns noisy.

Nothing divides by zero, but a stratum whose signs have washed out still spends shots for almost
nothing.

Notice the exponent. $\Gamma$ is exponential in $A$, the number of **locations**. The cancellation
that survives is exponential in $k$, the number of **faults**. They are one cost counted two ways:
$\Gamma P(k) = m_k / r^k$, so the strata's weights sum to $\Gamma$ again.

Stratification moves the cost from the fault count to the signs, and it does not remove it. The
[last section](#cost) puts measured numbers on it.

**Sign cancellation inside one stratum**

<SvelteIsland :component="SignTally" />

Legend:
- green `+` = shot sign $+1$
- red `-` = shot sign $-1$
- filled cell = decoder wrong
- `sum(sign)` = net sign of the stratum (washes out as $r^k$)

## Check the Pauli case

Everything above collapses to something ordinary when the noise is Pauli. Every branch has
$q_k \ge 0$, so $\gamma = 1$ and $\Gamma = 1$. The signed fault weight equals the absolute one, so
$r = 1$ and every shot's sign is $+1$. And $m_k$ is the Poisson-binomial $P(k)$ itself:

```python run
import numpy as np
from numpy.polynomial.polynomial import polypow

from qliff.noise.channel import make_channel

w = np.array([w for w, _ops in make_channel("X_ERROR", 0.08).branches((0,))])
a, b, phi = w[0], w[1:].sum(), np.abs(w[1:]).sum() / np.abs(w).sum()
mass, pk = polypow([a, b], 5), polypow([1 - phi, phi], 5)
print(mass[:4].round(8))
print(pk[:4].round(8))
print("identical:", np.allclose(mass, pk, atol=1e-12))
```

With every sign $+1$, the control variate's $(\sigma - r_k)$ term vanishes and $y = f$. So each
stratum adds $P(k)$ times its plain mean score.

The method is ordinary stratified sampling: split by fault count, score each part, and recombine
with known weights. The signs and the split into two distributions are all a non-Pauli channel adds.

::: details Worked example: stratum k = 1 of the damped patch

Nine locations, all the same, $a = 0.962340$ and $b = 0.037660$.

1. **Mass.** One location faults, the other eight do not, and there are nine ways to choose which:
   $m_1 = 9\,a^{8}b = 9 \times 0.962340^{8} \times 0.037660 = 0.249318$.
2. **Sampling odds.** The sampler's fault odds per location are
   $\varphi = \text{gfault}/\gamma = 0.062340/1.024679 = 0.060838$, so
   $P(1) = 9\,(1-\varphi)^{8}\varphi = 0.331392$. It draws stratum 1 more often than its mass
   deserves, because it draws from $|q|$, not $q$.
3. **Weight magnitude.** Every stratum-1 shot of the stratified estimator carries
   $\Gamma P(1) = 1.245352 \times 0.331392 = 0.412700$, times its sign.
4. **Mean sign.** The one faulty location picks $Z$ with probability
   $|q_Z|/\text{gfault} = 0.012340/0.062340 = 0.198$ and $R$ with probability $0.802$. So the mean
   sign is $0.802 - 0.198 = 0.604114 = r$. Times $\Gamma P(1)$ that is $0.249318 = m_1$: the
   identity $m_k = \Gamma P(k) r^k$ closes.
5. **The shots.** Of 3000 shots, `neyman_counts` seats 989 at $k = 1$. In the flat sample above,
   the X basis drew 923 shots at $k = 1$, whose signs net $+573$ against an expected
   $923 \times 0.604 = 558$.

**Result:** the 0.249318 of the answer that lives at $k = 1$ is known before a single shot is
taken. The shots of stratum 1 are spent only on $F_1$, and each adds its $\Gamma P(1) = 0.4127$,
times its sign, to the estimate.

:::

## Measure what it costs {#cost}

The control variate needs no crossover argument to be safe. At $\beta = 0$ it is a stratified flat
mean, and the optimal $\beta$ only lowers the variance from there. So it is never worse than flat
by more than sampling noise.

What is left to ask is how much it wins, and the sign decay $r^k$ caps that. Past the zone the
signs resolve, a stratum's shots carry almost no information, however many you take.

Measure it with `Circuit.expect`. Nine qubits start in $\ket +$ and pass through layers of
damping, one location on each qubit per layer. Each damping shrinks $\langle X\rangle$ by
$\sqrt{1-p}$, so the truth is known. The block prints the spread of 8 seeds, 2000 shots each:

```python run
import numpy as np

from qliff import Circuit

p = 0.05
print("layers  A   Gamma  truth   flat spread  stratified spread")
for layers in (2, 4, 6):
    c = Circuit(9).H(*range(9))
    for _ in range(layers):
        c.AMPLITUDE_DAMP(list(range(9)), p)  # one damping location on each qubit
    spread = {}
    for stratify in (False, True):
        runs = [c.expect("X" * 9, shots=2000, seed=s, stratify=stratify) for s in range(8)]
        spread[stratify] = np.std(runs)
    gamma = (np.sqrt(1 - p) + p) ** (9 * layers)
    truth = (1 - p) ** (9 * layers / 2)  # each damping shrinks <X> by sqrt(1 - p)
    print(f"{layers:6d}  {9 * layers}  {gamma:5.2f}  {truth:.4f}  {spread[False]:11.4f}  {spread[True]:17.4f}")
```

Here the strata cut the spread 2.6 to 5.6 times at every size. Three things set how far ahead
they get:

- **How badly the signs cancel.** The discount per fault is $r^k$. Amplitude damping's $r = 0.604$
  is steep, so within a handful of faults a stratum's signs wash out. A channel whose fault
  branches are mostly positive has $r$ near 1 and barely pays.
- **Where the shots go.** `Circuit.expect` spends a quarter of the shots on a pilot in proportion
  to $P(k)$ and measures each stratum's spread $\sigma_k$. It spends the rest by Neyman allocation,
  $n_k \propto P(k)\,\sigma_k$ (both through `neyman_counts`). The $\sigma_k$ factor is the win: it
  moves shots off the strata that never vary and onto the ones that carry the answer.
- **How large $\Gamma$ is.** It sets the error bar of both estimators, since the stratified weights
  sum to $\Gamma$ too. At $\Gamma \approx 2$ the gain is modest in absolute terms. At
  $\Gamma = 8.6\times 10^{5}$ neither gives a usable number.

::: warning A stratum the budget could not seat is missing, not conservative
`neyman_counts` seats two shots per stratum, heaviest first, only while the budget lasts. The strata
no shot reached may hold more than 0.1% of the absolute quasiprobability mass. Then
`Circuit.expect` raises a `RuntimeWarning` that names the share.

That share is the part of the answer the run did not look at: a bias, not noise. On the running
example every stratum is seated. Raise `shots` when it fires.
:::

## Count faults in frames {#frame}

`Circuit.expect` runs the estimator above on the per-shot path. For a failure rate,
[`qliff.rate`](/api/sweep#rate) samples by fault count wherever the frame sampler holds the
program, and samples directly elsewhere. There is no switch.

The frame holds Pauli and reset branches, signed ones too such as exact damping, gates that fail,
and leakage. Here it is on the running patch, decoded with [`mwpm`](/decoders), in both bases:

```python run
from qliff import rate
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import GAD

memory = surface(3).memory(1).noise(GAD(0.05).at("measure").on(*range(9)))
for basis, (value, error) in rate(memory, mwpm, shots=4000, seed=0).items():
    print(f"{basis}: failure rate {value:.4f} +- {error:.4f}")
```

The frame cannot fix how many faults a shot has, since it draws every fault site by its own coin,
64 shots a word. It tilts the coins instead: every site's odds of a fault are multiplied by one
factor $\lambda$.

A fault set $S$ then has probability $Q(S) = P(S)\,\lambda^{|S|}/Z(\lambda)$, with
$Z(\lambda) = \prod_i (1 - \varphi_i + \lambda\varphi_i)$. Given its count $k$, a shot's faults are
drawn as they are untilted, and a shot of count $k$ weighs:

$$
\frac{P(k)}{Q(k)} \;=\; Z(\lambda)\,\lambda^{-k},
$$

computed, not sampled, at every $k$. No count is cut off. The frame counts each shot's faults as it
draws them.

A signed table's site is drawn by $\varphi_i = \text{gfault}_i/\gamma_i$, so that is its coin here
too. Each shot keeps its signed weight beside $P(k)/Q(k)$.

A run has two parts:

1. A pilot of an eighth of the shots decodes count after count. It starts from the mean plus
   $6(\sqrt{\text{mean}}+1)$ and goes down, each count at the tilt whose mean is that count. It
   stops when a count has 20 failures or its share of what is left.
2. The rest are drawn at the one tilt that needs the fewest shots. A shot of count $k$ is decoded
   with a chance set by Neyman allocation on the pilot's failure rates.

Every count keeps a tenth of the shots flat sampling gives it, since failures can start lower than
the pilot saw. The count below the lowest one the pilot saw fail gets as many shots as that one,
and each count further down a quarter of the one above.

Where this design is not predicted to need half the shots of flat sampling, or the pilot sees no
failure, the rest is flat sampling. The pilot only sets these chances. Its shots are not reused, so
the estimate is unbiased.

Its error bar is the spread of the shots' weighted failures. With no failure at all it is the
Wilson bound of none.

A fault site that a hidden chain raises (Level, Coupler, a dying qubit) counts its base
coin, the rate at the chain's lowest level. The excess the chain adds is drawn as it is.

The weight $P(k)/Q(k)$ holds unchanged: given the base coins, the chain's path and the excess faults
have the same law at every tilt.

The excess faults are counted on untilted shots, and the design reads them as a shift of where
failures can start. Where they are a large share of the faults, the design is mostly flat sampling.

On a distance-5 surface memory (5 rounds, Z basis, depolarizing noise, `mwpm`), the shots to a 10%
relative error:

| p | flat sampling | flat shots over shots by count |
| --- | --- | --- |
| $10^{-3}$ | $2.5\times 10^{6}$ shots | 13 |
| $3\times 10^{-4}$ | $9.3\times 10^{7}$ shots | 357 |

A decode costs more by fault count, since its shots carry more faults. So the gain in time is
smaller than the gain in shots. Over 150 seeds the reported error bar is 0.93 to 1.0 times the
spread of the estimates (at $p = 3\times 10^{-4}$ and $10^{-3}$, 100,000 shots each).

There is no gain where the mean count is not far below the count at which failures start. A
distance-11 memory at $p = 10^{-3}$ has 7.5 faults a shot on average.

There the pilot finds no saving and the rest is flat sampling, so the pilot is the whole extra cost.

Its shots carry more faults and take longer to decode, so at 100,000 shots the run takes longer
than flat sampling. `qliff.rare` is the tool for that regime. Sorting by fault count does not
lower $\Gamma$ either: on signed shots each one still carries it.

## Build it yourself {#implementation}

Below is the page at three levels of detail: the two estimators in pseudocode, a NumPy brute force on four locations, and the qliff API.

### Read the pseudocode

The two estimators side by side, so the difference in structure shows at a glance:
what a shot carries, and how the strata recombine.

```text
# --- flat importance sampling (tutorial 06) --------------------------------
for shot in 1..N:
    weight = 1
    for location in circuit:
        draw branch k with probability |q_k| / gamma
        weight = weight * sign(q_k) * gamma        # |weight| = Gamma, always
    emit (detection events, weight)
answer = mean over shots of weight * f(shot)       # a mean of +-Gamma

# --- stratified, control-variate -------------------------------------------
a[i] = identity-branch weight of location i        # a[i] + b[i] = 1
b[i] = summed fault weight of location i
mass = coefficients of prod_i (a[i] + b[i] * x)    # computed, no sampling
phi[i] = gfault[i] / gamma[i]                      # sampling fault odds
P = poisson_binomial(phi)
Gamma = prod_i gamma[i]

answer = 0
for k with P(k) > 0:
    n_k  = shots for stratum k (pilot ~ P(k), then Neyman: n_k ~ P(k) * sigma_k)
    coef = Gamma * P(k)                            # stratum weight, computed
    r_k  = mass[k] / coef                          # known mean sign E[sign]
    sv = []
    wv = []
    for shot in 1..n_k:
        S = draw k faulty locations from P
        sign = product over i in S of sign(chosen branch weight)
        sv += [sign]
        wv += [sign * f(shot)]
    beta = leave_one_out Cov(wv, sv) / Var(sv)     # variance-optimal, no bias
    y    = [w - beta * (s - r_k) for s, w in zip(sv, wv)]
    answer = answer + coef * mean(y)               # unbiased, nothing to divide by
```

### Run it without qliff

Four locations in NumPy, small enough to brute-force. It builds the masses by
convolution and lists all $3^4$ branch choices to get the true failure rate. It checks
$\sum_k m_k F_k$ against it to the last digit, and confirms $m_k/(\Gamma P(k)) = r^k$, the identity
the whole page turns on.

```python run
import itertools

import numpy as np

p = 0.05
root = np.sqrt(1.0 - p)
q = np.array([(1.0 - p + root) / 2.0, (1.0 - p - root) / 2.0, p])  # I, Z, R
A = 4

# 1. Every location splits into an identity weight a and a summed fault weight b.
#    Trace preservation forces a + b = 1. The sampler sees the ABSOLUTE
#    sums instead, gfault and gamma, and those do not add up to 1.
a = q[0]
b = q[1:].sum()
gfault = np.abs(q[1:]).sum()
gamma = np.abs(q).sum()
print("a", round(a, 6), " b", round(b, 6), " a+b", round(a + b, 6))
print("gfault", round(gfault, 6), " gamma", round(gamma, 6))
print("phi", round(gfault / gamma, 6), " r = b/gfault", round(b / gfault, 6))

# 2. Stratum masses = the coefficients of x^k in prod_i (a + b x): exact, no sampling.
mass = np.array([1.0])
for _ in range(A):
    mass = np.convolve(mass, [a, b])
print("mass", np.round(mass, 6), " sum", round(mass.sum(), 12))

# 3. Brute force over every branch choice of the 4 locations. Each shot has a
#    true signed weight (the product of the q's) and a fault count k. Say the
#    shot is a logical error when two or more locations fired the reset branch.
true_ler = 0.0
per_k = np.zeros(A + 1)
for pick in itertools.product(range(3), repeat=A):
    weight = float(np.prod(q[list(pick)]))
    k = sum(1 for i in pick if i != 0)
    wrong = 1.0 if sum(1 for i in pick if i == 2) >= 2 else 0.0
    true_ler += weight * wrong
    per_k[k] += weight * wrong
print("true LER", round(true_ler, 8))

# 4. The identity the estimator rests on: LER = sum_k mass[k] * F_k. The
#    conditional rates are ratios of SIGNED masses, so they need not sit in [0, 1].
#    Only their mass-weighted sum has to be a probability.
f_k = per_k / mass
print("F_k ", np.round(f_k, 6))
print("sum_k mass[k]*F_k", round(float((mass * f_k).sum()), 8))

# 5. Flat sampling gives every shot the SAME magnitude, |w| = Gamma, so only
#    the sign moves. Within stratum k the magnitude is Gamma*P(k) and the mean sign
#    is r^k = mass/(Gamma*P(k)), the quantity the estimator turns into F_k.
phi = gfault / gamma
pk = np.array([1.0])
for _ in range(A):
    pk = np.convolve(pk, [1 - phi, phi])
print("Gamma", round(gamma**A, 6))
print("mean sign per stratum", np.round(mass / (gamma**A * pk), 6))
print("r^k                  ", np.round((b / gfault) ** np.arange(A + 1), 6))
```

### Run it with qliff

The examples above are the library side:

- `Shots.weights` for the flat weights, and `Shots.truth` for the fault counts.
- `neyman_counts` for the budget.
- `Circuit.expect(..., stratify=True)` for the stratified estimate.
- `qliff.rate` for failure rates by fault count.

Both estimators report their own error bar with `error=True`:

```python run
from qliff import Circuit

c = Circuit(9).H(*range(9)).AMPLITUDE_DAMP(list(range(9)), 0.05)
for stratify in (False, True):
    value, error = c.expect("X" * 9, shots=4000, seed=0, stratify=stratify, error=True)
    print(f"stratify={stratify}: {value:.4f} +- {error:.4f}")
print(f"exact: {0.95 ** 4.5:.4f}")
```

One circuit, two ways to spend a shot:

- Flat importance sampling multiplies $\operatorname{sign}(q)\,\gamma$ in at every location and
  hands the estimator a number of size $\Gamma$.
- Stratified sampling computes the masses of the fault counts, spends its shots on the mean score of
  each count, and subtracts the known mean sign. Each shot still weighs $\Gamma\,P(k)$.

What is left is the same sign problem, measured in faults, not in locations, plus the arithmetic of
which strata your budget reached. Both feed the same scoreboard: the [logical error rate](./ler),
its error bar, and the threshold.
