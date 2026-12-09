"""
Clifford-deformed surface codes (Dua, Kubica, Jiang, Flammia, Gullans, PRX Quantum 5, 010347, 2024), fixed or
changed round by round, and stacks of patches running joint logical gates: transversal CNOT, CZ and H, and
fold-transversal S (Moussa, PRA 94, 042316, 2016, and Breuckmann and Burton, Quantum 8, 1372, 2024).
"""

from __future__ import annotations

import warnings
from math import lcm

import numpy as np

from .. import _abi
from .._util import Check, see
from ..both import Both
from . import _algebra, _memory
from .base import Code
from .surface import surface

# a one-qubit Clifford, by its images of X, Y, Z, as the gates that make it in turn
_GATES = {
    "XYZ": (),
    "ZYX": ("H",),
    "YXZ": ("S",),
    "XZY": ("H", "S", "H"),
    "ZXY": ("H", "S"),
    "YZX": ("S", "H"),
}
_BITS = {"X": 1, "Z": 2, "Y": 3}
PATTERNS = ("surface", "xzzx", "zxxz", "xy", "random")


def cdsc(*size: int, pattern="xzzx", seed: int | None = None) -> Code:
    """
    Build a Clifford-deformed surface code (Dua, Kubica, Jiang, Flammia and Gullans, PRX Quantum 5, 010347, 2024):
    `surface(*size)` with a one-qubit Clifford on each qubit. A list of patterns is a schedule that changes the
    deformation round by round.

    **Parameters**

    - `*size` (int): the patch size, as `surface` takes it.
    - `pattern` (str, dict {qubit: str}, or list, default "xzzx"): "xzzx" puts H on the qubits whose `parity` is
      1, "zxxz" on those whose `parity` is 0, "xy" puts H_YZ on every qubit, "random" draws I, H or H_YZ per
      qubit, and "surface" changes nothing. A dict names each qubit's Clifford, as `Code.deform` takes them. A
      list is a schedule: round t uses entry t mod its length.
    - `seed` (int or None, default None): the seed for "random". None draws a fresh seed.

    **Returns**

    `Code`, or a `Varying` when `pattern` is a list.

    **Raises**

    - `ValueError`: `pattern` is an empty list or another word, or `size` is wrong for `surface`.

    **Example**

    ```python run
    from qliff.codes import cdsc

    print(cdsc(3))
    print(cdsc(3, pattern=["xzzx", "zxxz"]).codes)
    ```
    """
    base, rng = surface(*size), np.random.default_rng(seed)
    if isinstance(pattern, (list, tuple)):
        Check.nonempty(pattern, "pattern", "Pass a schedule with at least one entry, as pattern=['xzzx', 'zxxz'].")

        return Varying([_deformed(base, p, rng) for p in pattern])

    return _deformed(base, pattern, rng)


def _deformed(base: Code, pattern, rng) -> Code:
    if isinstance(pattern, dict):
        what = pattern
    else:
        Check.one_of(pattern, "pattern", PATTERNS, "Pass pattern='xzzx', or a {qubit: Clifford} dict.")
        side = {"xzzx": 1, "zxxz": 0}.get(pattern)
        what = ({q: "H" for q in range(base.num_qubits) if base.parity[q] == side} if side is not None
                else dict.fromkeys(range(base.num_qubits), "H_YZ") if pattern == "xy"
                else dict(enumerate(rng.choice(["I", "H", "H_YZ"], base.num_qubits).tolist())) if pattern == "random"
                else {})  # fmt: skip
    code = base.deform(what)
    code.name = f"cdsc {pattern if isinstance(pattern, str) else 'custom'}"

    return code


