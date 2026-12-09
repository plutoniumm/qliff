from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass

from .._types import Branch, Op, Targets
from .._util import _TOL, Check
from .decomp import S_POWER_GATE, clifford_power, rotation_cores

_PAULI1 = ("X", "Y", "Z")
# IX IY IZ XI ... ZZ: the dense PAULI_CHANNEL_2 order
_PAULI2 = tuple(a + b for a in "IXYZ" for b in "IXYZ" if a + b != "II")
_LABELS = {
    1: _PAULI1,
    2: _PAULI2,
}

# axis -> (pre, post) gates around the Z core: X = H Z H, Y = S (H Z H) S_DAG
_AXIS_WRAP = {
    "Z": ((), ()),
    "X": (("H",), ("H",)),
    "Y": (("S_DAG", "H"), ("H", "S")),
}

_Kraus = list[tuple[complex, list[Op]]]


class Channel(ABC):
    """
    A noise channel written as weighted branches of Clifford ops, the identity first: subclass it and write `branches`
    to make one of your own.

    A Pauli channel has weights of 0 or more that sum to 1, and any other has signed weights whose absolute values sum
    to `gamma`.

    **Example**

    ```python run
    from qliff.noise.channel import PauliChannel

    ch = PauliChannel({"X": 0.1})
    print(ch.branches((0,)), ch.gamma, ch.pauli_twirl((0,)))
    ```
    """

    is_pauli = True
    """True when every branch is a Pauli with a weight of 0 or more."""
    is_unitary = False
    """True for a coherent unitary, whose one Kraus operator carries interfering amplitudes."""
    arity = 1
    """The number of qubits the channel acts on (int)."""

    @abstractmethod
    def branches(self, targets: Targets) -> list[Branch]:
        """
        Give the channel's branches on `targets`, the identity first.

        **Parameters**

        - `targets` (tuple of int): the qubits, one per `arity`.

        **Returns**

        `list` of (weight, ops): each branch's signed weight and its ops, as (gate, (qubit,))
        pairs. The identity branch has no ops.
        """

    @property
    def gamma(self) -> float:
        """
        The sampling overhead (float): the sum of the absolute branch weights, 1 for a Pauli channel.
        """
        return sum(abs(w) for w, _ops in self.branches(tuple(range(self.arity))))

    def kraus_branches(self, targets: Targets) -> list[_Kraus]:
        """
        Give the channel's Kraus operators, each as a sum of Paulis.

        **Parameters**

        - `targets` (tuple of int): the qubits.

        **Returns**

        `list` of Kraus operators: each a list of (amplitude, ops) terms, with complex
        amplitudes and Pauli ops. A Pauli channel gives sqrt(w) P for each branch.
        """
        return [[(complex(math.sqrt(w)), ops)] for w, ops in self.branches(targets)]

    def pauli_twirl(self, targets: Targets) -> tuple[float, float, float]:
        """
        Give the Pauli twirl of a one-qubit channel: the chance of X, Y and Z.

        **Parameters**

        - `targets` (tuple of int): the one qubit.

        **Returns**

        `tuple` (px, py, pz): the diagonal of the channel's chi matrix.

        **Raises**

        - `ValueError`: `targets` is not one qubit.
        """
        # p_P = sum_a |c_{a,P}|^2 over the Kraus operators a, the chi diagonal
        Check.count(targets, 1, "pauli_twirl(targets)", "Pass one qubit, as pauli_twirl((0,)).")
        prob = dict.fromkeys("IXYZ", 0.0)
        for kraus in self.kraus_branches(targets):
            for amp, ops in kraus:
                (label,) = [gate for gate, _q in ops] or ["I"]
                prob[label] += abs(amp) ** 2

        return prob["X"], prob["Y"], prob["Z"]

    def sample(self, targets: Targets, rng: random.Random) -> tuple[float, list[Op]]:
        """
        Draw one branch with chance |w| / `gamma`.

        **Parameters**

        - `targets` (tuple of int): the qubits.
        - `rng` (`random.Random`): the random source.

        **Returns**

        `tuple` (weight, ops): `gamma` with the sign of the branch's weight, and its ops.

        **Example**

        ```python run
        import random
        from qliff.noise.channel import PauliChannel

        print(PauliChannel({"X": 0.5}).sample((0,), random.Random(1)))
        ```
        """
        branches = self.branches(targets)
        weights = [abs(w) for w, _ops in branches]
        w, ops = rng.choices(branches, weights)[0]
        gamma = sum(weights)

        return (gamma if w >= 0.0 else -gamma), ops


