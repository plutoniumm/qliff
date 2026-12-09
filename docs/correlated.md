# Add correlated noise

Correlated noise strikes several qubits together, or remembers what happened before. In qliff it is first class:
each kind is a piece, and it adds to any noise with `+`.

Most of these pieces run on hidden chains. A hidden chain is a small Markov chain that each shot carries, one
per source. Its state multiplies the rates of the places near it, and it steps in time.

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Coupler, Crosstalk, Depolarize, Detune, Level

memory = surface(3).memory(3)
base = Depolarize(2e-3)
extras = {
    "none": None,
    "Crosstalk": Crosstalk(2e-3),
    "Level": Level((1, 5), start=(0.9, 0.1)),
    "Coupler": Coupler(1e-2, 1e-6, zz=0.2),
    "Detune": Detune(2e5),
}
for name, extra in extras.items():
    noise = base if extra is None else base + extra
    print(f"{name:9}", mwpm(memory.noise(noise).sample(20_000, seed=1)).fails)
```

## Use the shared words

Every correlated piece takes the same four words. You pass each one, and none is tuned for you:

- `strength`: how much.
- `range`: how far it reaches, as a distance on the layout. 0 reaches the qubit itself, `math.inf` the whole chip.
- `memory`: how long it lasts, in seconds.
- `shape`: how it falls off with distance. Use `"exp"`, `"gauss"`, `"step"`, or `"power"`. Or pass a function
  of distance / range that returns a number in [0, 1], and 1 at 0.

The layout is the device's. With no device it is the graph of the circuit's two-qubit gates. Four sampler
settings complete the words:

- `step`: when hidden states move. `"tick"` (the default) steps at every `circuit.tick()`, `"layer"` at every
  layer. A number of seconds steps at the first op at or after each multiple of it.
- `levels`: for `Detune`, how many states stand in for its continuous law.
- `metric`: `"graph"` counts couplers on the shortest path. `"euclid"` is the straight line, and needs qubit
  positions.
- `cutoff`: a fall-off below it counts as 0 (1e-3 by default). It bounds the reach.

`vary()` and a fit move a piece's rates only, such as `strength` for `Crosstalk` and `levels` for `Level`. The
layers and the ticks are explained in [Time a circuit](/timing).

## Correlate errors in space

`Crosstalk(strength, range=1.0, shape="step")` puts a two-qubit Pauli on two qubits near each other. The chance
is `strength * falloff(distance)`. [Reference](/api/noise#Crosstalk).

It lands in two kinds of place, by one rule:

- At the gates: two qubits gated in the same layer take it right after the later of their two gates. Each
  qubit's part moves there only through ops it commutes with.
- In idle time: two waiting qubits take it at the same rate per unit time. `strength` is a pair's error over
  one step of the circuit's gates.

`pauli` is `"ZZ"` (the default), `"XX"`, `"YY"`, or `"depolarize"`. At a gate, `"ZZ"` is written in each qubit's
gate frame: Z on a CX control, X on a CX target. `strength` is one number, or a dict by device pair. A pair the
dict leaves out takes none.

Re-aim it with `.after(*gates)` for the gates only, or `.idle()` for idle time only. `.spill(*gates)` makes every
gate spill onto every qubit near it, busy or idle, as a two-qubit depolarizing error.

## Set a hidden level

`Level(levels, start=None, memory=math.inf, moves=None)` is a hidden level. In state k the rates of
the pieces it acts on are multiplied by `levels[k]`. [Reference](/api/noise#Level).

How it moves:

- `start`: the chance that a shot starts in each state. By default every shot starts in state 0.
- `memory`: it is drawn again from `start`, at a rate of 1 / memory per second.
- `moves`: a table of rates, `moves[i][j]` per second from state i to state j, such as an onset
  `[[0, a], [b, 0]]`. Give `memory` or `moves`, not both.
- `share`: for two levels and no `start`, the share of shots that start in the second. A fit can search it.

Where it reaches:

- `range=math.inf` (the default): one level for the device.
- `range=0`: each qubit its own. `levels` may then be a row per device qubit.
- In between: one level per qubit, felt within reach by the fall-off. The levels a site feels multiply.
- `.after(*gates)`: only the places at those gates.

`by=` names pieces whose events put the level in its last state: a fault that fires, or a qubit that leaks.

## Spoil coupler gates

`Coupler(rate, memory, **paulis)` is an excitation on a pair's coupler, not on its qubits. Each two-qubit gate on
the pair excites the coupler with chance `rate`. [Reference](/api/noise#Coupler).

The excitation lasts `memory` seconds on average. While it lasts, every later gate on that pair takes the named
two-qubit Paulis, each with its chance, as in `Coupler(1e-2, 1e-6, zz=0.2)`. The gate that excites the coupler
is not spoiled by it.

`rate` and `memory` as two lists of k numbers are k kinds of excitation, each with its own lifetime. Every number
is one number or a dict by device pair. `.on(*pairs)` keeps it to those couplers.

## Drift rates in time

`Drift(strength, shape="linear")` multiplies the rates of other pieces by 1 + strength g(t), where t is the time
since the circuit began. It is known ahead, not random. [Reference](/api/noise#Drift).

The shapes of g:

- `"linear"`: g = t / over.
- `"exp"`: g = exp(t / over) - 1.
- `"step"`: g = 0 before `at` seconds, and 1 from then on.

`over` is the circuit's duration by default. `strength` goes down to -1, for a rate that improves.
`Drift(20.0, shape="step", at=2e-6).on(4)` is a qubit that turns bad during the run. A rate pushed out of
[0, 1] raises an error.

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Drift, Readout

memory = surface(3).memory(3)
base = Depolarize(1e-3) + Readout(1e-2)
drifts = {
    "every piece": Drift(2.0),
    "readout only": Drift(2.0, of="readout"),
    "qubit 4 turns bad": Drift(20.0, shape="step", at=2e-6).on(4),
}
print(f"{'none':17}", mwpm(memory.noise(base).sample(20_000, seed=1)).fails)
for name, drift in drifts.items():
    print(f"{name:17}", mwpm(memory.noise(base + drift).sample(20_000, seed=1)).fails)
```

