# Add noise

A noise is a sum of pieces. A piece is one kind of noise: a channel, the places it lands, and its rates.
Pieces name places in circuit words, such as "after a CX" or "in idle time". No piece knows what code it
is on.

## Attach a noise

Add pieces with `+`, then attach the sum with `circuit.noise(noise)`:

```python run
from qliff.codes import surface
from qliff.noise import Depolarize, Readout

memory = surface(3).memory(3)
noise = Depolarize(1e-3) + Readout(1e-2)
shots = memory.noise(noise).sample(10_000, seed=1)
print(shots)
```

`surface(3).memory(3)` is a [`Both`](/both): the X and the Z memory circuits. The noise goes on both, so you
get shots in both bases.

`circuit.noise(x)` returns a new circuit that shares the instructions. The circuit you started from does not
change. `x` is a piece, a [`Noise`](/api/noise.base#Noise), or a [device](/devices).

A second `noise(x)` call adds to the first. `circuit.bare()` drops every attached noise. The pieces land when
the circuit compiles, once, never per shot.

Pieces that act over time, such as `AD`, read how long each op takes. [Time a circuit](/timing) says where
those times come from and how to set them.

## Change a noise

Each change returns a new noise and leaves the old one as it was:

```python run
from qliff.noise import AD, Depolarize, Readout

noise = Depolarize(1e-3) + AD(50e-6) + Readout(1e-2)
print(noise.without("readout"))
print(noise.only("idle"))
print(noise.set(readout=0.05))
print(noise.set(depolarize=dict(p2=5e-3)))
print(noise.vary(0.5, seed=1))
```

The four changes:

- `without(*keys)` drops the pieces that match a key.
- `only(*keys)` keeps only those.
- `set(**values)` gives named pieces other numbers. A bare number sets the piece's first rate:
  `readout=0.05` sets both of its error rates. A dict sets parameters by name.
- `vary(rel, seed=None)` gives a random nearby noise. Each rate moves by its own factor in [1 - rel, 1 + rel].
  For a time, such as T1, the rate 1 / T1 moves.

A key is a piece's name or a place. The name is the class name in lower case: `"depolarize"`, `"ad"`,
`"readout"`. A place is `"gate"`, `"idle"`, `"measure"`, `"reset"`, `"start"`, or a gate that a piece was
aimed at with `.after()`.

A piece matches a place where it lands. So `only("idle")` keeps `AD`, which lands at gates and in idle time.
A key that matches nothing raises an error that lists the keys there are. `set` takes names only.

A piece alone takes its own numbers, with no name: `Depolarize(1e-3).set(2e-3)` sets its first rate, and
`Depolarize(1e-3).set(p2=5e-3)` sets one by name.

## Aim a piece

Each piece lands at its own default places. Re-aim it to get a copy that lands elsewhere:

- `.after(*gates)`: after these gates only. Name the gates (`"CX"`), or use `"1q"` and `"2q"` for every
  one-qubit or two-qubit gate.
- `.idle()`: in idle time only.
- `.at(*events)`: at `"measure"` (right before a measurement), `"reset"` (right after one), or `"start"`
  (right before a qubit's first op, for a qubit that does not start clean).
- `.on(*targets)`: on these qubits only. A tuple, such as `(0, 1)`, names a pair. A two-qubit channel lands
  on a gate whose two qubits are both listed.

`circuit.sites` lists each place a piece landed, as `(piece, instruction row, qubits)`:

```python run
from qliff import Circuit
from qliff.noise import Depolarize

c = Circuit(3)
c.H(0).X(2).CX(0, 1).tick(1e-6).M(0, 1, 2)


def places(piece):
    return [(row, qubits) for _piece, row, qubits in c.noise(piece).sites]


print(places(Depolarize(0.01)))
print(places(Depolarize(0.01).after("CX")))
print(places(Depolarize(0.01).idle()))
print(places(Depolarize(0.01).at("measure")))
print(places(Depolarize(0.01).on(0, 1)))
```

Rows 0 to 4 are the `H`, the `X`, the `CX`, the tick, and the `M`. `Depolarize` lands after gates. Idle time is
where a qubit waits: qubit 2 through the `CX`, and every qubit through the tick's 1 µs.

Some aims are refused, with an error that names the fix:

- A pair in `.on()` at an idle, measure, or reset place. Those places hold one qubit, not a pair.
- A re-aim of a piece that has one place of its own, such as `Readout(0.01).idle()`. Aim it with
  `.on(qubits)` instead.
- Qubits passed to `noise()` beside a piece, as in `circuit.noise(Depolarize(0.01), 0)`. Write
  `circuit.noise(Depolarize(0.01).on(0))`.

## Give each qubit its rate

A rate is one number for every qubit, or an array with one number per device qubit. A rate of pairs is a dict
by device pair, such as `{(0, 1): 5e-3}`, in either order. Without a device, a circuit's qubit 0 is device
qubit 0.

## Keep shots plain

Some pieces are exact only with signed weights. Exact `AD` is one: its channel is a mix with one negative
weight. Each shot then carries a weight (`shots.weighted` is `True`), and every count is a weighted sum.
[Sample shots](/sampling) explains signed shots.

Ask for plain shots by name, in one of two ways:

- `noise.positive()` is the nearest noise with no signed weights. `AD` becomes a real reset with the T1
  chance. It is never a twirl: a piece with no positive form, such as `Leakage` with a coherent kick, raises.
- `noise.twirl(*keys)` replaces the named pieces (all of them, when you name none) by their Pauli twirls. It
  loses what made a piece damping or coherent. `noise.twirled` and `circuit.twirled` say so.

Nothing in qliff twirls unless you ask. Here the three forms of `AD` meet |1> (the Z basis) and |+> (the X basis):

```python run
import math

from qliff import Circuit
from qliff.noise import AD

t1, wait = 50e-6, 20e-6
noises = {"exact": AD(t1), "positive": AD(t1).positive(), "twirl": AD(t1).twirl()}
truth = {"Z": 1 - math.exp(-wait / t1), "X": (1 - math.exp(-wait / (2 * t1))) / 2}

for basis in "ZX":
    c = Circuit(1)
    c.append("X" if basis == "Z" else "H", 0)  # |1> or |+>
    c.tick(wait)
    if basis == "X":
        c.H(0)
    c.M(0)
    print(basis, "true:", round(truth[basis], 3))
    for name, noise in noises.items():
        shots = c.noise(noise).sample(100_000, seed=1)
        flipped = (shots.records[:, 0] != (basis == "Z")) * shots.weights
        print(f"  {name:8} signed={shots.weighted!s:5} {flipped.mean():.3f}")
```

Exact `AD` gets both bases right, with signed shots. `positive()` gets the decay of |1> right but loses the
phase of |+> too fast. The twirl gets the phase right but halves the decay. `AD(t1, tphi)` is exact with plain
shots on most chips: see [Add decay](#add-decay-and-dephasing).

## Find a piece

The pieces of `qliff.noise`, by what they model:

- Gate errors: [`Depolarize`, `Pauli`, `Dephase`](#add-gate-errors).
- Decay and dephasing: [`AD`, `GAD`, `Dephase(t2=)`](#add-decay-and-dephasing).
- Readout and reset errors: [`Readout`, `Reset`](#add-readout-and-reset-errors).
- Coherent errors: [`Turn`, `ZZ`, `Stark`](#add-coherent-errors).
- Gates that fail and qubits that carry nothing: [`Off`, `Dead`, `Flipped`](#drop-gates-and-qubits).
- Leakage and loss: [`Leakage`, `Loss`](/leakage).
- Correlated noise in space and time: [`Crosstalk`, `Level`, `Coupler`, `Drift`, `Clock`, `Detune`](/correlated).
- Your own: [`Piece`, `Modifier`](/piece).

## Add gate errors

`Depolarize(p, p2=None)` puts X, Y, or Z, each with p / 3, after every one-qubit gate. After a two-qubit gate
it puts each of the 15 two-qubit Paulis with p2 / 15. `p2` is `p` when `p` is one number.
[Reference](/api/noise#Depolarize).

Re-aimed at idle time, a measurement, or a reset, `Depolarize` is the one-qubit form only.

`Pauli(x=..., z=...)` puts the named Paulis, each with its own chance. A one-letter piece lands after
one-qubit gates, unless `.after()` names gates. A two-letter piece, such as `Pauli(zz=5e-3)`, lands after
two-qubit gates. One piece takes one-letter or two-letter names, not both. [Reference](/api/noise#Pauli).

`Pauli.biased(p, eta, axis)` splits a total p so that `axis` gets eta times the other two together. Name the
axis, `"X"`, `"Y"`, or `"Z"`: it has no default. At eta 0.5 the split is even.

`Dephase(p)` puts a Z with chance p after every gate. [Reference](/api/noise#Dephase).

`SI1000(p)` is the SI1000 model from one rate (Gidney, Newman and McEwen, Quantum 5, 605, 2021): p / 10 after a
one-qubit gate, p after a pair, a flip of 5p before a read and 2p after a reset, and 2p or p / 10 on a qubit in a
layer it waits through, 2p where the layer reads. [Reference](/api/noise#SI1000).

No rate may flip a reading more often than a coin. So one Pauli takes at most 0.5, `Depolarize` p at most 0.75,
and p2 at most 15 / 16. Here a noise biased toward Z fails the X memory and spares the Z memory:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Pauli

memory = surface(3).memory(3)
for noise in (Depolarize(3e-3), Pauli.biased(3e-3, 100, "Z").after("1q", "2q")):
    print(noise)
    print(mwpm(memory.noise(noise).sample(20_000, seed=1)).fails)
```

## Add decay and dephasing

`AD(t1)` is amplitude damping over gate and idle time, with gamma = 1 - exp(-dt / t1) over each wait of dt
seconds. It is exact, with signed shots. `positive()` makes the decay a real reset. [Reference](/api/noise#AD).

`AD(t1, tphi)` is T1 and T2 as one channel per wait, with `tphi` the pure-dephasing time. On a qubit with
T2 at most T1 it is exact with plain shots. On a qubit with T2 above T1 the excess is signed, and `positive()`
drops it. `AD.signed` says which, per qubit.

`AD` lands at gates and in idle time, not at a measurement or a reset. `Readout`'s p10 holds the decay during a
read. A calibration gives T1 and T2. Get tphi from 1 / Tphi = 1 / T2 - 1 / (2 T1):

```python run
import math

from qliff import Circuit
from qliff.noise import AD

t1, t2, wait = 100e-6, 80e-6, 20e-6
tphi = 1 / (1 / t2 - 1 / (2 * t1))
noise = AD(t1, tphi)
print(f"tphi = {tphi * 1e6:.1f} us, signed: {noise.signed}")

c = Circuit(1)
c.H(0).tick(wait).H(0).M(0)
shots = c.noise(noise).sample(100_000, seed=1)
print(f"X flips {shots.records.mean():.3f}, true {(1 - math.exp(-wait / t2)) / 2:.3f}")
```

`Dephase(t2=...)` dephases over gate and idle time, with p = (1 - exp(-dt / t2)) / 2. Its `t2` is the
pure-dephasing time Tphi, not a measured T2. Beside `AD(t1)`, a measured T2 there dephases too fast, so prefer
`AD(t1, tphi)`. `vary()` moves the rate 1 / t2.

`GAD(gamma, p=1.0)` is generalized amplitude damping after every gate, in Nielsen and Chuang's form. `gamma` is
the strength and `p` the share toward |0>, so p = 1 is plain damping. `positive()` resets to |0> with gamma p
and to |1> with gamma (1 - p). [Reference](/api/noise#GAD).

At a rate of 0 (`gamma=0`, `t1=math.inf`) these pieces write nothing.

## Add readout and reset errors

`Readout(p01, p10=None)` makes the record read 1 on a 0 with p01, and 0 on a 1 with p10. `Readout(p)` is p
both ways. It lands at every measurement. Its options:

- `state`: the share of the errors that flip the qubit too, not only its record. Those flips stay until a reset.
- `decay`, `excite`: the read moves |1> to |0>, or |0> to |1>. A share `seen` of those happens before the
  record is made, so the record shows them.
- `dephase`, `range`, `shape`: a read puts Z on the qubits near the read qubit.
- `cross1`, `cross0`, `cross`, `pair`: crosstalk between the records of qubits read together.
- `hit1`, `hit0`, `spill`: stray light from a read knocks the qubits near it.
- `line`: the feed line each qubit sits on. A read's neighbours are then the other qubits on that line.

Each state change is a reset branch beside a Z measurement, where it is exact. In `Shots.truth` a decay fires
branch 0 and an excite branch 1. [Reference](/api/noise#Readout).

`Reset(p01, p10=None)` is a reset that fails by the state it meets, as a reset made of a readout and a flip does. A qubit in |0> is left in
|1> with p01, and one in |1> stays in |1> with p10. It lands at every `R` and `MR`, and no record changes.
[Reference](/api/noise#Reset).

```python run
from qliff import Circuit
from qliff.noise import Readout, Reset

c = Circuit(2)
c.X(1).M(0, 1)  # qubit 0 reads 0, qubit 1 reads 1
print(c.noise(Readout(0.01, 0.05)).sample(100_000, seed=1).records.mean(axis=0))

c = Circuit(2)
c.X(1).R(0, 1).M(0, 1)  # the reset meets |0> on qubit 0 and |1> on qubit 1
print(c.noise(Reset(0.01, 0.10)).sample(100_000, seed=1).records.mean(axis=0))
```

## Add coherent errors

`Turn(mu, axis)` over-rotates the qubits of every gate. `axis` is `"X"`, `"Y"`, or `"Z"`, and `mu` the angle in
radians. Or `axis` names several axes, such as `"XZ"`, and `mu` is a rotation vector of those parts.
[Reference](/api/noise#Turn).

`mu` is one value, or one per qubit. Three options add to it:

- `sigma`: a slow part of the angle. It is normal, drawn once a shot, and drawn again after `memory` seconds.
- `fast`: a fast part, normal, drawn again at every gate.
- `pair=(zz, zi, iz, sw)`: each two-qubit gate is also a slightly wrong unitary. The four numbers are a wrong
  conditional phase, a phase on each qubit, and a partial swap.

`Turn` runs in stabiliser form, with plain shots and a detector error model. Turns that the state cannot tell
apart add up as one rotation, so their amplitudes add. Errors that differ by a stabiliser interfere, up to
fourth order in the angles.

`Turn` leaves out sets of three errors or more (sixth order), and the order of turns that anticommute inside one
sum. Ten turns of 0.1 rad add up to one turn of 1 rad:

```python run
from qliff import Circuit
from qliff.noise import Turn

turn = Turn(0.1, "X")  # every gate turns its qubit 0.1 rad too far about X
for basis in "ZX":
    c = Circuit(1)
    if basis == "X":
        c.H(0)
    for _ in range(10):
        c.X(0)
    if basis == "X":
        c.H(0)
    c.M(0)
    for name, noise in (("coherent", turn), ("twirl", turn.twirl())):
        ones = c.noise(noise).sample(100_000, seed=1).records.mean()
        print(basis, f"{name:8} {ones:.4f}")
```

In the Z basis the turns give sin²(0.5) = 0.230. The twirl adds ten flips instead, 10 sin²(0.05) = 0.025. In
the X basis the turns about X leave |+> alone: only the last `H`'s own turn shows, sin²(0.05) = 0.0025.

`ZZ(zeta)` is the coupling two coupled qubits keep while their coupler is off. A qubit that waits beside a
neighbour in |1> turns about Z by zeta t, with `zeta` in radians per second. It lands where a measurement has
read the neighbour's Z. [Reference](/api/noise#ZZ).

`Stark(phi)` is the shift a read puts on its neighbours. Each coupled neighbour that waits through the read turns
by `phi` radians about Z. [Reference](/api/noise#Stark).

Coupled qubits are neighbours on the layout: the device's, or with no device, the pairs the circuit's two-qubit
gates act on. For an exact turn at one place, with signed shots, use an `RX`, `RY`, or `RZ` instruction:
see [Put a channel here](#put-a-channel-here).

## Drop gates and qubits

`Off(p=1.0)` is a gate that does not happen, a coin of p each time it runs. `Off(1).on((66, 67))` is a dead
coupler. `p` is one number, or a dict by device pair, with `{(q,): p}` for the one-qubit gates on qubit q.
[Reference](/api/noise#Off).

At p = 1 the gate is left out of the program. Below 1, `Off` stays exact: the sampler replays each shot it
strikes. A gate that does not happen has no gate error either: `of=` names the pieces whose error goes with the
gate, by default every other piece.

```python run
from qliff import Circuit
from qliff.noise import Off

c = Circuit(2)
c.H(0).CX(0, 1).M(0, 1)
print(c.noise(Off(1).on((0, 1))).sample(10_000, seed=1).counts())
print(c.noise(Off(0.3).on((0, 1))).sample(10_000, seed=1).counts())
```

With the `CX` gone, qubit 1 stays at 0. At p = 0.3, three in ten of the `11` shots read `10`.

`Dead(reads, state=())` is a set of qubits that carry nothing. Each read of a qubit in `reads` is a coin. A
qubit in `state` is also fully mixed after each of its gates and resets. [Reference](/api/noise#Dead).

`Flipped(z=0.95)` is a Pauli that nearly always happens at a place, past the coin limit. Aim it with `.after()`
and `.on()`. [Reference](/api/noise#Flipped).

`Off.find(shots, start)` finds the two-qubit gates that do not happen from a chip's shots.
A fit moves none of the three: they are found, not searched.

## Put a channel here

A channel instruction puts one channel at one place in the circuit. It is part of the circuit, so `bare()`
keeps it:

- `X_ERROR`, `Y_ERROR`, `Z_ERROR(q, p)`: one Pauli with chance p.
- `DEPOLARIZE1(q, p)`, `DEPOLARIZE2(pairs, p)`: p spread evenly over the 3 or 15 Paulis. A dict, such as
  `{"Z": 0.02}`, gives each Pauli its own chance. A Pauli it leaves out is 0.
- `PAULI_CHANNEL_1`, `PAULI_CHANNEL_2`: the same two channels, under the Pauli names.
- `AMPLITUDE_DAMP(q, p)`: amplitude damping of strength p, exact, with signed shots.
- `RX`, `RY`, `RZ(q, theta)`: a turn by theta, exact, with signed shots. At a multiple of pi / 2 it is that
  Clifford gate.
- `circuit.channel(channel, *qubits)`: a channel object at this place.

```python run
from qliff import Circuit
from qliff.noise.channel import PauliChannel

c = Circuit(2)
c.X_ERROR(0, 0.1)  # an X with chance 0.1, here
c.DEPOLARIZE2([0, 1], {"XX": 0.02})  # one two-qubit Pauli, by name
c.channel(PauliChannel({"X": 0.05}), 1)  # a channel object, here
c.M(0, 1)
print(c.sample(100_000, seed=1).records.mean(axis=0))
print(c.bare().noisy)
```

A turn has no detector error model. Read an expectation value instead, which stays exact under any noise:

```python run
import math

from qliff import Circuit

c = Circuit(1)
c.H(0).RZ(0, 0.3)
value, error = c.expect("X", shots=100_000, seed=1, error=True)
print(f"<X> = {value:.4f} +- {error:.4f}, true {math.cos(0.3):.4f}")
```

`qliff.noise.channel` holds the channel objects:

- `PauliChannel({"ZZ": 0.02})`: a Pauli channel. The width of the names sets the number of qubits.
- `GeneralizedDamping(lam, mu, tau)`, built from `from_gamma(gamma, p)` or `from_times(t1, t2, t)`.
- `AmplitudeDamping(p)` and `Rotation(axis, theta)`: the channels of `AMPLITUDE_DAMP` and `RZ`.
- `bias_split(p, eta, axis)`: the `(px, py, pz)` that `Pauli.biased` uses.

A channel object is not a piece. It goes at one place, and no `without` or `set` reaches it.
