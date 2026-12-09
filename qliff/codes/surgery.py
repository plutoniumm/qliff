"""
Lattice surgery on rotated surface-code patches (Horsman, Fowler, Devitt, Van Meter, NJP 14, 123011, 2012), as d x d
tiles on a grid with one line of fresh qubits between neighbors. A merge readies its gap and measures the joined
region's checks, and the product of its seam checks in the first round is the joint outcome: ZZ for tiles side by
side, XX for stacked tiles.

**Example**

```python run
from qliff.codes import surgery

print(surgery.merge(3))
```
"""

from __future__ import annotations

from itertools import combinations

from .._util import Check
from ..both import Both

_OTHER = {"X": "Z", "Z": "X"}


def merge(distance: int, rounds: int | None = None, basis: str | None = None, *, joint: str = "ZZ", between: int = 1,
          state: str = "00"):  # fmt: skip
    """
    Build a lattice-surgery merge of two `distance` x `distance` patches, side by side for "ZZ" and stacked for "XX":
    apart, joined, split, and read out. In the joint's letter the observables are each patch's logical and then the
    joint outcome, and in the other letter the one observable is the two patches' product.

    **Parameters**

    - `distance` (int): the patch distance, at least 2.
    - `rounds` (int or None, default None): the rounds joined. None gives `distance` rounds.
    - `basis` (str or None, default None): "X" or "Z", the letter both patches start in and are read in. None
      gives both.
    - `joint` (str, default "ZZ"): the joint measurement, "ZZ" or "XX".
    - `between` (int, default 1): the rounds apart, before and after the merge.
    - `state` (str, default "00"): one bit per patch. "1" flips that patch's input, from |0> to |1> in "Z" or from
      |+> to |-> in "X".

    **Returns**

    `Both` of `Circuit` when `basis` is None, else one `Circuit`.

    **Raises**

    - `ValueError`: `joint` or `basis` is another word, `distance` is below 2, `state` is not two bits, or `rounds`
      or `between` is below 0.

    **Example**

    ```python run
    from qliff.codes.surgery import merge

    print(merge(3, joint="XX"))
    ```
    """
    if basis is None:
        return Both({b: merge(distance, rounds, b, joint=joint, between=between, state=state) for b in ("X", "Z")})

    Check.one_of(joint, "joint", ("ZZ", "XX"))
    Check.one_of(basis, "basis", ("X", "Z"))
    d = distance
    g = _Grid(d)
    a, b = (0, 0), ((0, 1) if joint == "ZZ" else (1, 0))
    apart = [g.lone(a), g.lone(b)]
    phases = [(apart, between), ([g.join([(a, b)], joint[0])], d if rounds is None else rounds), (apart, between)]
    tiles = {a: basis, b: basis}
    obs = [[(a, basis)], [(b, basis)]] if basis == joint[0] else [[(a, basis), (b, basis)]]

    return _run(g, tiles, phases, tiles, obs, joint="obs", flips=_flips((a, b), state, basis))