def stack(patches) -> Varying:
    """
    Set patches side by side as one code, qubits, checks and logicals patch after patch, to run logical gates
    between them with `Varying.graph` and `Varying.chain`. A patch that changes round by round (a `Varying`) changes
    in the stack too.

    **Parameters**

    - `patches` (list of `Code` or `Varying`): the patches, in order.

    **Returns**

    `Varying`: the stack, with `blocks` giving each patch's qubits.

    **Raises**

    - `ValueError`: `patches` is empty.

    **Example**

    ```python run
    from qliff.codes import stack, surface

    patches = stack([surface(3), surface(3)])
    print(patches, patches.blocks)
    ```
    """
    patches = list(patches)
    Check.nonempty(patches, "patches", "Pass at least one patch, as stack([surface(3), surface(3)]).")
    rounds = [getattr(p, "codes", [p]) for p in patches]
    off = np.cumsum([0] + [p.num_qubits for p in patches]).tolist()
    blocks = [(o, p.num_qubits) for o, p in zip(off, patches)]

    out = Varying([_union([r[t % len(r)] for r in rounds]) for t in range(lcm(*map(len, rounds)))], blocks)
    out.folds, out.duals = ([getattr(p, name, None) for p in patches] for name in ("_fold", "_dual"))

    return out


def _union(codes: list) -> Code:
    off = np.cumsum([0] + [c.num_qubits for c in codes]).tolist()
    moved = lambda ops, o: [[(q + o, p) for q, p in op] for op in ops]  # noqa: E731
    checks, xs, zs, coords, order, w, m = [], [], [], [], [], 0.0, 0
    for c, o in zip(codes, off):
        checks += moved(c.checks, o)
        xs += moved(c._pairs[0], o)
        zs += moved(c._pairs[1], o)
        order += [m + i for i in (c.order or range(len(c.checks)))]
        m += len(c.checks)
        if c.coords is not None and coords is not None:
            coords += [(pt[0] + w, pt[1]) for pt in c.coords]
            w += max(pt[0] for pt in c.coords) + 2
        else:
            coords = None
    out = Code(off[-1], checks, logical_x=xs, logical_z=zs, coords=coords, order=order,
               parity=sum((c.parity for c in codes), []), slots=sum((c.slots for c in codes), []), name="stack")  # fmt: skip
    out._images = sum((_memory.images(c) for c in codes), [])

    return out


def _base(code: Code) -> list[str]:
    img, (_lens, qubits, letters) = _memory.images(code), code._corners

    return ["XYZ"[img[q].index("_XZY"[p])] for q, p in zip(qubits.tolist(), letters.tolist())]


