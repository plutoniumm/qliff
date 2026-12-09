# Build a circuit

A `Circuit` is a list of instructions: gates, measurements, channels, ticks, detectors and observables.
You build it once, then attach noise, sample it, or map its errors.

```python run
from qliff import Circuit

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
print(c)
print(c.instructions)
```

Each instruction is a triple `(name, targets, arg)`. Every gate method returns the circuit, so calls chain.
`Circuit(n)` sets the width up front, but the width also grows to the highest qubit you name.

The methods all call `append(name, targets, arg)`, which adds one instruction by name: `c.append("H", 0)` is
`c.H(0)`.

## Add gates

A one-qubit gate takes one or more qubits. A two-qubit gate takes a flat list of pairs:
`c.CX(0, 1, 2, 3)` is `CX(0, 1)` then `CX(2, 3)`.

The gates are:

- one-qubit Cliffords: `H`, `S`, `S_DAG`, `X`, `Y`, `Z`, `SX`, `SX_DAG`.
- two-qubit Cliffords: `CX` (also `CNOT`), `CZ`, `SWAP`.
- measurements and resets: `M` (also `MZ`), `MX`, `MY`, `MR` (measure, then reset to $|0\rangle$), `R`.
- non-Clifford turns: `T` and `T_DAG`, a turn of $\pm\pi/4$ about Z.

`SX`, `MX` and `MY` go in as their primitives (`SX` is `H S H`). `T` goes in as `RZ` at $\pi/4$.

```python run
from qliff import Circuit

c = Circuit()
c.SX(0).T(1).M(0, 1)
print(c.instructions)
```

A `T` gate is not a Clifford gate, so its shots carry signed weights (see
[Read signed shots](/sampling#read-signed-shots)).
For magic states, see [`inject` and `cultivate`](/codes).

## Add channel instructions

A channel instruction puts one channel at one place in the circuit. The target comes first, then the rate.

```python run
from qliff import Circuit

c = Circuit()
c.H(0).DEPOLARIZE1(0, 0.01).CX(0, 1).X_ERROR(1, 0.02).M(0, 1)
print(c.instructions)
print(c.nonpauli())
```

The channel instructions are `DEPOLARIZE1`, `DEPOLARIZE2`, `PAULI_CHANNEL_1`, `PAULI_CHANNEL_2`, `X_ERROR`,
`Y_ERROR`, `Z_ERROR`, `RX`, `RY`, `RZ` and `AMPLITUDE_DAMP`. A one-qubit channel on several qubits puts one copy
on each.

A rotation at a multiple of $\pi/2$ is a Clifford gate, so `RZ(q, pi / 2)` goes in as `S`.
`nonpauli()` names the first channel that is not a Pauli channel, or gives `None`.

To place noise by rule across the whole circuit, attach a noise instead (see [Attach noise](#attach-noise)).

## Condition a gate

Any gate method takes `when=`, a measurement record. The gate acts only in shots where that record reads 1.

```python run
from qliff import Circuit

c = Circuit()
c.H(0).M(0)
c.X(1, when=-1)
c.M(1)
print(c.instructions[2])
print(c.sample(6, seed=1).records.tolist())
```

`when=-1` is the last record so far. The circuit turns it into a fixed record number at the call, here record 0.
You cannot condition a measurement or a reset.

A conditioned `X`, `Y` or `Z` keeps the fast frame path. Any other conditioned gate, such as `H` or `CX`, runs
shot by shot (see [Know the paths](/sampling#know-the-paths)).

## Mark time with ticks

`tick()` ends a layer for every qubit. `tick(duration)` also waits that many seconds.

```python run
from qliff import Circuit

c = Circuit()
c.H(0).tick().CX(0, 1).tick(1e-6).M(0, 1)
print(c.instructions)
```

`append("TICK")` is the same as `tick()`. Each tick is also a mark where `Shots.truth` keeps the Pauli frame
(see [Read what fired](/truth)). How ticks, layers and op times make a schedule is on [Time a circuit](/timing).

`delay(seconds)` after a gate starts that gate later in its layer (see [Delay a gate](/timing#delay-a-gate)).

## Declare detectors and observables

A detector is a set of records whose parity is fixed when there is no noise. An observable is a set of
records whose parity is a logical outcome.

```python run
from qliff import Circuit
from qliff.noise import Readout

c = Circuit()
c.M(0).M(0)
c.detector(-1, -2)
c.observable(0, -1)
print(c.detectors, c.observables)

s = c.noise(Readout(0.1)).sample(10_000, seed=1)
print(s.detectors.mean(), s.observables.mean())
```

Records count back from the last one, as stim's `rec[-1]` does. The circuit stores them as fixed record numbers.

`observable(index, ...)` adds records to observable `index`, a whole number from 0. That number is its column in
`Shots.observables`. Two calls with one index merge into one observable, the XOR of both record sets.

## Attach noise

`noise(x)` takes a `Noise`, a noise piece or a device. It returns a new circuit with that noise attached.
The noise is placed by its own rules when the circuit compiles.

```python run
from qliff import Circuit
from qliff.noise import Depolarize, Readout

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
noisy = c.noise(Depolarize(0.01) + Readout(0.02))
print(noisy)
print(noisy.bare())

noisy.detector(-1, -2)
print(len(c.detectors))
```

The new circuit shares its instructions, detectors, observables and counts with the original.
So a detector added to one shows in both. `bare()` gives the circuit with no noise attached.
Channel instructions stay in `bare()`.

To aim a piece at some qubits, use `.on(...)` on the piece. `noise(piece, 0)` is an error.
`channel(channel, *targets)` appends one channel on those qubits here. The channel is an object from
`qliff.noise.channel`, such as `PauliChannel({"X": 0.1})`.
The pieces and how they land are on [Add noise](/noise).

## Run without noise

`run(seed)` gives the final state of a noiseless circuit as a [`Simulator`](/observables#drive-a-simulator).

```python run
from qliff import Circuit

sim = Circuit().H(0).CX(0, 1).run(seed=0)
print(sim.canon())
```

`run` refuses a circuit with noise attached or a channel instruction. Sample it instead.

## Compile a circuit

`program()` compiles the circuit with every attached noise placed. Sampling and `dem()` call it for you.
The compile is cached until you add an instruction, a detector or an observable.

```python run
from qliff import Circuit
from qliff.noise import Depolarize

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
a = c.noise(Depolarize(0.01))
b = c.noise(Depolarize(0.02))

p = a.program()
print(p.n_sites, p.path())
for i in range(len(a.sites)):
    print(a.sites[i])
print(a.structure_key == b.structure_key)
```

`sites[i]` is the noise site `i` of the compiled circuit: `(piece, instruction row, qubits)`.
The piece is `None` for a channel instruction, and the row is `None` at the very end.

The same comes as arrays: `sites.piece`, `sites.instr`, `sites.a`, `sites.b`. `sites.op_instr` maps each op of
the program to its instruction row. A compile error names the piece, the gate and the qubits.

`structure_key` is equal for two circuits whose programs differ only in their rates.

## Sample and map errors

- `sample(shots, seed=)` draws shots: see [Sample shots](/sampling).
- `expect(pauli)` estimates a Pauli's expectation under any noise: see
  [Estimate under noise](/observables#estimate-under-noise).
- `dem()` gives the detector error model of the attached noise: see [Detector error models](/dem).