def cnot(
    distance: int,
    rounds: int | None = None,
    basis: str | None = None,
    *,
    between: int = 1,
    state: str = "00",
):
    """
    Build a logical CNOT by lattice surgery, from patch C onto patch T through an ancilla patch A in |+> beside C and
    above T: ZZ joins C and A, then XX joins A and T, and A is read in Z. In "Z" the observables are Z_C and Z_T
    (which carries the input's Z_C Z_T), and in "X" they are X_C X_T (which carries the input's X_C) and X_T.

    **Parameters**

    - `distance` (int): the patch distance, at least 2.
    - `rounds` (int or None, default None): the rounds of each join. None gives `distance` rounds.
    - `basis` (str or None, default None): "X" or "Z", the letter C and T start in and are read in. None gives
      both.
    - `between` (int, default 1): the rounds apart, before, between and after the joins.
    - `state` (str, default "00"): one bit for C, then one for T. "1" flips that patch's input.

    **Returns**

    `Both` of `Circuit` when `basis` is None, else one `Circuit`.

    **Raises**

    - `ValueError`: `basis` is another letter, `distance` is below 2, `state` is not two bits, or `rounds` or
      `between` is below 0.

    **Example**

    ```python run
    from qliff.codes.surgery import cnot

    print(cnot(3))
    ```
    """
    if basis is None:
        return Both({b: cnot(distance, rounds, b, between=between, state=state) for b in ("X", "Z")})

    Check.one_of(basis, "basis", ("X", "Z"))
    d = distance
    g = _Grid(d)
    C, A, T = (0, 0), (0, 1), (1, 1)
    r = d if rounds is None else rounds
    apart = [g.lone(t) for t in (C, A, T)]
    phases = [(apart, between), ([g.join([(C, A)], "Z"), g.lone(T)], r), (apart, between),
              ([g.lone(C), g.join([(A, T)], "X")], r), (apart, between)]  # fmt: skip
    # Z_T reads the ancilla's Z too: the frame correction the protocol applies to T
    obs = [[(C, "Z")], [(T, "Z"), (A, "Z")]] if basis == "Z" else [[(C, "X"), (T, "X")], [(T, "X")]]

    return _run(
        g, {C: basis, A: "X", T: basis}, phases, {C: basis, A: "Z", T: basis}, obs, flips=_flips((C, T), state, basis)
    )


def concat(distance: int = 2, rounds: int | None = None, basis: str | None = None):
    """
    Build a distance-2 surface code whose four qubits are `distance` x `distance` patches in a 2 x 2 grid, with
    lattice surgery measuring its checks. Each outer round measures XX on each column pair, then ZZZZ, and the
    observable is Z of the left pair in "Z" or X of the top pair in "X".

    **Parameters**

    - `distance` (int, default 2): the patch distance, at least 2.
    - `rounds` (int or None, default None): the number of outer rounds, at least 1. None gives `distance`
      rounds.
    - `basis` (str or None, default None): "X" or "Z". None gives both.

    **Returns**

    `Both` of `Circuit` when `basis` is None, else one `Circuit`.

    **Raises**

    - `ValueError`: `rounds` is below 1, `basis` is another letter, or `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes.surgery import concat

    print(concat(2, rounds=1))
    ```
    """
    if basis is None:
        return Both({b: concat(distance, rounds, b) for b in ("X", "Z")})

    Check.one_of(basis, "basis", ("X", "Z"))
    g = _Grid(distance)
    rounds = distance if rounds is None else rounds
    TL, TR, BL, BR = (0, 0), (0, 1), (1, 0), (1, 1)
    xx = [g.join([(TL, BL)], "X"), g.join([(TR, BR)], "X")]
    zz = [g.join([(TL, TR), (BL, BR)], "Z", cross=[TL])]
    tiles = dict.fromkeys((TL, TR, BL, BR), basis)
    obs = [[(TL, "Z"), (BL, "Z")]] if basis == "Z" else [[(TL, "X"), (TR, "X")]]

    return _run(g, tiles, [(xx, g.d), (zz, g.d)] * int(Check.at_least(rounds, "rounds", 1)), tiles, obs, joint="det")