## Vary rates between shots

`Clock(levels, order=None, period=None)` is a rate that follows the shot, not the time inside it. Shot i of a
run sits at time i * period. In it, the rates of other pieces are multiplied by `levels[k]`, with k the clock's
state. [Reference](/api/noise#Clock).

The state follows one of two laws:

- `order`: a known sequence, so shot i is in state `order[i % len(order)]`.
- A hidden chain over the shots, with `start`, `memory`, and `moves` as for `Level`. `period` is then needed.

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Clock, Depolarize

memory = surface(3).memory(3)
noise = Depolarize(2e-3) + Clock((1, 3), order=(0, 1))  # every second shot is 3 times as noisy
wrong = mwpm(memory.noise(noise).sample(20_000, seed=1)).wrong
for basis, w in wrong.items():
    print(basis, "even shots", int(w[0::2].sum()), "odd shots", int(w[1::2].sum()))
```

Only `Circuit.sample` runs the clock. `expect` and the estimators draw each shot's state from its long-run share.
`clock.shot(i)` is shot i alone. Two clocks multiply.

## Detune the qubits

`Detune(sigma, memory=math.inf)` is slow dephasing: T2* where a calibration gives the echo T2. Each qubit's
frequency is off by an offset held for the shot, normal with spread `sigma` in radians per second.
[Reference](/api/noise#Detune).

A wait of t turns the qubit by offset * t about Z. So its phase errors bunch, and they grow as the wait squared.
`Detune` lands in idle time.

Its options:

- `memory`: the offset is drawn again after that many seconds, at the piece's steps.
- `law=(sizes, odds)`: the sizes of the offset, in units of sigma, in place of the normal. Its sign is a coin.
- `shared=True`: one offset for every qubit, as an ion trap's field gives.

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Detune

memory = surface(3).memory(3)
for noise in (Depolarize(1e-3), Depolarize(1e-3) + Detune(2e5), Depolarize(1e-3) + Detune(2e5, shared=True)):
    print(mwpm(memory.noise(noise).sample(20_000, seed=1)).fails)
```

Dephasing fails the X memory and spares the Z memory.

## Aim a modifier

`Level`, `Drift`, and `Clock` are modifiers. A modifier lands nowhere itself. It changes the rates of other
pieces.

`of=` names the pieces a modifier acts on, by name or by place, as `without` does. `of=None`, the default, is
every other piece of the noise. `of="readout"` is the `Readout` piece alone.

What each modifier reaches:

- `Level`, `Clock`, and `Drift` reach every error: fault sites, leak and loss rates, record flips, reset
  failures, and readout crosstalk.
- `Level(by=...)` pushes a chain when a fault fires or a qubit leaks. A record flip pushes nothing.

Aim `Level` with `of=`, not `.on()`. `Drift` takes `.on(*qubits)` too.

A rate times its multiplier stops at a fault for sure, with no error.

A hidden rate cannot scale a signed weight, so a signed piece under a modifier raises. Use `noise.positive()`,
or aim the modifier away with `of=`. A `Level` whose levels are all 0 or 1 is a switch, and it can carry a
signed piece.

## Read the map

The [detector error model](/dem) holds no chain. It prices each site that a hidden chain multiplies at its mean
multiplier, and it leaves pushes out:

```python run
from qliff.codes import surface
from qliff.noise import Depolarize, Level

memory = surface(3).memory(3)
base = Depolarize(1e-3)
extras = {
    "none": None,
    "level": Level((1, 5), start=(0.9, 0.1)),
    "pushed": Level((1, 5), by="depolarize"),
}
for name, extra in extras.items():
    noise = base if extra is None else base + extra
    total = {basis: sum(p for p, *_ in dem.mechanisms) for basis, dem in memory.noise(noise).dem().items()}
    print(f"{name:7}", {basis: round(p, 3) for basis, p in total.items()})
```

The first `Level` has mean 0.9 + 5 * 0.1 = 1.4. The second `Level` starts at 1 and moves only when a fault
pushes it, so its map is the base map. A `Clock`'s map prices its long-run share.

## Avoid the refusals

These raise an error that names the fix:

- `step="tick"` on a circuit with no `tick()`. Use `step="layer"`, or a number of seconds.
- `step="layer"` on a circuit that does not list its layers in order. Put a `tick()` between gate layers.
- `.on()` on `Level`. Aim it with `of=`.
- A signed piece under a hidden level or `Drift`. Use `noise.positive()`.
- `Level(by=...)` aimed at a record flip, or two pushes on one site.
- `Level` given both `memory` and `moves`.
- `Crosstalk` on two qubits whose gates of one layer the circuit lists crossed, so that no place sits after both.
  Put a `tick()` between gate layers.
- `Crosstalk` in idle time on a circuit whose gates take no time. Give the gates their times, or aim it with
  `.after()`.
- A `step` in seconds that makes more than 2e7 steps. Step less often.

To build a correlated piece of your own, see [Write a noise piece](/piece).