class PauliChannel(Channel):
    """
    A Pauli channel: each Pauli label happens with its rate, and a label left out has rate 0.

    The label width sets the arity: "X", "Y" or "Z" for one qubit, "IX" to "ZZ" for two.

    **Parameters**

    - `rates` (dict {str: float}): each Pauli label's chance, from 0 to 1.

    **Raises**

    - `ValueError`: `rates` is empty, a label is not a Pauli of the first label's width, a rate
      is not from 0 to 1, or the rates sum past 1.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise.channel import PauliChannel

    c = Circuit(1).H(0).channel(PauliChannel({"Z": 0.1}), 0).H(0).M(0)
    print(c.sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, rates: dict[str, float]):
        Check.nonempty(rates, "PauliChannel(rates)", 'Pass a rate, as PauliChannel({"X": 0.01}).')
        self.arity = len(next(iter(rates)))
        """The number of qubits, the width of the labels (int)."""
        labels = _LABELS.get(self.arity, _PAULI2)
        for label in rates:
            Check.one_of(
                label,
                "Pauli label",
                labels,
                "Use uppercase labels of one width, such as 'X' or 'ZZ'.",
            )

        self.rates = {p: Check.prob(rates.get(p, 0.0), f"{p} rate", f"Pass a {p} rate from 0 to 1.") for p in labels}
        """Every label's rate, the ones left out at 0 (dict {str: float})."""
        total = sum(self.rates.values())
        if total > 1.0 + _TOL:
            Check.fail(
                "Pauli rates",
                "sum to 1 or less",
                total,
                "Lower the rates so their sum is at most 1.",
            )

    def branches(self, targets: Targets) -> list[Branch]:
        """
        Give the branches on `targets`, the identity first (see `Channel.branches`).
        """
        out = [(max(0.0, 1.0 - sum(self.rates.values())), [])]
        for label, w in self.rates.items():
            ops = [(g, (q,)) for g, q in zip(label, targets, strict=True) if g != "I"]
            out.append((w, ops))

        return out


def _pauli_set(arg: object, labels: tuple[str, ...]) -> PauliChannel:
    if isinstance(arg, (tuple, list)):
        Check.count(
            arg,
            len(labels),
            "Pauli rate vector",
            f"Pass {len(labels)} rates, in {labels[0]} to {labels[-1]} order.",
        )
        arg = dict(zip(labels, arg))
    elif not isinstance(arg, dict):
        arg = dict.fromkeys(
            labels,
            Check.prob(arg, "Pauli rate", "Pass a total rate from 0 to 1.") / len(labels),
        )

    return PauliChannel(dict.fromkeys(labels, 0.0) | arg)


def clifford_gates(axis: str, theta: float) -> tuple[str, ...] | None:
    """
    Give the Clifford gates that exp(-i theta P / 2) is, up to a phase, at a multiple of pi/2.

    **Parameters**

    - `axis` (str): the Pauli P, "X", "Y" or "Z".
    - `theta` (float, radians): the angle.

    **Returns**

    `tuple` of str, or None: the gate names in order, () at a multiple of 2 pi, or None off a
    multiple of pi/2.

    **Raises**

    - `ValueError`: `axis` is not "X", "Y" or "Z".

    **Example**

    ```python run
    import math
    from qliff.noise.channel import clifford_gates

    print(clifford_gates("X", math.pi / 2), clifford_gates("Z", 0.3))
    ```
    """
    Check.one_of(axis, "rotation axis", _AXIS_WRAP, "Pass axis='X', 'Y' or 'Z'.")
    k = clifford_power(theta)
    if k is None:
        return None

    if k == 0:
        return ()

    if k == 2:
        return (axis,)

    pre, post = _AXIS_WRAP[axis]

    return (*pre, S_POWER_GATE[k], *post)