class Varying(Code):
    """
    A code whose checks change round by round: round t measures `codes[t % len(codes)]`, a deformation
    (`Code.deform`) of one code. Between rounds, each data qubit turns by the Clifford that takes one deformation to
    the next.

    **Parameters**

    - `codes` (list of `Code`): the codes in turn, each a deformation of the code `codes[0]` deforms, with every
      check a detector.
    - `blocks` (list of (int, int), or None, default None): per patch, its first qubit and its qubit count. None
      makes the whole code one patch.

    **Raises**

    - `ValueError`: `codes` is empty, or an entry is not a deformation of that one code with every check a
      detector.

    **Example**

    ```python run
    from qliff.codes import Varying, surface

    code = surface(3)
    print(Varying([code, code.deform("H", on="odd")]).memory(2))
    ```
    """

    def __init__(self, codes, blocks=None):
        codes = list(codes)
        Check.nonempty(codes, "codes", "Pass at least one code, as Varying([surface(3)]).")
        first = codes[0]
        self.__dict__.update(first.__dict__)
        base = _base(first)
        for t, code in enumerate(codes):
            if not (code.num_qubits == first.num_qubits and code.order == first.order and _base(code) == base
                    and code.detect == [[i] for i in range(len(code._corners[0]))]
                    and all(np.array_equal(a, b) for a, b in zip(code._corners[:2], first._corners[:2]))):  # fmt: skip
                Check.fail(f"codes[{t}]", "be a deformation of the code codes[0] deforms, every check a detector", code,
                           "Build every entry with code.deform(...) from one code.")  # fmt: skip
        self.codes = codes
        """The codes in turn (list of `Code`): round t measures `codes[t % len(codes)]`."""
        self.blocks = blocks or [(0, first.num_qubits)]
        """Per patch, its first qubit and its qubit count (list of (int, int))."""
        self.folds = self.duals = [None] * len(self.blocks)
        """Per patch, its fold (`folds`) and its ZX-duality (`duals`) as a qubit map, or None. `stack` fills them in."""

    def memory(self, rounds: int, basis: str | None = None, *, reset: bool = True):
        """
        Build the memory experiment, each round measuring its own code (see `Code.memory`). A code that changes
        round by round takes only `reset=True`.
        """
        if len(self.codes) == 1:
            return super().memory(rounds, basis, reset=reset)

        if basis is None:
            return Both(X=self.memory(rounds, "X", reset=reset), Z=self.memory(rounds, "Z", reset=reset))

        if not reset:
            Check.fail("reset", "be True for a code that changes round by round", reset, "Pass reset=True.")
        k = len(self._pairs[0])
        basis = basis * k if basis in ("X", "Z") else basis
        if not isinstance(basis, str) or len(basis) != k or set(basis) - {"X", "Z"}:
            Check.fail(
                "basis",
                f"be 'X', 'Z', or one letter X or Z per logical qubit ({k})",
                basis,
                "Pass basis='X', or leave basis out for both.",
            )

        return _run(self, rounds, basis, basis, [[i] for i in range(k)])

    def graph(self, edges, rounds: int = 1, basis: str | None = None):
        """
        Build a graph state of patches in its CSS form: targets start in |0> and the other patches in |+>, then
        `rounds` rounds run, a transversal CNOT per edge, `rounds` more rounds, and the readout. In "X" each patch that
        is not a target has an observable, X on it and its targets, and in "Z" each target has one, Z on it and its
        controls.

        **Parameters**

        - `edges` (list of (int, int)): the (control, target) patch pairs. No patch is both a control and a
          target.
        - `rounds` (int, default 1): the rounds before and after the CNOTs, at least 1.
        - `basis` (str or None, default None): "X" or "Z" for every patch. None gives both.

        **Returns**

        `Both` of `Circuit` when `basis` is None, else one `Circuit`.

        **Raises**

        - `ValueError`: `basis` is another letter, an edge names a patch that is not there, a patch is both a
          control and a target, `rounds` is below 1, or a patch has more than one logical qubit.

        **Example**

        ```python run
        from qliff.codes import stack, surface

        print(stack([surface(3), surface(3)]).graph([(0, 1)]))
        ```
        """
        if basis is None:
            return Both(X=self.graph(edges, rounds, "X"), Z=self.graph(edges, rounds, "Z"))

        Check.one_of(basis, "basis", ("X", "Z"))
        k = self._one_each("graph")
        edges = [(int(v), int(u)) for v, u in edges]
        Check.qubits([v for e in edges for v in e], k, "edges patch", f"Use patch numbers from 0 to {k - 1}.")
        controls, targets = {v for v, _u in edges}, {u for _v, u in edges}
        if controls & targets:
            Check.fail(
                "edges",
                "go from controls to targets, with no patch as both",
                edges,
                "Drop the edges that make a patch both.",
            )
        rounds = int(Check.at_least(rounds, "rounds", 1))
        if basis == "X":
            obs = [[v, *(u for a, u in edges if a == v)] for v in range(k) if v not in targets]
        else:
            obs = [[u, *(v for v, b in edges if b == u)] for u in sorted(targets)]
        layers: list[list] = []
        for e in edges:
            free = next((layer for layer in layers if not set(e) & {v for f in layer for v in f}), None)
            free.append(e) if free is not None else layers.append([e])
        prep = "".join("Z" if v in targets else "X" for v in range(k))

        return _run(
            self, 2 * rounds, prep, basis * k, obs, {rounds: [[("CX", v, u) for v, u in layer] for layer in layers]}
        )

    def chain(self, steps, prep, rounds: int = 1, basis: str | None = None):
        """
        Run logical gates between patches in turn, with `rounds` rounds of checks before, between and after the
        steps, and with observables the readout can see among the stabilisers of the state the gates make. A Y in
        `prep` or `basis` warns (`RuntimeWarning`), since one fault flips that logical unseen at any distance.

        **Parameters**

        - `steps` (list): the steps in turn. A step is one gate or a list of gates: ("H", v) transversal H,
          ("S", v) fold-transversal S, ("CX", a, b) or ("CZ", a, b), on patch numbers v, a and b.
        - `prep` (str): the state each patch starts in: "X", "Y" or "Z" for every patch, or one letter per
          patch, as "XZ".
        - `rounds` (int, default 1): the rounds before, between and after the steps, at least 1.
        - `basis` (str or None, default None): the readout letters, as `prep` takes them. None gives "X" and "Z"
          both.

        **Returns**

        `Both` of `Circuit` when `basis` is None, else one `Circuit`.

        **Raises**

        - `ValueError`: a gate is not "H", "S", "CX" or "CZ", has the wrong number of patches, or names a patch
          that is not there or one patch twice.
        - `ValueError`: ("S", v) acts on a patch that is not an undeformed square unrotated surface code, or a CX
          or CZ joins patches of different sizes.
        - `ValueError`: `prep` or `basis` has another letter or the wrong length, `basis` reads no stabiliser of
          the state, or a patch has more than one logical qubit.

        **Example**

        ```python run
        from qliff.codes import stack, surface

        patches = stack([surface(3), surface(3)])
        print(patches.chain([("CX", 0, 1)], "XZ"))
        ```
        """
        if basis is None:
            return Both(X=self.chain(steps, prep, rounds, "X"), Z=self.chain(steps, prep, rounds, "Z"))

        k = self._one_each("chain")
        prep, read = _letters(prep, k, "prep"), _letters(basis, k, "basis")
        if "Y" in prep + read:  # a product Y, not the in-place Y of Gidney (Quantum 8, 1310, 2024)
            warnings.warn(
                f"chain(prep={prep!r}, basis={read!r}): a Y letter prepares or reads the patch in a product of X and Z "
                "letters, which one fault flips unseen, so its logical error does not fall with distance. To test S "
                "under noise, run it twice in X: chain([('S', v), ('S', v)], 'X', basis='X')." + see("logical#chain-logical-gates"),
                RuntimeWarning,
                stacklevel=2,
            )  # fmt: skip
        steps = [_layered([s] if s and isinstance(s[0], str) else s, k) for s in steps]
        rounds = int(Check.at_least(rounds, "rounds", 1))
        obs = _readable(prep, [g for s in steps for layer in s for g in layer], read)
        if not obs:
            Check.fail(
                "basis",
                "read at least one stabiliser of the state the gates make",
                basis,
                "Pass one readout letter per patch, as basis='XX'.",
            )

        return _run(
            self, rounds * (len(steps) + 1), prep, read, obs, {rounds * (i + 1): s for i, s in enumerate(steps)}
        )

    def _one_each(self, what: str) -> int:
        k = len(self.blocks)
        if len(self._pairs[0]) != k:
            Check.fail(f"code.{what}(...)", f"have as many logical qubits as patches ({k})", len(self._pairs[0]),
                       "Stack patches with one logical qubit each, as stack([surface(3), surface(3)]).")  # fmt: skip

        return k


