# Model leakage and loss

A leaked qubit has left its two states for a higher level, such as |2>. A lost qubit is gone, as an atom that
left its trap.

Each shot carries one flag per qubit for both. A qubit with its flag set is out of the tableau until it comes
back.

The rules a qubit that is out follows are in the table at the top of `qliff/noise/leakage.py`, and for loss in
`qliff/noise/loss.py`. The [detector error model](/dem) leaves leakage out.

## Add leakage

`Leakage(rate)` makes a two-qubit gate leak one of its qubits with chance `rate` when the pair is in |11>. The
other qubit falls to |0>. [Reference](/api/noise#Leakage).

```python run
from qliff import Circuit
from qliff.noise import Leakage

c = Circuit(2)
c.X(0).X(1).CZ(0, 1).M(0, 1)  # the pair is in |11> at the CZ
for site in ("target", "control"):
    leak = Leakage(0.2, read1=1.0, site=site)  # a leaked qubit reads 1
    print(site, c.noise(leak).sample(10_000, seed=1).counts())
```

`site` picks the qubit that leaks:

- `"target"`, the default: the gate's second qubit.
- `"control"`: its first qubit.
- `"either"`: each qubit, at its own rate.
- A dict `{device pair: the device qubit that leaks}`, one entry for every pair the circuit's gates act on.

`rate` is one number, one per qubit (of the qubit that leaks), or a dict by device pair. `Shots.truth` keeps
which qubits leaked in each shot: see [`Shots.truth`](/truth).

## Choose what leaked qubits do

While it is out, a qubit follows these rules:

- It skips its one-qubit gates.
- A two-qubit gate with it does not happen. Its partner takes a kick instead: see
  [Choose the partner kick](#choose-the-partner-kick).
- A read of it gives 1 with chance `read1` (0.5 by default), with no readout error on top.

It comes back in one of these ways:

- `persist=False`: at once, after the gate that leaked it.
- `seep`: with this chance at each two-qubit gate it joins. It comes back in |1>.
- `reset_clear`: with this chance at each reset (1 by default).
- `clear`: with this chance at a reset or a measurement, back to |0>. Given, it stands in for `reset_clear`.

`hop` is the chance that a two-qubit gate moves the leak to an excited partner. The leaked qubit then comes back
in |1>. `onward` is the chance that a leak that has hopped hops again. `onward=0` keeps it where it moved.

## Know the model's limits

Leakage is a model, not a channel, where a pair gate meets a superposition that includes |11>. Two things follow:

- With signed noise beside `Leakage`, the weighted estimates are not exact.
- In `expect`, a Pauli letter on a qubit still leaked at the end reads `1 - 2 * read1`, as a record of it would.

## Add other ways in

A leak can also start at other places:

- `measure`: a measurement that reads 1 leaves the qubit leaked.
- `blind`: a two-qubit gate leaks each of its qubits, whatever their state. With `.zone()`, every qubit in play
  at each layer of two-qubit gates can leak, the ones that stand by too.
- `per_second`: over every wait and gate of dt seconds, with chance 1 - exp(-per_second dt).
- `start`: a qubit begins the shot leaked.

## Aim leakage

`Leakage` lands at two-qubit gates, and its aims work as follows:

- `.after(*gates)` keeps it to those two-qubit gates.
- `.on(*qubits)` keeps the gates whose leaking qubit is listed.
- A gate conditioned on a record (`when=`) never leaks.
- `.idle()` and `.at()` raise an error: `per_second`, `start`, and `measure` are its other ways in.

```python run
from qliff import Circuit
from qliff.noise import Leakage

c = Circuit(3)
c.X(0).X(1).X(2).CZ(0, 1).CZ(2, 1).M(0, 1, 2)  # qubit 1 is the target of both
leak = Leakage(0.2, read1=1.0)
print(c.noise(leak).sample(10_000, seed=1).counts())
print(c.noise(leak.on(0)).sample(10_000, seed=1).counts())
```

Qubit 1 leaks at either `CZ`, and its partner falls. `on(0)` names no qubit that leaks, so nothing does.

## Choose the partner kick

A two-qubit gate with a leaked qubit turns its partner by `phi` radians. The axis is X for a CX target and Z
otherwise. A quarter turn is a Clifford, with plain shots. Any other angle is exact, with signed shots, and
never twirled unless you ask.

Other kicks, each exact:

- `spread`: an angle that is not one number. Each kick draws `phi` plus a normal deviation of width `spread`.
  The deviation is a mix of Paulis, so with `phi` at 0 or a quarter turn the shots stay plain.
- `phi={angle: share}`: an angle drawn once when a stay begins, then kept for all its kicks.
- `phi={(leaked, partner): angle}`: one angle per pair of device qubits.
- `twirl=True`, `.twirl()`, or `noise.twirl("leakage")`: the Pauli twirl of the kick, by name.

`positive()` raises for a kick off a quarter turn. It points to the forms above.

```python run
import math

from qliff import Circuit
from qliff.noise import Leakage

c = Circuit(2)
c.X(0).X(1).CZ(0, 1).H(0).CZ(0, 1).H(0).M(0, 1)
kicks = {
    "quarter turn": Leakage(0.1, phi=math.pi / 2),
    "0.3 rad": Leakage(0.1, phi=0.3),
    "unknown, width 0.3": Leakage(0.1, spread=0.3),
    "0.3 rad, twirled": Leakage(0.1, phi=0.3).twirl(),
}
for name, leak in kicks.items():
    print(f"{name:19} signed={c.noise(leak).sample(1000, seed=1).weighted}")
```

## Add loss

`Loss(rate, per_second=0.0)` is an atom that is gone. After every gate each of its qubits is lost with chance
`rate`. A qubit that waits or works for dt seconds is lost with chance 1 - exp(-per_second dt).
[Reference](/api/noise#Loss).

A lost qubit takes no gate and gives its partners nothing. A read of it reports "lost": `Shots.lost` is
`True` there, and `counts()` writes a 2. It stays lost for the rest of the shot unless a reset refills it.

```python run
from qliff import Circuit
from qliff.noise import Loss

c = Circuit(1)
c.H(0).M(0)
shots = c.noise(Loss(0.1)).sample(10_000, seed=1)
print(shots.counts())  # a lost record is a 2
print(shots.lost.mean(), shots.zero_lost().counts())
```

The options of `Loss`, each 0 unless given:

- `refill`: the chance that an `R` or `MR` of a lost qubit puts a fresh atom there, in |0>.
- `unflagged`: where `rate` lands, an atom leaves its qubit states and the read does not see it. It follows the
  same rules, but its record is 1 with `read1` and carries no flag.
- `one`: where `rate` lands, an atom in |1> is lost with this chance. It is exact with signed shots.
  `positive()` gives plain shots that dephase a little too fast.
- `false_flag`: the chance that a read of an atom that is there reports it lost.
- `missed`: the chance that a read of a lost atom reports it there, with a record of 1 at `read1`.

Re-aim `Loss` as any piece: `.after("2q")`, `.at("measure")`, `.at("reset")`, `.idle()`, `.on(qubits)`.
`.zone()` lands on every qubit in play at each layer of two-qubit gates.

## Mix leakage and loss

Each `Leakage` piece and each `Loss` piece is a kind of stay of its own. A qubit that is out follows the rules
of the piece that took it out. So two `Leakage` pieces give two lifetimes, and `Loss` can sit beside them. A
circuit takes at most 256 such pieces.

A way in does nothing to a qubit that is already out, whatever took it out.

## Decode shots with losses

A lost record has no bit. `Shots.detectors` and `Shots.observables` are the parities of the records that were
read. `Shots.lost_detectors` and `Shots.lost_observables` say which of them missed a record.

A decoder that does not read the lost mask refuses such shots, and its error names your options:

- Keep the shots that lost nothing: `shots[~shots.lost.any(axis=1)]`.
- Read a lost record as 0, by name: `shots.zero_lost()`.
- Use a decoder that reads `Shots.lost_detectors` and says `reads_lost = True`. See [Decode shots](/decoders).

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Loss

shots = surface(3).memory(3).noise(Depolarize(1e-3) + Loss(1e-3)).sample(10_000, seed=1)
print({basis: int(s.lost.any(axis=1).sum()) for basis, s in shots.items()})
print(mwpm(shots.zero_lost()).fails)
kept = {basis: s[~s.lost.any(axis=1)] for basis, s in shots.items()}
print({basis: int(mwpm(s).fails) for basis, s in kept.items()})
```

The first line counts the shots that lost a record, in each basis. Read as 0, a lost record looks like an
error to `mwpm`. The shots that lost nothing fail less often.