class Rotation(Channel):
    """
    A coherent rotation exp(-i theta P / 2) about the Pauli axis P.

    Off a multiple of pi/2 it is a signed mix of the Cliffords diagonal in that axis, and at one it is the gate
    sequence `clifford`.

    **Parameters**

    - `axis` (str): the Pauli axis, "X", "Y" or "Z".
    - `theta` (float, radians): the angle.

    **Raises**

    - `ValueError`: `axis` is not "X", "Y" or "Z", or `theta` is not a finite number.

    **Example**

    ```python run
    from qliff.noise.channel import Rotation

    r = Rotation("Z", 0.3)
    print(r.branches((0,)), r.gamma)
    ```
    """

    is_unitary = True
    """Always True: a rotation is a coherent unitary."""

    def __init__(self, axis: str, theta: float):
        self.theta = Check.number(theta, "rotation angle", "Pass theta as one number, in radians.")
        """The angle (float, radians)."""
        self.clifford = clifford_gates(axis, self.theta)
        """The gate names the rotation is at a multiple of pi/2 (tuple of str), or None off one."""
        self.axis = axis
        """The Pauli axis (str): "X", "Y" or "Z"."""
        self.is_pauli = self.clifford is not None and set(self.clifford) <= {axis}
        """True at a multiple of pi, where the rotation is the identity or the Pauli `axis`."""

    def kraus_branches(self, targets: Targets) -> list[_Kraus]:
        """
        Give the one Kraus operator, cos(theta / 2) I - i sin(theta / 2) P (see `Channel.kraus_branches`).
        """
        (q,) = targets
        half = self.theta / 2.0

        return [
            [
                (complex(math.cos(half)), []),
                (complex(0.0, -math.sin(half)), [(self.axis, (q,))]),
            ]
        ]

    def branches(self, targets: Targets) -> list[Branch]:
        """
        Give the branches on `targets`, the identity first (see `Channel.branches`).
        """
        (q,) = targets
        if self.clifford == ():
            return [(1.0, [])]

        if self.clifford is not None:
            return [(0.0, []), (1.0, [(g, (q,)) for g in self.clifford])]

        pre, post = _AXIS_WRAP[self.axis]

        return [
            (w, [] if core is None else [(g, (q,)) for g in (*pre, core, *post)])
            for w, core in rotation_cores(self.theta)
        ]