def _letters(basis, k: int, name: str) -> str:
    basis = basis * k if basis in ("X", "Y", "Z") else basis
    if not isinstance(basis, str) or len(basis) != k or set(basis) - set("XYZ"):
        Check.fail(name, f"be 'X', 'Y' or 'Z', or one of them per patch ({k})", basis, f"Pass {name}='Z'.")

    return basis


def _layered(gates, k: int) -> list:
    layers, last = [], [-1] * k
    for g in gates:
        name, ps = g[0], [int(v) for v in g[1:]]
        Check.one_of(
            name, "steps gate", ("H", "S", "CX", "CZ"), "Use ('H', v), ('S', v), ('CX', a, b) or ('CZ', a, b)."
        )
        Check.count(
            ps,
            1 if name in ("H", "S") else 2,
            f"{name} patches",
            "Write ('H', v) or ('S', v) on one patch, ('CX', a, b) or ('CZ', a, b) on two.",
        )
        Check.qubits(ps, k, "steps patch", f"Use patch numbers from 0 to {k - 1}.")
        if len(set(ps)) < len(ps):
            Check.fail(
                f"{name} patches", "be two different patches", g, f"Pass two different patches, as ('{name}', 0, 1)."
            )
        at = max(last[v] for v in ps) + 1
        if at == len(layers):
            layers.append([])
        layers[at].append((name, *ps))
        for v in ps:
            last[v] = at

    return layers