def chain(distance: int, steps, prep, rounds: int | None = None, basis: str | None = None, *, between: int = 1):
    """
    Build lattice-surgery merges between patches in turn and then read every patch out, with ("ZZ", a, b) setting
    patch b right of patch a and ("XX", a, b) under it. Merges of one step that share a patch join into one region,
    and each observable is a product of patch logicals that the run fixes, fewest patches first.

    **Parameters**

    - `distance` (int): the patch distance, at least 2.
    - `steps` (list): the steps in turn. A step is one merge or a list of merges: ("ZZ", a, b) or ("XX", a, b), on
      patch numbers a and b.
    - `prep` (str): the letter each patch starts in: "X" or "Z" for every patch, or one letter per patch, as "XZ".
    - `rounds` (int or None, default None): the rounds of each step. None gives `distance` rounds.
    - `basis` (str or None, default None): the readout letters, as `prep` takes them. None gives "X" and "Z" both.
    - `between` (int, default 1): the rounds apart, before, between and after the steps.

    **Returns**

    `Both` of `Circuit` when `basis` is None, else one `Circuit`.

    **Raises**

    - `ValueError`: a merge is not "ZZ" or "XX" on two patches, two merges set patches apart or on one tile, or a
      step joins a patch by both letters.
    - `ValueError`: `prep` or `basis` has another letter or the wrong length, `basis` reads no product the run
      fixes, `distance` is below 2, or `rounds` or `between` is below 0.

    **Example**

    ```python run
    from qliff.codes.surgery import chain

    ghz = [("ZZ", 0, 1), ("ZZ", 1, 2), ("ZZ", 2, 3)]
    print(chain(3, [ghz], "X"))
    ```
    """
    if basis is None:
        return Both({b: chain(distance, steps, prep, rounds, b, between=between) for b in ("X", "Z")})

    steps = [[m] if m and isinstance(m[0], str) else list(m) for m in steps]
    for m in (m for s in steps for m in s):
        Check.one_of(m[0], "steps merge", ("ZZ", "XX"), "Use ('ZZ', a, b) or ('XX', a, b).")
        Check.count(m[1:], 2, f"{m[0]} patches", "Write ('ZZ', a, b) or ('XX', a, b) on two patches.")
    steps = [[(m[0], *(int(Check.at_least(v, "patch", 0)) for v in m[1:])) for m in s] for s in steps]
    k = max([len(prep) if isinstance(prep, str) else 0] + [v + 1 for s in steps for m in s for v in m[1:]])
    prep, read = _letters(prep, k, "prep"), _letters(basis, k, "basis")

    # patches are placed in merge order: a `tiles=` argument would let groups placed apart merge later
    at = {}
    for name, a, b in (m for s in steps for m in s):
        di, dj = (0, 1) if name == "ZZ" else (1, 0)
        if a not in at and b not in at:
            at[a] = (0, 1 + max((j for _i, j in at.values()), default=-1))
        if a not in at:
            at[a] = (at[b][0] - di, at[b][1] - dj)
        at.setdefault(b, (at[a][0] + di, at[a][1] + dj))
        if (at[b][0] - at[a][0], at[b][1] - at[a][1]) != (di, dj):
            Check.fail(f"steps merge {(name, a, b)}", "put patch b right of patch a for ZZ or under it for XX, as the merges before placed them", f"patch {a} at {at[a]}, patch {b} at {at[b]}", "Merge each patch with its neighbors only.")  # fmt: skip
    for p in range(k):
        at.setdefault(p, (0, 1 + max((j for _i, j in at.values()), default=-1)))
    if len(set(at.values())) < len(at):
        Check.fail("steps", "set each patch on a tile of its own", at, "Merge each patch with its neighbors only.")
    i0, j0 = min(i for i, _j in at.values()), min(j for _i, j in at.values())
    at = {p: (i - i0, j - j0) for p, (i, j) in at.items()}

    g = _Grid(distance)
    r = distance if rounds is None else rounds
    apart = [g.lone(at[p]) for p in range(k)]
    phases = [(apart, between)]
    for s in steps:
        regions = []
        for name, a, b in s:
            hit = [x for x in regions if {a, b} & x[0]]
            if any(x[2] != name[0] for x in hit):
                Check.fail("steps", "join a patch by one letter in a step", s, "Put its ZZ and XX merges in two steps.")
            regions = [x for x in regions if not {a, b} & x[0]]
            regions.append(({a, b}.union(*(x[0] for x in hit)), [(a, b), *(q for x in hit for q in x[1])], name[0]))
        joined = set().union(*(x[0] for x in regions))
        merged = [g.join([(at[a], at[b]) for a, b in pairs], letter) for _ps, pairs, letter in regions]
        phases += [(merged + [g.lone(at[p]) for p in range(k) if p not in joined], r), (apart, between)]

    tiles = {at[p]: prep[p] for p in range(k)}

    return _run(g, tiles, phases, {at[p]: read[p] for p in range(k)}, None, joint="det")