class GeneralizedDamping(Channel):
    """
    Amplitude and phase damping together, as a signed mix of I, Z, a reset to |0> and a reset to |1>.

    The transverse Bloch components shrink by `lam`, the longitudinal one by `mu`, and the state drifts toward |0> by
    `tau`, with branch weights (mu + lam) / 2 for I, (mu - lam) / 2 for Z, (1 - mu + tau) / 2 for the reset to |0>,
    and (1 - mu - tau) / 2 for the reset to |1>.

    **Parameters**

    - `lam` (float): the transverse shrink, exp(-t / T2).
    - `mu` (float): the longitudinal shrink, exp(-t / T1).
    - `tau` (float): the drift toward |0>, 1 - mu for plain damping.

    **Raises**

    - `ValueError`: (lam, mu, tau) is not completely positive.

    **Example**

    ```python run
    from qliff.noise.channel import GeneralizedDamping

    ch = GeneralizedDamping.from_times(100e-6, 80e-6, 1e-6)
    print(ch.branches((0,)), ch.pauli_twirl((0,)))
    ```
    """

    is_pauli = False

    def __init__(self, lam: float, mu: float, tau: float):
        self.lam = float(lam)
        """The transverse shrink (float)."""
        self.mu = float(mu)
        """The longitudinal shrink (float)."""
        self.tau = float(tau)
        """The drift toward |0> (float)."""
        # Choi = diag(a, b, c, e) plus lam on |00><11|, CP iff all >= 0 and a e >= lam^2
        self.choi = (
            (1.0 + self.mu + self.tau) / 2.0,
            (1.0 - self.mu - self.tau) / 2.0,
            (1.0 - self.mu + self.tau) / 2.0,
            (1.0 + self.mu - self.tau) / 2.0,
        )
        """The diagonal (a, b, c, e) of the Choi matrix, which also holds `lam` on its |00><11| corners."""
        a, _b, _c, e = self.choi
        if min(self.choi) < -_TOL or a * e < self.lam**2 - _TOL:
            Check.fail(
                "(lam, mu, tau)",
                "be completely positive",
                (lam, mu, tau),
                "Build it with GeneralizedDamping.from_times(t1, t2, t) or from_gamma(gamma, p).",
            )

    @classmethod
    def from_times(cls, t1: float, t2: float, t: float) -> GeneralizedDamping:
        """
        Build the damping of a wait of `t` on a qubit with relaxation time `t1` and coherence time `t2`.

        **Parameters**

        - `t1` (float, seconds): the relaxation time T1.
        - `t2` (float, seconds): the coherence time T2, at most 2 * t1.
        - `t` (float, seconds): how long the qubit waits.

        **Returns**

        `GeneralizedDamping`: lam = exp(-t / t2), mu = exp(-t / t1), and tau = 1 - mu.

        **Raises**

        - `ValueError`: the times are not completely positive (t2 past 2 * t1).

        **Example**

        ```python run
        from qliff.noise.channel import GeneralizedDamping

        ch = GeneralizedDamping.from_times(100e-6, 80e-6, 1e-6)
        print(ch.lam, ch.mu, ch.tau)
        ```
        """
        mu = math.exp(-t / t1)

        return cls(math.exp(-t / t2), mu, 1.0 - mu)

    @classmethod
    def from_gamma(cls, gamma: float, p: float) -> GeneralizedDamping:
        """
        Build generalized amplitude damping as Nielsen and Chuang write it.

        **Parameters**

        - `gamma` (float): the damping strength, from 0 to 1.
        - `p` (float): the share of the damping toward |0>, from 0 to 1. 1 is plain amplitude
          damping.

        **Returns**

        `GeneralizedDamping`: lam = sqrt(1 - gamma), mu = 1 - gamma, and tau = gamma (2p - 1).

        **Raises**

        - `ValueError`: `gamma` or `p` is not from 0 to 1.

        **Example**

        ```python run
        from qliff.noise.channel import GeneralizedDamping

        print(GeneralizedDamping.from_gamma(0.1, 0.9).branches((0,)))
        ```
        """
        gamma = Check.prob(gamma, "gamma")
        p = Check.prob(p, "p")

        return cls(math.sqrt(1.0 - gamma), 1.0 - gamma, gamma * (2.0 * p - 1.0))

    def branches(self, targets: Targets) -> list[Branch]:
        """
        Give the branches on `targets`, the identity first (see `Channel.branches`).
        """
        (q,) = targets
        _a, b, c, _e = self.choi
        out = [
            ((self.mu + self.lam) / 2.0, []),
            ((self.mu - self.lam) / 2.0, [("Z", (q,))]),
            (c, [("R", (q,))]),
        ]
        if abs(b) > _TOL:
            out.append((b, [("R", (q,)), ("X", (q,))]))

        return out

    def kraus_branches(self, targets: Targets) -> list[_Kraus]:
        """
        Give the Kraus operators from the Choi matrix's eigen-decomposition (see `Channel.kraus_branches`). The {|00>,
        |11>} block gives two diagonal Kraus sums of I and Z, and the corners give sqrt(c) (X + iY) / 2 for relaxation
        and sqrt(b) (X - iY) / 2 for excitation.
        """
        (q,) = targets
        a, b, c, e = self.choi
        half = (a + e) / 2.0
        disc = math.hypot((a - e) / 2.0, self.lam)
        phi = 0.5 * math.atan2(2.0 * self.lam, a - e)
        cos_p = math.cos(phi)
        sin_p = math.sin(phi)

        out = []
        for val, alpha, beta in (
            (half + disc, cos_p, sin_p),
            (half - disc, -sin_p, cos_p),
        ):
            if val > _TOL:
                root = math.sqrt(val)
                out.append(
                    [
                        (complex(root * (alpha + beta) / 2.0), []),
                        (complex(root * (alpha - beta) / 2.0), [("Z", (q,))]),
                    ]
                )

        for weight, sign in ((c, 1.0), (b, -1.0)):
            if weight > _TOL:
                amp = math.sqrt(weight) / 2.0
                out.append(
                    [
                        (complex(amp), [("X", (q,))]),
                        (complex(0.0, sign * amp), [("Y", (q,))]),
                    ]
                )

        return out