def _readable(prep: str, gates: list, read: str) -> list:
    """
    The prepared logical state's stabilisers pushed through the gates -> a base of their products that the readout
    reads, each as the patches it is on.
    """
    k = len(prep)
    x, z = (np.diag([p != not_ for p in prep]).astype(np.int64) for not_ in ("Z", "X"))
    for name, v, *u in gates:
        if name == "H":
            x[:, v], z[:, v] = z[:, v].copy(), x[:, v].copy()
        elif name == "S":
            z[:, v] ^= x[:, v]
        elif name == "CX":
            x[:, u[0]] ^= x[:, v]
            z[:, v] ^= z[:, u[0]]
        else:
            z[:, u[0]] ^= x[:, v]
            z[:, v] ^= x[:, u[0]]
    # per patch, the part its readout letter cannot see: Z under X, X under Z, X + Z under Y
    blind = np.array([z[:, v] if r == "X" else x[:, v] if r == "Z" else x[:, v] ^ z[:, v] for v, r in enumerate(read)])
    combos = _abi.unpack(_algebra._nullspace(_algebra._pack(blind.astype(np.uint8)), k), k).astype(np.int64)

    return [np.flatnonzero((c @ x) % 2 | (c @ z) % 2).tolist() for c in combos]


def _op(x: list, z: list, letter: str) -> list:
    if letter != "Y":
        return x if letter == "X" else z

    bits: dict = {}
    for q, p in x + z:
        bits[q] = bits.get(q, 0) ^ _BITS[p]

    return [(q, "_XZY"[b]) for q, b in bits.items() if b]


def _run(code: Varying, rounds: int, prep: str, read: str, obs: list, steps=None):
    """
    Prepare the logicals in `prep`, `rounds` rounds (round t the schedule's code t), read out in `read`, with an
    observable per group of logicals in `obs`. `steps` {t: layers}: the logical gates before round t.
    """
    from ..circuit import Circuit

    rounds = int(Check.at_least(rounds, "rounds", 1))
    steps, cache = steps or {}, {}
    n, m = code.num_qubits, len(code._corners[0])

    def at(t: int, turned: frozenset) -> Code:
        key = (t % len(code.codes), turned)
        if key not in cache:
            hs = {q: "H" for v in turned for q in range(code.blocks[v][0], sum(code.blocks[v]))}
            cache[key] = code.codes[key[0]].deform(hs) if hs else code.codes[key[0]]

        return cache[key]

    def frame(c: Code, basis: str, turned: frozenset):
        # a turned patch's logical X is its (H-deformed) code's Z, and its Z the code's X
        tracked = [_op(*((z, x) if i in turned else (x, z)), b) for i, (x, z, b) in enumerate(zip(*c._pairs, basis))]

        return tracked, *_memory._frame(n, c._plan.items, c._plan.on, tracked)

    turned = frozenset()
    now = at(0, turned)
    pos = now._plan.odds[1].tolist()
    _t, letter0, closed0 = frame(now, prep, turned)
    c = Circuit()
    c.append("R", range(n + m))
    _turn(c, letter0)
    for t in range(rounds):
        partners = {}
        if t:
            prev = now
            if t in steps:
                prev, turned, partners = _apply(c, lambda s: at(t - 1, s), turned, steps[t], code)
            now = at(t, turned)
            _shift(c, prev, now)
        rec = c.num_measurements
        c.instructions += _memory._rounds(now, 1, True)[0]
        c.num_measurements += m
        for j in range(m):
            if t:  # a check's image through the gates is it times its partners, all measured this round
                c.detector(rec + pos[j], rec - m + pos[j], *(rec + pos[i] for i in partners.get(j, ())))
            elif closed0[j]:
                c.detector(rec + pos[j])
    tracked, letter1, closed1 = frame(now, read, turned)
    c.tick()
    _turn(c, letter1, undo=True)
    data = c.num_measurements
    c.append("M", range(n))
    count, dq = now._plan.qubits
    cut = np.concatenate([[0], np.cumsum(count)]).tolist()
    for j in np.flatnonzero(closed1).tolist():
        c.detector(data - m + pos[j], *(data + dq[cut[j] : cut[j + 1]]).tolist())
    for i, group in enumerate(obs):
        for v in group:
            c.observable(i, *(data + q for q, _p in tracked[v]))

    return c