def _letters(letters, k: int, name: str) -> str:
    letters = letters * k if letters in ("X", "Z") else letters
    if not isinstance(letters, str) or len(letters) != k or set(letters) - set("XZ"):
        Check.fail(name, f"be 'X' or 'Z', or one of them per patch ({k})", letters, f"Pass {name}='Z'.")

    return letters


def _flips(tiles, state: str, basis: str) -> list:
    if len(state) != len(tiles) or set(state) - {"0", "1"}:
        Check.fail("state", f"be {len(tiles)} bits, one per input patch", state, f"Pass state=\"{'0' * len(tiles)}\".")

    return [(t, _OTHER[basis]) for t, s in zip(tiles, state) if s == "1"]


class _Grid:
    # tile (i, j): data rows i(d+1) .. i(d+1)+d-1 and columns j(d+1) .., then a gap row and column
    def __init__(self, d: int):
        self.d = int(Check.at_least(d, "distance", 2))

    def tile(self, t) -> list:
        (i, j), d = t, self.d

        return [(i * (d + 1) + a, j * (d + 1) + b) for a in range(d) for b in range(d)]

    def logical(self, t, letter: str) -> list:
        (i, j), d = t, self.d
        r, c = i * (d + 1), j * (d + 1)

        return [(r, c + b) for b in range(d)] if letter == "X" else [(r + a, c) for a in range(d)]

    def join(self, pairs, letter: str, cross=()) -> tuple:
        """
        A merged region: the tiles of `pairs`, the gap line between each pair and the gap crossings at the
        bottom-right corners of the tiles in `cross`. `letter` is that of its joint outcome.
        """
        d, gap = self.d, set()
        for t, u in pairs:
            (i, j), (k, l) = sorted((t, u))
            if (k - i, l - j) == (0, 1):
                gap |= {(i * (d + 1) + a, j * (d + 1) + d) for a in range(d)}
            elif (k - i, l - j) == (1, 0):
                gap |= {(i * (d + 1) + d, j * (d + 1) + b) for b in range(d)}
            else:
                Check.fail(
                    f"join {t}, {u}",
                    "join neighboring tiles (one apart in a row or a column)",
                    (t, u),
                    "Join tiles one apart.",
                )
        gap |= {(i * (d + 1) + d, j * (d + 1) + d) for i, j in cross}

        return tuple(sorted({t for p in pairs for t in p})), frozenset(gap), letter

    @staticmethod
    def lone(t) -> tuple:
        return (t,), frozenset(), None


def _cells(sites: set, letter) -> dict:
    """
    The rotated surface code's checks on a region as cell: (letter, slots), cell (r, c) having corners (r, c) .. (r + 1,
    c + 1), Z where r + c is even, with corner k touched at step k as in `surface`. It keeps whole cells, sides (a Z
    pair along a row or an X pair down a column), and three-corner cells in the joint's letter, where a junction meets a
    notch.
    """
    out = {}
    for r, c in sorted({(r - a, c - b) for r, c in sites for a in (0, 1) for b in (0, 1)}):
        kind = "Z" if (r + c) % 2 == 0 else "X"
        corners = (
            [(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)]
            if kind == "Z"
            else [(r, c), (r + 1, c), (r, c + 1), (r + 1, c + 1)]
        )
        slots = [(k, s) for k, s in enumerate(corners) if s in sites]
        if len(slots) == 2:
            (r0, c0), (r1, c1) = slots[0][1], slots[1][1]
            keep = (r0 == r1 and kind == "Z") or (c0 == c1 and kind == "X")
        else:
            keep = len(slots) == 4 or (len(slots) == 3 and kind == letter)
        if keep:
            out[(r, c)] = (kind, slots)

    return out


