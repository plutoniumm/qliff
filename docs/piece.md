# Write a noise piece

A piece of your own is a Python class. It says what goes where, and qliff runs it once per circuit, when the
circuit compiles. It never runs per shot. It goes wherever a built-in piece goes, and `without`, `set`,
and `vary` work on it.

You can write a piece in two ways. The simple way returns a channel place by place. The fast way writes arrays
for all its places at once, as every built-in piece does.

## Write it the simple way

Subclass [`Piece`](/api/noise.base#Piece), set where it lands, and return a channel from `channel(site)`:

```python run
from qliff import Circuit
from qliff.noise import Piece
from qliff.noise.channel import PauliChannel


class Hum(Piece):
    """A Z error whose chance grows with the time a qubit waits."""

    events = ("idle",)
    rates = ("rate",)

    def __init__(self, rate):
        super().__init__(rate=rate)

    def channel(self, site):
        return PauliChannel({"Z": min(0.5, self.rate * site.dt)})


hum = Hum(5e4)  # 5e4 per second: 0.05 over a 1 us wait
for basis in "ZX":
    c = Circuit(1)
    if basis == "X":
        c.H(0)
    c.tick(1e-6)
    if basis == "X":
        c.H(0)
    c.M(0)
    for noise in (hum, hum.set(1e5)):
        print(basis, noise, c.noise(noise).sample(100_000, seed=1).records.mean())
```

What each part does:

- `events`: where it lands unless re-aimed. Any of `"gate"`, `"idle"`, `"measure"`, `"reset"`, `"start"`.
- `rates`: the names of the parameters that are rates. `vary` moves them, and a fit searches them. A bare
  number in `set` sets the first.
- `__init__`: pass every parameter to `super().__init__` by keyword. Each one is then an attribute
  (`self.rate`) and part of `params`.
- `name`: the key that `without`, `only`, and `set` know it by. By default it is the class name in lower case,
  here `"hum"`.
- `channel(site)`: the channel at one place, or `None` for nothing there.

A one-qubit channel at a two-qubit gate lands on each of its qubits. The channels are in `qliff.noise.channel`:
see [Put a channel here](/noise#put-a-channel-here).

## Read a site

A [`Site`](/api/noise.base#Site) is one place a piece lands. Its fields:

- `event`: `"gate"`, `"idle"`, `"measure"`, `"reset"`, or `"start"`.
- `gate`: the gate's name at a gate, `"M"`, `"MR"`, or `"R"` at a measure or a reset, else `None`.
- `qubits`: the qubits of the place, one or two.
- `t0`, `dt`: when it starts and how long the gate or the wait lasts, in seconds. `dt` is 0 at the start.
- `at`, `after`: the op row of the schedule, and whether the place is right after that op or right before it.

The times come from the noise's op times: see [Time a circuit](/timing).

## Write it the fast way

Override `lower(s, out)` to write all the places at once with arrays. `s` is the circuit laid out in time, a
[`Schedule`](/api/noise.base#Schedule). `out` is an [`Out`](/api/noise.base#Out), which records what the piece writes:

```python run
import numpy as np

from qliff import Circuit
from qliff.noise import Piece

Z = 5  # the branch opcode of a Z (X is 3, Y 4, a reset 9)


class Hum(Piece):
    """A Z error whose chance grows with the time a qubit waits, written with arrays."""

    events = ("idle",)
    rates = ("rate",)

    def __init__(self, rate):
        super().__init__(rate=rate)

    def lower(self, s, out):
        for at, q, after, dt in self.places(s):
            p = np.minimum(0.5, self.rate * dt)
            keep = p > 0  # a rate of 0 writes nothing
            out.faults(at[keep], q[keep], ops=(((Z, 0),),), weights=p[keep, None], after=after)


c = Circuit(1)
c.H(0).tick(1e-6).H(0).M(0)
print(c.noise(Hum(5e4)).sample(100_000, seed=1).records.mean())
```

`self.places(s)` yields the one-qubit places of the piece, a group at a time, as op rows, qubits, a side, and
seconds. It follows `after`, `idle`, `at`, and `on`. `self.pick(s, event)` gives the rows of one event, and
`self.sites(s)` gives one `Site` at a time.

## Write faults

`out.faults(at, a, b=None, *, ops, weights, after=True)` writes k places that share one branch shape:

- `at`, `a`, `b`: k op rows and qubits. Give `b` for a two-qubit table.
- `ops`: per branch other than the identity, its ops as `(opcode, slot)` pairs. Slot 0 is `a`, slot 1 is `b`.
  The opcodes are X 3, Y 4, Z 5, a reset 9, or a Clifford gate's opcode for a signed mix.
- `weights`: (k, branches). The identity takes 1 minus their sum.
- `twirl`: for a table that is not all Paulis, its Pauli twirl, as (k, 3) or (k, 15) chances. The detector error
  model reads it where a qubit's Z is not fixed, and `twirl()` writes it in place of the branches.

A weight may be negative. The shots then carry signed weights: see [Sample shots](/sampling). A one-qubit
place takes no two-qubit table: a table with slot 1 needs `b`.

The other kinds of row:

- `out.flips(at, p01, p10)`: record flips at measurements.
- `out.cross(at, by, p0, p1)`: a record that flips by another measurement's outcome.
- `out.resets(at, p01, p10)`: resets that fail by the state they meet.
- `out.leaks(at, a, b=None, how=..., rate=...)`: ways into leakage or loss, with `out.leak_rules(...)`.
- `out.drop(at)`: gates that do not happen.

Each takes arrays, one entry per place. [`Out`](/api/noise.base#Out) has the details.

## Read the schedule

A [`Schedule`](/api/noise.base#Schedule) holds one row per op, in program order. An op is one gate on one qubit or one
pair, or one measurement or reset of one qubit. Its arrays:

- `kind`, `code`: a gate or a measurement, and which one.
- `a`, `b`: the qubits. `b` is `0xFFFFFFFF` for a one-qubit op.
- `layer`, `t0`, `dt`: the op's layer, its start, and how long it takes.
- `idle_q`, `idle_at`, `idle_t0`, `idle_dt`: one row per idle window, a qubit that waits.
- `tick_at`: the op each `tick()` sits before.
- `layout`, `chip`: the [`Layout`](/api/noise.base#Layout) that sets distances, and the device qubit each circuit qubit
  sits on.

`s.is_gate(names)`, `s.is_measure()`, and `s.is_reset()` give masks of the ops. `s.piece` is `True` when the
circuit is one piece of a longer run, whose qubits live on after its last op.

A rate given per qubit is indexed by device qubit. `qliff.noise.base.per_qubit(value, q, s)` reads it for
circuit qubits `q`, and `per_pair(value, a, b, s)` reads a rate by pair.

## Write a modifier

A [`Modifier`](/api/noise.base#Modifier) lands nowhere itself. It changes the rows other pieces write. Override
`modify(block, s, out)`, and edit the block of rows:

```python run
import numpy as np

from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Modifier


class Worse(Modifier):
    """The fault rates on the listed qubits, times `factor`."""

    rates = ("factor",)

    def __init__(self, factor, qubits, of=None):
        super().__init__(of, factor=factor, qubits=tuple(qubits))

    def modify(self, block, s, out):
        hit = np.isin(s.chip[block.a], self.qubits)
        if block.b is not None:
            hit |= np.isin(s.chip[block.b], self.qubits)
        # a new array, not *=: the block may share memory with the piece's numbers
        block.weights = np.where(hit[:, None], self.factor * block.weights, block.weights)


memory = surface(3).memory(3)
for noise in (Depolarize(2e-3), Depolarize(2e-3) + Worse(5.0, [4])):
    print(mwpm(memory.noise(noise).sample(20_000, seed=1)).fails)
```

What a modifier has:

- `of`: the pieces it acts on, by name or place. `None` is every other piece.
- `kinds`: the kinds of row it reaches when `of` names no piece. By default `("site",)`, the fault sites. Named
  pieces give every kind: `"flip"`, `"cross"`, `"fail"`, and `"leak"` too.
- `prepare(s, out)`: runs once per compile, before any piece writes. Make chains and place their steps here.
- `modify(block, s, out)`: runs for each block of rows. Scale `block.weights`, couple the rows to a hidden chain
  with `block.couple(chains, gains)`, or set `block.fire`.

A block's `a` is the qubit the rows sit on: the measured, reset, or leaking one for record rows. Give the
modifier's own parameters after `of`, by keyword.

## Add a hidden chain

A hidden chain is a state each shot carries. Its levels multiply the rates of the rows coupled to it:

```python run
import numpy as np

from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Level, Modifier


class BadShots(Modifier):
    """One shot in ten has five times the fault rates: one hidden chain for the chip."""

    def prepare(self, s, out):
        self._chain = out.chains(1, levels=[1.0, 5.0], init=[0.9, 0.1])

    def modify(self, block, s, out):
        block.couple(np.full(len(block.at), self._chain))


memory = surface(3).memory(3)
for extra in (BadShots(), Level((1, 5), start=(0.9, 0.1))):
    print(mwpm(memory.noise(Depolarize(2e-3) + extra).sample(20_000, seed=1)).fails)
```

`BadShots` is a `Level` written by hand, so the two give the same shots. The calls that build chains:

- `out.chains(n, levels, init=None)`: n new chains. `init` is the law a shot starts from, and must be a
  distribution: each share at least 0, summing to 1. It returns the id of the first.
- `out.matrix(t)`: a K by K transition matrix whose rows sum to 1. It returns its id.
- `out.steps(at, first, count, matrix)`: at each op row of `at`, chains `first` to `first + count - 1` take one
  step.
- `out.views(of, levels)`: a chain that shows another chain's state with levels of its own.
- `out.peeks(at, chain, qubit, bit)`: after a measurement, a bit of the chain's state becomes its outcome.

A row coupled to a chain takes no negative weight, and its weights sum to at most 1. A rate times its
multiplier stops at a fault for sure.

The [correlated pieces](/correlated) are built this way. A piece that subclasses `Correlated` gets their shared
words. `self.reach(s)` gives the fall-off between every two qubits, and `self.steps_at(s)` gives the op rows where
states move and the seconds between.

## Refuse a re-aim

A piece that has one place of its own, as `Readout` has, should refuse a re-aim rather than ignore it. Call
`self.stays(where)` at the top of `lower`. It raises when `after`, `idle`, or `at` would move the piece. The
`where` text names where it lands, for the error.

A piece with signed weights should give a `positive()` that returns the nearest piece with plain shots. A piece
that has no such form raises there. The default returns the piece itself.