def _turn(c, letters: list, undo: bool = False) -> None:
    turn = [q for q, p in enumerate(letters) if p != "Z"]
    ys = [q for q, p in enumerate(letters) if p == "Y"]
    for name, qs in (("S_DAG", ys), ("H", turn)) if undo else (("H", turn), ("S", ys)):
        if qs:
            c.append(name, qs)


def _shift(c, prev: Code, now: Code) -> None:
    # each data qubit turned from prev's deformation to now's: the V with V(prev(P)) = now(P)
    seqs = []
    for a, b in zip(_memory.images(prev), _memory.images(now)):
        v = dict(zip(a, b))
        seqs.append(_GATES["".join(v[p] for p in "XYZ")])
    for step in range(3):
        for name in ("H", "S"):
            qs = [q for q, s in enumerate(seqs) if len(s) > step and s[step] == name]
            if qs:
                c.append(name, qs)


def _apply(c, code_of, turned: frozenset, layers: list, dev: Varying) -> tuple:
    """
    Apply a step's logical gates to the data layer by layer, pushing each check's Pauli through them. Returns the code
    after, the patches turned by H, and per check the other checks its image picks up (`code_of(turned)` gives the code
    at each point).
    """
    lens, qubits, letters = code_of(turned)._corners
    cut = np.concatenate([[0], np.cumsum(lens)]).tolist()
    qs, ls = qubits.tolist(), letters.tolist()
    paulis = [dict(zip(qs[a:b], ls[a:b])) for a, b in zip(cut, cut[1:])]
    for layer in layers:
        img, ones, gates = _memory.images(code_of(turned)), {"H": [], "S": [], "S_DAG": []}, []

        def letter(v: int, q: int, p: str) -> int:
            return _BITS[img[q][2 * ((p == "Z") != (v in turned))]]

        for name, v, *u in layer:
            o, nv = dev.blocks[v]
            if name == "H":
                ones["H"] += range(o, o + nv)
                turned = turned ^ {v}
            elif name == "S":
                fold = dev.folds[v]
                if fold is None or any(img[o + q] != ("ZYX" if v in turned else "XYZ") for q in range(nv)):
                    Check.fail(f"('S', {v})", "act on an undeformed square unrotated surface patch, whose fold (the transpose) "
                               "is its own inverse", v, "Build that patch with surface(3, rotated=False)." + see("logical#chain-logical-gates"))  # fmt: skip
                for i, q in enumerate(q for q in range(nv) if fold[q] == q):
                    ones["S_DAG" if i % 2 else "S"].append(o + q)
                gates += [(o + q, o + f, 2, 2) for q, f in enumerate(fold) if f > q]
            else:
                u = u[0]
                ou, nu = dev.blocks[u]
                if nv != nu:
                    Check.fail(f"('{name}', {v}, {u})", "join two patches with as many qubits each", (nv, nu),
                               "Stack patches of one size, as stack([surface(3), surface(3)]).")  # fmt: skip
                # CX alike or CZ unalike pairs qubit for qubit, else through the target's ZX-duality (its transpose)
                pair = range(nu) if (name == "CX") == ((v in turned) == (u in turned)) else dev.duals[u]
                if pair is None:
                    Check.fail(f"('{name}', {v}, {u})", "pair patches turned alike by H (CX) or unalike (CZ), or square "
                               "unrotated surface patches, which pair through their transpose", (v, u),
                               "Build both patches with surface(3, rotated=False)." + see("logical#chain-logical-gates"))  # fmt: skip
                gates += [(o + i, ou + j, letter(v, o + i, "Z"), letter(u, ou + j, "Z" if name == "CZ" else "X"))
                          for i, j in enumerate(pair)]  # fmt: skip
        c.tick()
        for name, on in ones.items():
            if on:
                c.append(name, on)
        _cp(c, gates)
        hs, ss = set(ones["H"]), set(ones["S"] + ones["S_DAG"])
        for p in paulis:  # H swaps X and Z, S puts a Z on an X, a controlled Pauli spreads anticommuting letters
            for q in hs & p.keys():
                p[q] = (p[q] & 1) << 1 | p[q] >> 1
            for q in ss & p.keys():
                p[q] ^= (p[q] & 1) << 1
            for a, b, pa, pb in gates:
                la, lb = p.get(a, 0), p.get(b, 0)
                p[a], p[b] = la ^ (pa if lb and lb != pb else 0), lb ^ (pb if la and la != pa else 0)
    end = code_of(turned)
    lens, qubits, letters = end._corners
    cut = np.concatenate([[0], np.cumsum(lens)]).tolist()
    qs, ls = qubits.tolist(), letters.tolist()
    owner = (np.searchsorted([o for o, _n in dev.blocks], np.arange(end.num_qubits), side="right") - 1).tolist()
    index = {frozenset(zip(qs[a:b], ls[a:b])): j for j, (a, b) in enumerate(zip(cut, cut[1:]))}
    out = {}
    for j, p in enumerate(paulis):
        parts: dict = {}
        for q, lt in p.items():
            if lt:
                parts.setdefault(owner[q], []).append((q, lt))
        got = []
        for part in parts.values():
            halves = [part] if frozenset(part) in index else [[(q, x & b) for q, x in part if x & b] for b in (1, 2)]
            got += [index.get(frozenset(h), -1) for h in halves if h]
        # a patch's part must be one check or one X and one Z check: more needs a GF(2) solve
        if j not in got or -1 in got:
            Check.fail(f"checks[{j}]", "map onto checks under the logical gates (patches of one code, qubit for qubit)", end.checks[j],
                       "Stack copies of one code, as stack([surface(3), surface(3)]).")  # fmt: skip
        out[j] = [i for i in got if i != j]

    return end, turned, out


def _cp(c, gates: list) -> None:
    # controlled Paulis (a on pa, b on pb: 1 X, 2 Z, 3 Y) as CX / CZ: a Y turned to X by S, of two X's one to Z by H
    ys, hs, cx, cz = [], [], [], []
    for a, b, pa, pb in gates:
        if pa == 3:
            ys.append(a)
            pa = 1
        if pb == 3:
            ys.append(b)
            pb = 1
        if pa == pb == 1:
            hs.append(b)
            pb = 2
        if pa == pb == 2:
            cz += (a, b)
        else:
            cx += (a, b) if pa == 2 else (b, a)
    for name, qs in (("S_DAG", ys), ("H", hs), ("CX", cx), ("CZ", cz), ("H", hs), ("S", ys)):
        if qs:
            c.append(name, qs)