def _flow(P: dict, Q: dict, fresh: dict, meas: dict) -> list | None:
    """
    The records besides the checks' own that make check P (last round, {} for none) and Q (this round) one detector
    across what happened between: qubits read out (meas: site -> (letter, record)) and readied (fresh: site -> letter).
    Returns None when they make no detector.
    """
    out = []
    for s in P.keys() | Q.keys():
        p, q = P.get(s), Q.get(s)
        if s in meas or s in fresh:
            if s in meas:
                letter, rec = meas[s]
                if p is not None:
                    if p != letter:
                        return None

                    out.append(rec)
            elif p is not None:

                return None

            if q is not None and fresh.get(s) != q:
                return None
        elif p != q:
            return None

    return out


def _run(g: _Grid, prep: dict, phases: list, read: dict, obs: list, joint: str | None = None, flips=()):
    """
    Ready the tiles in `prep` {tile: letter}, flip inputs by `flips`, run each phase (regions, rounds) in turn, each
    join's gap readied in the other letter and read out when it ends, then read every qubit. The observables are the
    products of tile logicals `obs` (None: a basis of those the run fixes), and a merge's joint outcome, when fixed, is
    an observable after those (`joint` "obs") or a detector ("det").
    """
    from ..circuit import Circuit

    own = {cell for t in prep for cell in _cells(set(g.tile(t)), None)}
    plans = []
    for regions, rounds in phases:
        if int(Check.at_least(rounds, "rounds", 0, "Pass rounds and between as 0 or more.")) == 0:
            continue
        checks, seams, live = {}, [], {}
        for tiles, gap, letter in regions:
            got = _cells(gap.union(*(g.tile(t) for t in tiles)), letter)
            if checks.keys() & got.keys():
                Check.fail("regions", "not share a check", regions)
            checks.update(got)
            if letter:
                seams.append([cell for cell, (kind, _s) in got.items() if cell not in own and kind == letter])
                live.update(dict.fromkeys(gap, _OTHER[letter]))
        plans.append((dict(sorted(checks.items())), seams, live, int(rounds)))

    sites = sorted(set().union(*(g.tile(t) for t in prep), *(p[2] for p in plans)))
    q = {s: i for i, s in enumerate(sites)}
    n = len(sites)
    anc = {cell: n + i for i, cell in enumerate(sorted(set().union(*(p[0] for p in plans))))}
    tab = _Tableau(n)

    def bits(p: dict) -> int:
        return sum(1 << (q[s] if letter == "X" else n + q[s]) for s, letter in p.items())

    c = Circuit()
    fresh, meas, last, live, joints = {}, {}, {}, {}, {}

    def ready(qs: dict) -> None:
        if qs:
            c.append("R", [q[s] for s in qs])
            xs = [q[s] for s, letter in qs.items() if letter == "X"]
            if xs:
                c.append("H", xs)
        for s, letter in qs.items():
            tab.ready(q[s], letter)
            fresh[s] = letter

    def read_out(qs: dict) -> None:
        xs = [q[s] for s, letter in qs.items() if letter == "X"]
        if xs:
            c.append("H", xs)
        rec = c.num_measurements
        if qs:
            c.append("M", [q[s] for s in qs])
        for k, (s, letter) in enumerate(qs.items()):
            meas[s] = (letter, rec + k)
            tab.measure(bits({s: letter}), 1 << (rec + k))

    ready({s: letter for t, letter in prep.items() for s in g.tile(t)})
    for t, letter in flips:
        c.append(letter, [q[s] for s in g.logical(t, letter)])
    nj = len(obs or ())
    for checks, seams, now_live, rounds in plans:
        read_out({s: letter for s, letter in live.items() if now_live.get(s) != letter})
        if c.instructions:
            c.tick()
        ready({s: letter for s, letter in now_live.items() if live.get(s) != letter})
        live = now_live
        new = [anc[cell] for cell in checks if cell not in last]
        if new:
            c.append("R", new)
        order = [anc[cell] for cell in checks]
        for t in range(rounds):
            c.append("H", order)
            for step in range(4):
                for kind, gate in (("X", "CX"), ("Z", "CZ")):
                    pairs = [
                        x
                        for cell, (k, slots) in checks.items()
                        if k == kind
                        for st, s in slots
                        if st == step
                        for x in (anc[cell], q[s])
                    ]
                    if pairs:
                        c.append(gate, pairs)
            c.append("H", order)
            c.tick()
            rec = c.num_measurements
            c.append("MR", order)
            now, odd = {}, []
            for k, (cell, (kind, slots)) in enumerate(checks.items()):
                P = {s: kind for _st, s in slots}
                before = last.get(cell)
                extra = _flow(before[0] if before else {}, P, fresh, meas)
                if extra is not None:
                    c.detector(rec + k, *([before[1]] if before else []), *extra)
                    tab.fix(bits(P), 1 << (rec + k))
                else:
                    odd.append((cell, P, rec + k))
                now[cell] = (P, rec + k)
            seam = set()
            for cells in seams if t == 0 else ():
                seam.update(cells)
                J, RJ = {}, 0
                for cell in cells:
                    J.update({s: letter for s, letter in now[cell][0].items() if J.pop(s, None) is None})
                    RJ ^= 1 << now[cell][1]
                S = tab.value(bits(J))
                if S is not None and joint == "obs":
                    c.observable(nj, *_ones(RJ ^ S))
                    nj += 1
                elif S is not None and joint == "det":
                    c.detector(*_ones(RJ ^ S))
                    joints[bits(J)] = J
            for cell, P, r in odd:
                if not tab.measure(bits(P), 1 << r):
                    if cell not in seam:
                        c.detector(r, *_ones(tab.value(bits(P))))
                    tab.fix(bits(P), 1 << r)
            last, fresh, meas = now, {}, {}

    c.tick()
    final = {s: letter for t, letter in read.items() for s in g.tile(t)} | live
    read_out(dict(live))  # the gaps first: a logical that crosses one is fixed only with their reads
    if obs is None:
        # all 2^k products of the read logicals: fine to about 12 patches, a GF(2) kernel past that
        obs, span, reads = [], {}, list(read.items())
        for size in range(1, len(reads) + 1):
            for group in combinations(range(len(reads)), size):
                m = sum(1 << i for i in group)
                while m and (m.bit_length() - 1) in span:
                    m ^= span[m.bit_length() - 1]
                if m and tab.value(bits({s: reads[i][1] for i in group for s in g.logical(*reads[i])})) is not None:
                    span[m.bit_length() - 1] = m
                    obs.append([reads[i] for i in group])
        if not obs:
            Check.fail("basis", "read at least one product of patch logicals that the run fixes", "".join(read.values()), f"Pass one readout letter per patch, as basis={''.join(prep.values())!r}.")  # fmt: skip
    held = []
    for i, group in enumerate(obs):
        P = {s: letter for t, letter in group for s in g.logical(t, letter)}
        S = tab.value(bits(P))
        if S is None:
            Check.fail(f"observable {i}", "be a logical the run keeps (fixed by the preparation and the merges)", group)
        held.append((i, P, S))
    held += [(None, J, tab.value(b)) for b, J in joints.items() if all(final[s] == letter for s, letter in J.items())]
    read_out({s: letter for s, letter in final.items() if s not in live})
    for i, P, S in held:
        if S is None:
            continue
        for s in P:
            S ^= 1 << meas[s][1]
        c.observable(i, *_ones(S)) if i is not None else c.detector(*_ones(S))
    for _cell, (P, r) in last.items():
        extra = _flow(P, {}, {}, meas)
        if extra is not None:
            c.detector(r, *extra)

    return c