def AmplitudeDamping(p: float) -> GeneralizedDamping:
    """
    Build plain amplitude damping: a qubit in |1> decays to |0> with chance `p`.

    **Parameters**

    - `p` (float): the decay chance, from 0 to 1.

    **Returns**

    `GeneralizedDamping`: lam = sqrt(1 - p), mu = 1 - p, and tau = p.

    **Raises**

    - `ValueError`: `p` is not from 0 to 1.

    **Example**

    ```python run
    from qliff.noise.channel import AmplitudeDamping

    print(AmplitudeDamping(0.1).branches((0,)))
    ```
    """
    return GeneralizedDamping.from_gamma(p, 1.0)


@dataclass(frozen=True)
class ChannelMeta:
    """
    How a channel instruction builds its channel from its argument, one entry of `CHANNEL_META`.
    """

    factory: Callable[[object], Channel]
    """Builds the channel from the instruction's argument."""
    arg_shape: str
    """The argument's shape (str): "p" (a chance), "theta" (an angle in radians), or "pauli1" and "pauli2" (one number, a dict, or a dense vector of rates)."""

    @property
    def two_qubit(self) -> bool:
        """
        True when the instruction acts on qubit pairs.
        """
        return self.arg_shape == "pauli2"


CHANNEL_META: dict[str, ChannelMeta] = {
    "DEPOLARIZE1": ChannelMeta(lambda arg: _pauli_set(arg, _PAULI1), "pauli1"),
    "DEPOLARIZE2": ChannelMeta(lambda arg: _pauli_set(arg, _PAULI2), "pauli2"),
    "PAULI_CHANNEL_1": ChannelMeta(lambda arg: _pauli_set(arg, _PAULI1), "pauli1"),
    "PAULI_CHANNEL_2": ChannelMeta(lambda arg: _pauli_set(arg, _PAULI2), "pauli2"),
    "X_ERROR": ChannelMeta(lambda p: PauliChannel({"X": p}), "p"),
    "Y_ERROR": ChannelMeta(lambda p: PauliChannel({"Y": p}), "p"),
    "Z_ERROR": ChannelMeta(lambda p: PauliChannel({"Z": p}), "p"),
    "RX": ChannelMeta(lambda theta: Rotation("X", theta), "theta"),
    "RY": ChannelMeta(lambda theta: Rotation("Y", theta), "theta"),
    "RZ": ChannelMeta(lambda theta: Rotation("Z", theta), "theta"),
    "AMPLITUDE_DAMP": ChannelMeta(AmplitudeDamping, "p"),
}
"""The channel instructions a `Circuit` takes, by name: `circuit.X_ERROR(0, 0.1)` builds its channel through `CHANNEL_META["X_ERROR"]`."""


