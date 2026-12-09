# Time a circuit

Noise that acts over time, such as T1 or idle dephasing, needs to know when each op runs and how long each
qubit waits. When the circuit compiles, qliff lays it out in time as a schedule. The schedule is what every
noise piece reads.

You can see a schedule with `schedule(circuit)`:

```python run
from qliff import Circuit
from qliff._lower import schedule

c = Circuit()
c.H(0).CX(0, 1).H(2).M(0, 1, 2)
s = schedule(c)
a, b = s.a.tolist(), s.b.tolist()
for i in range(s.num_ops):
    name = c.instructions[s.instr[i]][0]
    qubits = (a[i], b[i]) if b[i] < s.num_qubits else (a[i],)
    start, end = s.t0[i] * 1e9, (s.t0[i] + s.dt[i]) * 1e9
    print(f"{name:2} {str(qubits):6} layer {s.layer[i]}  {start:4.0f} to {end:4.0f} ns")
```

An op is one gate on one qubit or one pair, or one measurement or reset of one qubit. So `M(0, 1, 2)` is
three ops. The fields are on [`Schedule`](/api/noise.base#Schedule).

## Place ops in layers

Ops go in layers as soon as possible, in program order:

- an op goes in the first layer after the last one that touched any of its qubits.
- `tick()` starts a fresh layer for every qubit.
- `tick(t)` also adds an empty layer that lasts `t` seconds.
- a gate with `when=` waits for the layer after the measurement it reads.

A layer lasts as long as its longest op. Above, `M(2)` shares layer 1 with the `CX`, so that layer lasts 1 µs
and qubits 0 and 1 wait 900 ns. A tick before the reads puts every read in one layer:

```python run
from qliff import Circuit
from qliff._lower import schedule

c = Circuit()
c.H(0).CX(0, 1).H(2).tick().M(0, 1, 2)
s = schedule(c)
print(s.layer.tolist())
print(round(s.duration * 1e9), "ns")
```

## Use the default op times

With no times set, an op takes the time in `qliff.noise.base.TIMES`:

| Op | Time |
| --- | --- |
| `"1q"`, any one-qubit gate | 30 ns |
| `"2q"`, any two-qubit gate | 100 ns |
| `"M"`, a measurement | 1 µs |
| `"MR"`, a measurement then a reset | 1.2 µs |
| `"R"`, a reset | 200 ns |

## Set op times

A `Noise` takes `times=`, a dict from op to seconds. A device brings its own.

```python run
from qliff import Circuit
from qliff._lower import schedule
from qliff.noise import Noise

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
timed = c.noise(Noise(times={"CX": 40e-9, "M": 500e-9}))
s = schedule(timed)
print((s.dt * 1e9).round().tolist())
```

A key is a gate name or one of `"1q"`, `"2q"`, `"M"`, `"MR"` and `"R"`. A gate name beats `"1q"` or `"2q"`.
`"CNOT"` is `"CX"`. Any other key is an error that lists the keys.

A value is one of:

- a number of seconds for every qubit.
- an array of seconds by chip qubit.
- for a two-qubit gate, a dict `{(a, b): seconds}` by chip pair (either order), or an `(n, n)` array.

When you attach several noises, a later one's times win.

A noise that times `"M"` and `"R"` but not `"MR"` does `MR` as `M` then `R`:

```python run
from qliff import Circuit
from qliff._lower import schedule
from qliff.noise import Noise

chip = Noise(times={"1q": 25e-9, "2q": 42e-9, "M": 500e-9, "R": 160e-9})
print(chip.times)
s = schedule(Circuit().MR(0).noise(chip))
print("MR:", round(s.dt[0] * 1e9), "ns")
```

A code's `memory()` puts one tick before each round's read, so every check of a round reads in one window.
The time of one round, in both bases:

```python run
from qliff._lower import schedule
from qliff.codes import surface
from qliff.noise import Noise

chip = Noise(times={"1q": 25e-9, "2q": 42e-9, "M": 500e-9, "R": 160e-9})
one, two = surface(3).memory(1), surface(3).memory(2)
for basis in "XZ":
    a = schedule(one[basis].noise(chip)).duration
    b = schedule(two[basis].noise(chip)).duration
    print(basis, "round:", round((b - a) * 1e6, 3), "µs")
```

## Count idle time

A qubit idles in every gap between its ops, and from its last op to the end of the circuit. It does not idle
before its first op.

```python run
from qliff import Circuit
from qliff._lower import schedule

c = Circuit()
c.H(0).tick().H(1).tick(1e-6).M(0, 1)
s = schedule(c)
for q, t0, dt in zip(s.idle_q, s.idle_t0, s.idle_dt):
    print(f"qubit {q} waits {dt * 1e9:4.0f} ns from {t0 * 1e9:3.0f} ns")
```

Qubit 0 waits from the end of its `H` to its read. That wait runs through a tick, so it is cut in two at the
tick. The part before the tick lands before the tick's mark, so `Shots.truth` sees it at that mark.

Time runs on a grid of 1 fs, so equal waits are equal numbers wherever they fall.

## Delay a gate

`delay(seconds)` after a gate starts that gate that long after its layer starts. The layer lasts until the gate
ends. Use it to put a pulse inside a wait, as a decoupling echo does.

```python run
from qliff import Circuit
from qliff._lower import schedule

c = Circuit()
c.H(0).H(0).delay(10e-9).H(1)
s = schedule(c)
print((s.t0 * 1e9).round().tolist(), round(s.duration * 1e9), "ns")
```

## Order noise at one place

Several things can land at one place between op `i` and op `i + 1`. They go in this order:

1. what lands after op `i`.
2. what lands before op `i + 1`.

On each side, channel instructions and ticks come first, in program order. Then comes what the noise pieces
wrote, in the order they wrote it.

Two record flips on one measurement combine: rates `p` and `q` give one flip at `p + q - 2pq`.