def _ones(mask: int) -> list[int]:
    out, k = [], 0
    while mask:
        if mask & 1:
            out.append(k)
        mask >>= 1
        k += 1

    return out


class _Tableau:
    """
    The data qubits' stabilizer group without signs, each generator with the records whose parity is its value and
    the hidden coins of resets that left it random: what a logical or a joint outcome is worth in records at any
    point. Paulis are ints, X bits 0..n-1, Z bits n..2n-1.
    """

    def __init__(self, n: int):
        self.n, self.low = n, (1 << n) - 1
        self.rows = [1 << (n + i) for i in range(n)]
        self.recs, self.coins = [0] * n, [0] * n
        self.at = {b: i for i, b in enumerate(self.rows)}
        self.coin = 0

    def _put(self, i: int, row: int, rec: int, coin: int) -> None:
        if self.at.get(self.rows[i]) == i:
            del self.at[self.rows[i]]
        self.rows[i], self.recs[i], self.coins[i] = row, rec, coin
        self.at[row] = i

    def _mul(self, i: int, k: int) -> None:
        self._put(i, self.rows[i] ^ self.rows[k], self.recs[i] ^ self.recs[k], self.coins[i] ^ self.coins[k])

    def measure(self, p: int, rec: int, coin: int = 0) -> bool:
        """
        Measure Pauli p with outcome the records `rec`, and return whether it was random (else nothing changes).
        """
        n, low = self.n, self.low
        hit = [
            i for i, row in enumerate(self.rows) if bin((row & low & (p >> n)) ^ ((row >> n) & p & low)).count("1") & 1
        ]
        if not hit:
            return False

        for i in hit[1:]:
            self._mul(i, hit[0])
        self._put(hit[0], p, rec, coin)

        return True

    def _solve(self, p: int) -> list | None:
        if p in self.at:
            return [self.at[p]]

        piv: dict = {}
        for i, b in enumerate(self.rows):
            mix = 1 << i
            while b:
                t = b.bit_length() - 1
                if t not in piv:
                    piv[t] = (b, mix)
                    break
                b, mix = b ^ piv[t][0], mix ^ piv[t][1]
        mix = 0
        while p:
            t = p.bit_length() - 1
            if t not in piv:
                return None

            p, mix = p ^ piv[t][0], mix ^ piv[t][1]

        return _ones(mix)

    def _sum(self, rows: list) -> tuple:
        rec = coin = 0
        for i in rows:
            rec, coin = rec ^ self.recs[i], coin ^ self.coins[i]

        return rec, coin

    def value(self, p: int) -> int | None:
        """
        The records whose parity is Pauli p's value now, or None when it is random.
        """
        rows = self._solve(p)
        if rows is None:
            return None

        rec, coin = self._sum(rows)

        return None if coin else rec

    def fix(self, p: int, rec: int) -> None:
        """
        Pauli p, fixed already, read `rec`: a row of its product becomes p with that record, so later values use it.
        """
        rows = self._solve(p)
        self._put(rows[-1], p, rec, 0)

    def ready(self, qubit: int, letter: str) -> None:
        """
        Reset `qubit` into the +1 eigenstate of `letter`: what other rows held of it goes with a coin.
        """
        n = self.n
        p = 1 << (qubit if letter == "X" else n + qubit)
        self.coin += 1
        if not self.measure(p, 0, 1 << self.coin):
            rows = self._solve(p)
            self._put(rows[-1], p, *self._sum(rows))
        k, touch = self.at[p], (1 << qubit) | (1 << (n + qubit))
        for i, row in enumerate(self.rows):
            if i != k and row & touch:
                self._mul(i, k)
        self.recs[k] = self.coins[k] = 0