def make_channel(name: str, arg: object) -> Channel:
    """
    Build the channel of a channel instruction from its name and argument.

    **Parameters**

    - `name` (str): the instruction name, a key of `CHANNEL_META` ("X_ERROR", "DEPOLARIZE1").
    - `arg` (object): its argument, as `CHANNEL_META[name].arg_shape` says. A `Channel` passes
      through as it is, whatever the name.

    **Returns**

    `Channel`: the channel.

    **Raises**

    - `ValueError`: `name` is not a channel instruction, or `arg` does not fit it.

    **Example**

    ```python run
    from qliff.noise.channel import make_channel

    print(make_channel("DEPOLARIZE1", 0.03).rates)
    ```
    """
    if isinstance(arg, Channel):
        return arg

    Check.one_of(name, "noise channel", CHANNEL_META, "Use a channel name from that list.")

    return CHANNEL_META[name].factory(arg)


def lower_rotation(name: str, arg: object) -> tuple[str, ...] | None:
    """
    Give the Clifford gates a rotation instruction is at a multiple of pi/2.

    **Parameters**

    - `name` (str): the instruction name.
    - `arg` (object): its argument.

    **Returns**

    `tuple` of str, or None: the gate names, or None for any other angle, channel or name.

    **Example**

    ```python run
    import math
    from qliff.noise.channel import lower_rotation

    print(lower_rotation("RZ", math.pi / 2), lower_rotation("RZ", 0.3))
    ```
    """
    if name not in CHANNEL_META and not isinstance(arg, Channel):
        return None

    return getattr(make_channel(name, arg), "clifford", None)


def bias_split(p: float, eta: float, axis: str) -> tuple[float, float, float]:
    """
    Split a total Pauli rate `p` with bias `eta` toward one axis.

    With eta = p_axis / (the sum of the other two), p_axis = p eta / (1 + eta) and each other Pauli gets
    p / (2 (1 + eta)), so eta = 0.5 is depolarizing.

    **Parameters**

    - `p` (float): the total rate, from 0 to 1.
    - `eta` (float): the bias, 0 or more.
    - `axis` (str): the heavy Pauli, "X", "Y" or "Z".

    **Returns**

    `tuple` (px, py, pz): the three rates.

    **Raises**

    - `ValueError`: `axis` is not "X", "Y" or "Z", `p` is not from 0 to 1, or `eta` is below 0.

    **Example**

    ```python run
    from qliff.noise.channel import bias_split

    print(bias_split(0.03, 10.0, "Z"), bias_split(0.03, 0.5, "X"))
    ```
    """
    Check.one_of(axis, "bias axis", _PAULI1, "Pass the bias axis as 'X', 'Y' or 'Z'.")
    p = Check.prob(p, "p")
    eta = Check.at_least(eta, "bias eta", 0.0, "Pass a bias eta of 0 or more.")
    heavy = p * eta / (1.0 + eta)
    light = p / (2.0 * (1.0 + eta))

    return tuple(heavy if a == axis else light for a in _PAULI1)


def channel_arg(
    channel: str,
    p: float,
    bias: float | None = None,
    bias_axis: str | None = None,
) -> object:
    """
    Give the argument that the channel instruction `channel` takes at strength `p`.

    **Parameters**

    - `channel` (str): the instruction name, a key of `CHANNEL_META`.
    - `p` (float): the strength.
    - `bias` (float or None, default None): the bias eta toward `bias_axis` (see `bias_split`).
      None gives `p` itself.
    - `bias_axis` (str or None, default None): the heavy Pauli, "X", "Y" or "Z". Nothing
      defaults it, so give it with `bias`.

    **Returns**

    `float` or `tuple`: `p`, or the (px, py, pz) of `bias_split`.

    **Raises**

    - `ValueError`: `channel` is not a channel instruction, `bias` is given to a channel that
      is not a one-qubit Pauli channel, or the bias numbers are wrong (see `bias_split`).

    **Example**

    ```python run
    from qliff.noise.channel import channel_arg

    print(channel_arg("DEPOLARIZE1", 0.03), channel_arg("PAULI_CHANNEL_1", 0.03, 2.0, "Z"))
    ```
    """
    Check.one_of(channel, "noise channel", CHANNEL_META, "Use a channel name from that list.")
    if bias is None:
        return p

    biasable = [n for n, meta in CHANNEL_META.items() if meta.arg_shape == "pauli1"]
    Check.one_of(channel, "biased channel", biasable, "Give two-qubit rates as a dict.")

    return bias_split(p, bias, bias_axis)


