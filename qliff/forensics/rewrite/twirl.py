"""
Twirl coherent noise: per place, compare the exact logical rate with the one where random Pauli frames turn the coherent
noise there into its Pauli average (randomized compiling). Twirling helps where turns add as amplitudes before a check
sees them (n turns of angle a flip with chance n^2 a^2 / 4, twirled n a^2 / 4) and hurts where they cancel, as in an
echo.
"""

from __future__ import annotations

from ...noise import ZZ, Detune, Turn
from ._common import averaged, sampled, tried, wrong
from .score import SHOTS

_COHERENT = (Turn, ZZ, Detune)


def _coherent(noisy) -> list[str]:
    """
    The keys of the coherent pieces on a noisy circuit.
    """
    return sorted({p.key for n in noisy.noises for p in n.pieces if isinstance(p, _COHERENT)})


def _twirled(noisy, qubits=None, keys=None):
    """
    The noisy circuit with its coherent pieces (those named `keys`, all when None) twirled on `qubits` (all when None),
    exact elsewhere. The frames count as merged into the gates beside them, so they add no error of their own.
    """
    circuit, everyone = noisy.bare(), set(range(noisy.num_qubits))

    def split(p):
        if not isinstance(p, _COHERENT) or (keys is not None and p.key not in keys):
            return [p]

        if qubits is None:
            return [p.twirl()]

        mine = everyone if p.where.qubits is None else set(p.where.qubits)
        here, rest = sorted(mine & set(qubits)), sorted(mine - set(qubits))

        return ([p.on(*rest)] if rest else []) + ([p.on(*here).twirl()] if here else [])

    for n in noisy.noises:
        circuit = circuit.noise(n._with([x for p in n.pieces for x in split(p)]))

    return circuit


def _test(
    circuit, noise=None, *, target: str = "outputs", shots: int = SHOTS, seed: int = 0, margin: float = 2.0
) -> list[dict]:
    """
    One row per coherent piece (twirled everywhere) and, when twirling some piece changes the output error by more
    than `margin` error bars, per qubit (every coherent piece twirled on it alone). Each row holds the output error
    (`target`) exact and twirled on common seeds, and the gain of twirling (above 0: it helps).
    """
    noisy = circuit if noise is None else circuit.noise(noise)
    base, rows = wrong(noisy, shots, seed, target), []
    if not any(v.any() for v in base.values()):
        return [
            {
                "piece": None,
                "qubit": None,
                "gain": [0.0, float("inf")],
                "note": "no output error in the shots",
            }
        ]

    for key in _coherent(noisy):
        g = tried(lambda: _twirled(noisy, keys={key}), base, shots, seed, target)
        rows.append(
            {
                "piece": key,
                "qubit": None,
                "gain": list(averaged(g)),
                "decoders": g,
            }
        )
    if any(abs(r["gain"][0]) > margin * r["gain"][1] for r in rows):
        for q in range(noisy.num_qubits):
            g = tried(lambda: _twirled(noisy, qubits=[q]), base, shots, seed, target)
            rows.append(
                {
                    "piece": None,
                    "qubit": q,
                    "gain": list(averaged(g)),
                    "decoders": g,
                }
            )

    return rows


def _choose(noisy, shots: int, seed: int, margin: float, target: str) -> tuple:
    if target == "cost":
        return noisy, []

    rows = _test(noisy, target=target, shots=shots, seed=seed, margin=margin)
    per = [r for r in rows if r["qubit"] is not None]
    options = [
        ("piece " + r["piece"], lambda r=r: _twirled(noisy, keys={r["piece"]}))
        for r in rows
        if r["piece"] and r["gain"][0] > margin * r["gain"][1]
    ]
    for name, qs in (
        ("significant", [r["qubit"] for r in per if r["gain"][0] > margin * r["gain"][1]]),
        ("positive", [r["qubit"] for r in per if r["gain"][0] > 0]),
    ):
        if qs:
            options.append((name, lambda qs=qs: _twirled(noisy, qubits=qs)))
    if not options:
        return noisy, rows

    seed2 = seed + 1_000_003  # fresh shots, since the options were picked on the first ones
    base = wrong(noisy, shots, seed2, target)
    pick, top = noisy, None
    for name, make in options:
        g = tried(make, base, shots, seed2, target)
        v, e = averaged(g)
        rows.append(
            {
                "group": name,
                "gain": [v, e],
                "decoders": g,
            }
        )
        if v > margin * e and (top is None or v > top):
            pick, top = make(), v

    return pick, rows


def twirl(
    circuit, noise=None, *, target: str = "outputs", shots: int = SHOTS, seed: int = 0, margin: float = 2.0
) -> tuple:
    """
    Twirl a circuit's coherent noise (`Turn`, `ZZ`, `Detune`) into its Pauli average where sampling shows it lowers
    the output error. The twirl changes the noise, not the gates, so the circuit you get back carries it only when its
    noise came attached.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit.
    - `noise` (Noise or None, default None): noise added to the circuit's own.
    - `target` (str, default "outputs"): "outputs", "distribution", or "cost". By "cost" it twirls nothing, since a
      twirl changes nothing it counts.
    - `shots` (int, default 131072): the shots of each comparison.
    - `seed` (int, default 0): the seed of the shots.
    - `margin` (float, default 2.0): the error bars a gain must clear.

    **Returns**

    `tuple`: (the circuit, rows), a Both of each for a Both. Each row is a dict, and a `gain` above 0 means the
    twirl helps:

    - per coherent piece: `piece` (its key), `gain` ([mean, error bar]), and `decoders` ({scorer: `Rates`}).
    - per qubit: `qubit`, `gain`, and `decoders`.
    - per option tried on fresh shots: `group`, `gain`, and `decoders`.
    - with no output error in the shots: one row with a `note`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import twirl
    from qliff.noise import Stark

    ramsey = Circuit(2).R(0, 1).CZ(0, 1).H(0).tick().M(1).tick().H(1).tick().M(1).tick().H(1).tick().H(0)
    ramsey.M(0).observable(0, -1)
    twirled, rows = twirl(ramsey.noise(Stark(0.4)), shots=4000, seed=1)
    print(rows[0]["piece"], rows[0]["gain"][0] > 0, [p for n in twirled.noises for p in n.pieces])
    ```
    """
    return sampled(_choose, circuit, noise, target, shots, seed, margin)
