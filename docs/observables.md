# Read observables

A `PauliString` is a Pauli operator on n qubits. A `Simulator` holds one stabilizer state and reads a Pauli's
expectation on it. `Circuit.expect` estimates a Pauli's expectation under any noise.

## Write a Pauli string

`PauliString.parse` reads a sign, then one letter for each qubit. `_` is the identity, the same as `I`.

```python run
from qliff import PauliString

p = PauliString.parse("-XYZ")
print(p, p.num_qubits, p.x, p.z, p.phase)

x, z = PauliString.parse("X"), PauliString.parse("Z")
print(x * z, x.commutes_with(z))
print(PauliString.from_sparse(3, {0: "X", 2: "Z"}), PauliString.identity(2))
```

A `PauliString` is $i^{\text{phase}}$ times a product of I, X, Y and Z. `x` and `z` are its bit lists, and
`phase` is 0 to 3 for $+1$, $+i$, $-1$, $-i$. A sign prefix is `+`, `-`, `+i` or `-i`.

An observable must be Hermitian: phase 0 or 2. Every reading below takes a `PauliString` or a string such as
`"ZZ"` or `"-X"`.

## Drive a simulator

A `Simulator` starts in $|0\dots0\rangle$ and applies each gate as you call it. It takes the Clifford gates,
measurements and resets of a [`Circuit`](/circuit#add-gates), but no channels and no `T`.

```python run
from qliff import Simulator

sim = Simulator(2, seed=0).H(0).CX(0, 1)
print(sim.canon())
print(sim.M(0), sim.M(1))
print(sim.record)
```

A gate returns the simulator, so calls chain. A measurement returns its bit and adds it to `record`.
`clear()` empties the record, and `copy()` gives an independent copy.

`canon()` gives the state's stabilizer generators in a unique form. `stabilizers()` gives the raw generators.

For a whole circuit at once, `Circuit.run()` gives the final `Simulator` (see
[Run without noise](/circuit#run-without-noise)).

## Read an expectation

`peek(P)` gives $\langle P\rangle$, which is $-1$, $0$ or $+1$ on a stabilizer state. It leaves the state as it
is. `expectation(sim, P)` is the same as `sim.peek(P)`.

```python run
from qliff import Simulator, expectation

bell = Simulator(2, seed=0).H(0).CX(0, 1)
print(bell.peek("ZZ"), bell.peek("ZI"), expectation(bell, "-XX"))
```

A 0 means the state is no eigenstate of P.

## Measure a Pauli

`measure(P)` measures P in place and gives `(value, random)`. The value is $+1$ or $-1$, and `random` says
whether the outcome was a coin flip.

```python run
from qliff import Simulator

bell = Simulator(2, seed=0).H(0).CX(0, 1)
print(bell.measure("XX"))

sim = Simulator(2, seed=0)
print(sim.measure("XX", force=-1))
print(sim.peek("XX"))
```

`force=+1` or `force=-1` picks a random outcome, so the state lands in that eigenspace. P can act on many
qubits, as a code's check does.

## Compare two states

`a.fidelity(b)` gives $|\langle a|b\rangle|^2$. On stabilizer states it is 0 or a power of a half.

```python run
from qliff import Simulator

print(Simulator(1).fidelity(Simulator(1).H(0)))

a = Simulator(2).H(0).CX(0, 1)
print(a.fidelity(a.copy()), a.fidelity(a.copy().Z(0)))
```

## Estimate under noise

`Circuit.expect(P)` estimates $\langle P\rangle$ on the circuit's final state. The estimate is unbiased under any
noise, coherent turns and exact T1 included.

```python run
import math
from qliff import Circuit

c = Circuit()
c.H(0).RZ(0, 0.3)
print(c.expect("X", seed=1))
print(c.expect("X", seed=1, error=True))
print(round(math.cos(0.3), 4))
```

`error=True` gives `(value, standard error)`. The other options:

- `on=` lists the qubits that P's letters act on, in order. The default is 0, 1, 2, and so on.
- `shots=` sets the number of shots, 10 000 by default.
- `seed=` fixes the shots.
- `stratify=` picks how shots are spread.

With `stratify=True`, shots are spread over the number of faults in each shot. Each shot is replayed, and
qliff reads its exact $\langle P\rangle$. With `stratify=False`, shots are drawn plainly.

The default `stratify=None` stratifies only signed noise that no hidden chain moves. On signed noise,
stratifying cuts the error a lot:

```python run
from qliff import Circuit
from qliff.noise import AD

c = Circuit()
c.H(0).CX(0, 1).tick(10e-6)
noisy = c.noise(AD(t1=50e-6))
for stratify in (True, False):
    value, error = noisy.expect("XX", seed=1, error=True, stratify=stratify)
    print(f"stratify={stratify}: {value:.4f} +- {error:.4f}")
```

`stratify=True` refuses noise whose sites a hidden chain moves (`Level`, `Coupler`, a dying qubit).
There a fault count does not set the odds, so pass `stratify=False`.

`qliff.expect.expect(circuit, P, ...)` is the same function. Its reference is on
[`qliff.expect`](/api/expect#expect).