def apply_data_noise(
    append,
    channel: str,
    qubits,
    p: float,
    bias: float | None = None,
    bias_axis: str | None = None,
) -> None:
    """
    Add channel `channel` at strength `p` on every qubit, or on each next pair for a two-qubit channel.

    For a two-qubit channel, an odd last qubit is left out.

    **Parameters**

    - `append` (callable): called as `append(name, targets, arg)` for each place, as
      `Circuit.append`.
    - `channel` (str): the instruction name, a key of `CHANNEL_META`.
    - `qubits` (iterable of int): the qubits.
    - `p` (float): the strength.
    - `bias` (float or None, default None): the bias, as in `channel_arg`.
    - `bias_axis` (str or None, default None): the heavy Pauli, as in `channel_arg`.

    **Raises**

    - `ValueError`: as `channel_arg` raises.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise.channel import apply_data_noise

    c = Circuit(3)
    apply_data_noise(c.append, "DEPOLARIZE2", range(3), 0.01)
    print(c.instructions)
    ```
    """
    qubits = list(qubits)
    arg = channel_arg(channel, p, bias, bias_axis)
    width = 2 if CHANNEL_META[channel].two_qubit else 1
    for i in range(0, len(qubits) - width + 1, width):
        append(channel, qubits[i : i + width], arg)


# single-qubit P -> U P U^dag on (x, z) bits: (x', z', sign flip)
_CONJ = {
    "X": lambda x, z: (x, z, z),
    "Y": lambda x, z: (x, z, x ^ z),
    "Z": lambda x, z: (x, z, x),
    "H": lambda x, z: (z, x, x & z),
    "S": lambda x, z: (x, z ^ x, x & z),
    "S_DAG": lambda x, z: (x, z ^ x, x & (z ^ 1)),
}


def _preserves(ops: list[Op], axis: str) -> bool:
    bits = {}
    for gate, qubits in ops:
        conj = _CONJ.get(gate)
        if conj is None:
            return False

        q = qubits[0]
        x, z, sign = bits.get(q, (1, 0, 0) if axis == "X" else (0, 1, 0))
        x, z, flip = conj(x, z)
        bits[q] = (x, z, sign ^ flip)

    want = (1, 0) if axis == "X" else (0, 1)

    return all((x, z) == want and sign == 0 for x, z, sign in bits.values())


def blind_axis(channel: str | Channel, arg: object = None) -> str | None:
    """
    Give the memory basis that no live fault of `channel` is ever detected in.

    Every live fault (weight not 0) fixes that basis's Pauli on every qubit, sign included.

    **Parameters**

    - `channel` (str or `Channel`): an instruction name, or a channel.
    - `arg` (object, default None): the instruction's argument, for a name.

    **Returns**

    `str` or None: "Z" or "X", or None when no basis is blind or the channel has no live fault.

    **Example**

    ```python run
    from qliff.noise.channel import blind_axis

    print(blind_axis("Z_ERROR", 0.1), blind_axis("X_ERROR", 0.1), blind_axis("DEPOLARIZE1", 0.1))
    ```
    """
    ch = channel if isinstance(channel, Channel) else make_channel(channel, arg)
    live = [ops for w, ops in ch.branches(tuple(range(ch.arity)))[1:] if w != 0.0]
    if not live:
        return None

    for axis in ("Z", "X"):
        if all(_preserves(ops, axis) for ops in live):
            return axis

    return None
