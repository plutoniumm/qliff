"""
The memory circuit, the logicals and the deformations behind `Code`, in both bases and
with no noise.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import chain
from types import SimpleNamespace

import numpy as np

from .. import _abi
from .._util import Check, intp
from ..both import Both
from ..pauli import PauliString
from ._algebra import (
    _ints,
    _new,
    _nullspace,
    _pack,
    _products,
    _rank,
    _reduce_weight,
    _sym_commute,
    _sym_form,
    _sym_to_corners,
    _sym_vec,
    _table,
)

# letters as the symplectic bits x | z << 1
_CODE = dict(zip("XZY", (1, 2, 3)))

# images of X, Y, Z, signs dropped: detectors and observables compare with their noiseless parity
CLIFFORDS = {
    "I": "XYZ",
    "H": "ZYX",
    "S": "YXZ",
    "H_YZ": "XZY",
    "SH": "ZXY",
    "HS": "YZX",
}


def _ops(n: int, ops, label: str) -> list[int] | None:
    if ops is None:
        return None

    out = []
    for i, op in enumerate(ops):
        if isinstance(op, PauliString):
            op = [(q, "IXZY"[x | z << 1]) for q, (x, z) in enumerate(zip(op.x, op.z)) if x or z]
        op = [(int(q), p) for q, p in op]
        Check.qubits([q for q, _p in op], n, f"{label}[{i}] qubit", f"Use data qubits from 0 to {n - 1}.")
        for _q, p in op:
            Check.one_of(
                p,
                f"{label}[{i}] letter",
                ("X", "Y", "Z"),
                "Write each corner as (qubit, 'X'), (qubit, 'Y') or (qubit, 'Z').",
            )
        out.append(_sym_vec(op, n))

    return out


def _pool(n: int, code, checks: np.ndarray, forms: np.ndarray, stabs: np.ndarray) -> list[int]:
    # centraliser modulo the checks' span, pure Z then pure X first so a CSS code gets pure pairs
    m, w, bits = len(checks), 2 * n, _abi.unpack(checks, 2 * n)

    def pure(part: int, at: int) -> np.ndarray:
        null = _abi.unpack(_nullspace(_pack(bits[:, part : part + n]), n), n)
        out = np.zeros((len(null), w), dtype=np.uint8)
        out[:, at : at + n] = null

        return _pack(out)

    zs, xs = pure(0, n), pure(n, 0)
    new = _new(np.vstack([checks, xs]), w)
    rank, xs = int(new[:m].sum()), xs[new[m:]]
    new = _new(np.vstack([checks, zs, xs]), w)[m:]
    pool = np.vstack([zs[new[: len(zs)]], xs[new[len(zs) :]]])
    every = {sup[0] for sup in code.detect if len(sup) == 1} == set(range(m))
    if len(pool) < w - rank - (rank if every else _rank(stabs, w)):
        null = _nullspace(forms, w)
        pool = np.vstack([pool, null[_new(np.vstack([checks, pool, null]), w)[m + len(pool) :]]])

    return _ints(pool)


def _symplectic(pool: list[int], n: int) -> tuple[list[int], list[int]]:
    pool, xs, zs = list(pool), [], []
    while pool:
        z = pool.pop(0)
        x = pool.pop(next(j for j, q in enumerate(pool) if not _sym_commute(q, z, n)))
        pool = [q ^ (0 if _sym_commute(q, x, n) else z) ^ (0 if _sym_commute(q, z, n) else x) for q in pool]
        xs.append(x)
        zs.append(z)

    return xs, zs


def _partners(fixed: list[int], pool: list[int], n: int) -> list[int]:
    rows: list[tuple[int, int]] = []
    for p in pool:
        row = sum((not _sym_commute(p, f, n)) << j for j, f in enumerate(fixed))
        for r, v in rows:
            if row & r & -r:
                row, p = row ^ r, p ^ v
        if row:
            low = row & -row
            rows = [(r ^ row, v ^ p) if r & low else (r, v) for r, v in rows]
            rows.append((row, p))
    if len(rows) < len(fixed):
        Check.fail("logical_x or logical_z", "be independent logical operators of the code", [_sym_to_corners(f, n) for f in fixed],
                   "Drop a logical that is a product of the checks and the other logicals.")  # fmt: skip

    out = [v for _r, v in sorted(rows)]
    for i in range(len(out)):
        for j in range(i):
            if not _sym_commute(out[i], out[j], n):
                out[i] ^= fixed[j]

    return out


def pairs(code) -> tuple[list, list]:
    """
    (X logicals, Z logicals) as corner lists: given, or derived (pure X / pure Z where
    the code allows, weight-reduced by the detector Paulis). X[i] anticommutes with
    Z[i] and commutes with every other logical and every check.
    """
    n = code.num_qubits
    checks, forms = _check_bits(code), _check_bits(
        code, swap=True
    )  # v commutes with check j iff v & forms[j] has even weight
    xs, zs = (_ops(n, ops, label) for ops, label in zip(code._logical, ("logical_x", "logical_z")))
    if xs is None or zs is None:
        d, drow, dq, dl = code._plan.dets
        stabs = _pack_corners(d, n, drow, dq, dl)
        pool = _pool(n, code, checks, forms, stabs)
        reduce = lambda ops: _ints(_reduce_weight(_table(ops, 2 * n), stabs, 2 * n))  # noqa: E731
        if xs is None and zs is None:
            xs, zs = map(reduce, _symplectic(pool, n))
        elif xs is None:
            xs = reduce(_partners(zs, pool, n))
        else:
            zs = reduce(_partners(xs, pool, n))

    if len(xs) != len(zs):
        Check.fail(
            "logical_x",
            f"have one entry per logical_z entry ({len(zs)})",
            len(xs),
            "Pass as many logical_x as logical_z, or None for either.",
        )
    k = len(xs)
    m = len(forms)
    got = _products(
        _table(xs + zs, 2 * n), np.vstack([forms, _table([_sym_form(v, n) for v in xs + zs], 2 * n)]), 2 * n
    )
    want = np.zeros_like(got)
    want[:k, m + k :] = want[k:, m : m + k] = np.eye(k, dtype=got.dtype)
    if np.array_equal(got, want):
        corners = _corner_lists(xs + zs, n)

        return corners[:k], corners[k:]

    forms = _ints(forms)
    for label, ops in (("logical_x", xs), ("logical_z", zs)):
        for i, v in enumerate(ops):
            bad = next((j for j, f in enumerate(forms) if (v & f).bit_count() & 1), None)
            if bad is not None:
                Check.fail(f"{label}[{i}]", f"commute with every check, checks[{bad}] included", _sym_to_corners(v, n),
                           f"Pass {label}=None to derive the logicals.")  # fmt: skip
            for j in range(i):
                if not _sym_commute(v, ops[j], n):
                    Check.fail(
                        f"{label}[{i}]",
                        f"commute with {label}[{j}]",
                        _sym_to_corners(v, n),
                        f"Pass {label}=None to derive the logicals.",
                    )
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            if _sym_commute(x, z, n) == (i == j):
                Check.fail(f"logical_x[{i}]", f"{'anti' * (i == j)}commute with logical_z[{j}]", _sym_to_corners(x, n),
                           "Order the logicals so logical_x[i] anticommutes with logical_z[i] alone.")  # fmt: skip

    return _corner_lists(xs, n), _corner_lists(zs, n)


def _corner_lists(vs: list[int], n: int) -> list[list[tuple[int, str]]]:
    bits = _abi.unpack(_table(vs, 2 * n), 2 * n)
    letter = bits[:, :n] | bits[:, n:] << 1
    row, q = np.nonzero(letter)
    corners = list(zip(q.tolist(), ["IXZY"[v] for v in letter[row, q].tolist()]))
    cut = [0, *np.cumsum(np.bincount(intp(row), minlength=len(vs))).tolist()]

    return [corners[a:b] for a, b in zip(cut, cut[1:])]


def logical(code) -> SimpleNamespace:
    """
    `SimpleNamespace(X=[PauliString, ...], Z=[...])`, one pair per logical qubit.
    """
    xs, zs = code._pairs
    paulis = lambda ops: [PauliString.from_sparse(code.num_qubits, dict(op)) for op in ops]  # noqa: E731

    return SimpleNamespace(X=paulis(xs), Z=paulis(zs))


def deform(code, what, on):
    """
    `code` with a one-qubit Clifford on some data qubits, pushed through every check
    corner and logical. `what` a name of CLIFFORDS (on `on`: "all", "odd", "even" by
    `code.parity`, or qubits) or a {qubit: name} dict.
    """
    from .base import Code

    if isinstance(what, dict):
        names = {int(q): name for q, name in what.items()}
    else:
        if on is None or isinstance(on, str):
            Check.one_of(on or "all", "on", ("all", "odd", "even"), "Pass on='all', or a list of data qubits.")
            side = {"odd": 1, "even": 0}.get(on)
            on = [q for q in range(code.num_qubits) if side is None or code.parity[q] == side]
        names = dict.fromkeys((int(q) for q in on), what)
    Check.qubits(names, code.num_qubits, "code.deform(...) qubit", f"Use data qubits from 0 to {code.num_qubits - 1}.")
    for name in names.values():
        Check.one_of(name, "code.deform(what)", CLIFFORDS, "Use a Clifford name, as code.deform('H').")

    image = {q: dict(zip("XYZ", CLIFFORDS[name])) for q, name in names.items()}
    push = lambda op: [(q, image[q][p] if q in image else p) for q, p in op]  # noqa: E731
    xs, zs = code._pairs

    out = Code(code.num_qubits, [push(check) for check in code.checks], detect=code.detect, logical_x=[push(op) for op in xs],
               logical_z=[push(op) for op in zs], coords=code.coords, order=code.order, parity=code.parity,
               slots=code.slots, name=code.name)  # fmt: skip
    old = images(code)
    out._images = ["".join(image[q][p] for p in old[q]) if q in image else old[q] for q in range(code.num_qubits)]

    return out


def images(code) -> list[str]:
    """
    Per data qubit, the images of X, Y, Z under the deformations applied so far ("XYZ": none).
    """
    return getattr(code, "_images", None) or ["XYZ"] * code.num_qubits


def _put(body: list, name: str, targets) -> None:
    if not targets:
        return

    if body and body[-1][0] == name:
        body[-1][1].extend(targets)
    else:
        body.append((name, list(targets)))


def _sort(*keys: np.ndarray) -> np.ndarray:
    o = np.arange(len(keys[0]))
    for k in keys:
        k = k[o]
        o = o[np.argsort(k.astype(np.uint16) if k.max(initial=0) < 1 << 16 else k, kind="stable")]

    return o


def _even(keys: np.ndarray) -> bool:
    keys = np.sort(keys.astype(np.uint32) if keys.max(initial=0) < 1 << 32 else keys)

    return len(keys) % 2 == 0 and np.array_equal(keys[::2], keys[1::2])


def _meet(qa: np.ndarray, qb: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    by = _sort(qb)
    deg = np.bincount(intp(qb), minlength=n)
    start = (np.cumsum(deg) - deg)[qa]
    deg = deg[qa]

    return (
        np.repeat(np.arange(len(qa)), intp(deg)),
        by[np.repeat(start - np.cumsum(deg) + deg, intp(deg)) + np.arange(deg.sum())],
    )


def _runs(v: np.ndarray) -> list[int]:
    return [0, *(np.flatnonzero(v[1:] != v[:-1]) + 1).tolist(), len(v)]


def _parallel(meet: tuple, slots: np.ndarray, m: int) -> bool:
    """
    Whether measuring the checks slot by slot measures what measuring them in `order` does. Two controlled Paulis with
    different letters from different ancillas onto one qubit commute up to a CZ between the ancillas, so this holds
    exactly when each pair of checks swaps its order on an even number of the qubits where their letters differ.
    """
    i, j, a, b = meet
    first = (slots[i] < slots[j]) | ((slots[i] == slots[j]) & (a < b))
    hit = first & (b < a)

    return _even(b[hit] * m + a[hit])


def _layers(meet: tuple, order: np.ndarray) -> list[np.ndarray]:
    _i, _j, a, b = meet
    hit = b < a
    a, b = a[hit], b[hit]
    m = len(order)
    before = b[_sort(a)].tolist()
    ptr = [0, *np.cumsum(np.bincount(intp(a), minlength=m)).tolist()]
    colour = [0] * m
    for i in np.flatnonzero(np.diff(ptr)).tolist():
        used = set(map(colour.__getitem__, before[ptr[i] : ptr[i + 1]]))
        k = 0
        while k in used:
            k += 1
        colour[i] = k
    colour = np.array(colour)

    return [order[colour == k] for k in range(colour.max(initial=-1) + 1)]


def _steps(body: list, n: int, c, slots: np.ndarray, block: np.ndarray) -> None:
    # a corner is a controlled Pauli from ancilla n + i onto its qubit, with Y as CX conjugated by S
    at = _rows_at(c.ptr, block)
    at = at[_sort(slots[at])]
    s, q, p = slots[at], c.qubit[at], c.letter[at]
    o = _sort(s * n + q)
    twice = set(s[o][1:][(s[o][1:] == s[o][:-1]) & (q[o][1:] == q[o][:-1])].tolist())
    pairs = np.empty((len(at), 2), dtype=np.int64)
    pairs[:, 0], pairs[:, 1] = n + c.row[at], q
    cuts = _runs(s)
    first = s[cuts[:-1]].tolist()
    free = pairs[_sort(s * 2 + (p == 2))].ravel().tolist() if twice != set(first) else []
    seq = pairs.ravel().tolist() if twice else []
    cx = np.add.reduceat(p != 2, intp(cuts[:-1])).tolist() if len(at) else []
    y = (p == 3).tolist() if (p == 3).any() else None
    runs = _runs(s * 2 + (p == 2)) if twice else []
    for lo, hi, k, slot in zip(cuts, cuts[1:], cx, first):
        if slot not in twice:
            ys = q[lo:hi][p[lo:hi] == 3].tolist() if y else []
            _put(body, "S_DAG", ys)
            _put(body, "CX", free[2 * lo : 2 * (lo + k)])
            _put(body, "CZ", free[2 * (lo + k) : 2 * hi])
            _put(body, "S", ys)
        elif not y or not any(y[lo:hi]):
            for u, v in zip(runs, runs[1:]):
                if lo <= u < hi:
                    _put(body, "CZ" if p[u] == 2 else "CX", seq[2 * u : 2 * v])
        else:
            for i in range(lo, hi):
                if y[i]:
                    _put(body, "S_DAG", seq[2 * i + 1 : 2 * i + 2])
                _put(body, "CZ" if p[i] == 2 else "CX", seq[2 * i : 2 * i + 2])
                if y[i]:
                    _put(body, "S", seq[2 * i + 1 : 2 * i + 2])


def _rows_at(ptr: np.ndarray, rows) -> np.ndarray:
    lens = np.diff(ptr)[rows]
    ends = np.cumsum(lens)

    return np.repeat(ptr[:-1][rows] - ends + lens, intp(lens)) + np.arange(ends[-1] if len(ends) else 0)


def plan(code):
    """
    What every memory circuit of `code` shares: the Pauli of each detector (its detect
    entry's product of checks, which must commute with every check) as corners and
    sparse, its qubits, which positions of a round it reads, its (x, y), one round's
    gates before the measurements, and the measurement order.
    """
    from ..circuit import csr

    lens, qubit, letter = code._corners
    n, m = code.num_qubits, len(lens)
    order = list(range(m)) if code.order is None else code.order
    ptr = np.zeros(m + 1, dtype=np.int64)
    np.cumsum(lens, out=ptr[1:])
    c = SimpleNamespace(ptr=ptr, row=np.repeat(np.arange(m), intp(lens)), qubit=qubit, letter=letter)

    # each detector's Pauli: its checks' letters XORed per qubit, identities dropped, sorted by detector then qubit
    sup_ptr, sups = (np.arange(m + 1), np.arange(m)) if code._single else csr(code.detect)
    d = len(sups) if code._single else len(code.detect)
    at = _rows_at(ptr, sups)
    det = np.repeat(np.repeat(np.arange(d), intp(np.diff(sup_ptr))), intp(lens[sups]))
    o = _sort(qubit[at], det)
    key, dl = (det * n + qubit[at])[o], letter[at][o]
    single = len(sups) == d
    if not single:
        first = np.array(_runs(key)[:-1], dtype=np.intp)
        key, dl = key[first], np.bitwise_xor.reduceat(dl, intp(first)) if len(first) else dl[first]
        key, dl = key[dl != 0], dl[dl != 0]
    drow, dq = key // n, key % n
    count = np.bincount(intp(drow), minlength=d)
    if single:
        items = ([0, *np.cumsum(lens[sups]).tolist()], qubit[at].tolist(), letter[at].tolist())
    else:
        cut, cq, cl, cp, qs, ls = (
            np.cumsum(count).tolist(),
            qubit.tolist(),
            letter.tolist(),
            ptr.tolist(),
            dq.tolist(),
            dl.tolist(),
        )
        items = ([0], [], [])
        for k, sup in enumerate(code.detect):
            lo, hi = (cp[sup[0]], cp[sup[0] + 1]) if len(sup) == 1 else (cut[k] - count[k], cut[k])
            items[1].extend((cq if len(sup) == 1 else qs)[lo:hi])
            items[2].extend((cl if len(sup) == 1 else ls)[lo:hi])
            items[0].append(len(items[1]))

    i, j = _meet(qubit, qubit, n)
    differ = letter[i] != letter[j]
    i, j = i[differ], j[differ]
    if not (single and _even(c.row[i] * m + c.row[j])):
        di, dj = _meet(dq, qubit, n)
        key = (drow[di] * m + c.row[dj])[dl[di] != letter[dj]]
        if not _even(key):
            key, times = np.unique(key, return_counts=True)
            k, bad = divmod(int(key[times & 1 == 1][0]), m)
            Check.fail(f"checks[{bad}]", f"commute with detect[{k}], the product of checks {code.detect[k]}", code.checks[bad],
                       "List in detect only products of checks that commute with every check.")  # fmt: skip

    xy = None
    if code.coords is not None:
        try:
            cs = (
                np.fromiter(chain.from_iterable(code.coords), np.float64, 2 * m).reshape(m, 2)
                if set(map(len, code.coords)) == {2}
                else None
            )
        except (TypeError, ValueError):
            cs = None
        if cs is None:
            cs = np.array([(pt[0], pt[1]) for pt in code.coords], dtype=np.float64).reshape(-1, 2)
        xy = cs[sups] if single else np.array([cs[sup[0]] if len(sup) == 1 else [sum(cs[ck][a] for ck in sup) / len(sup) for a in (0, 1)]
                                               for sup in code.detect], dtype=np.float64).reshape(-1, 2)  # fmt: skip

    if code._slot_flat is not None:
        slots = code._slot_flat
    else:
        slots = (np.fromiter(chain.from_iterable(code.slots), np.int64, len(qubit)) if code.slots
                 else np.arange(len(qubit)) - np.repeat(ptr[:-1], intp(lens)))  # fmt: skip
    ordered = np.array(order, dtype=np.int64)
    pos = np.empty(m, dtype=np.int64)
    pos[ordered] = np.arange(m)
    meet = i, j, pos[c.row[i]], pos[c.row[j]]
    blocks = [ordered] if _parallel(meet, slots, m) else _layers(meet, ordered)
    anc = (n + ordered).tolist()
    body: list = [("H", anc)]
    for block in blocks:
        _steps(body, n, c, slots, block)
    body.append(("H", list(anc)))

    # per detector: its check positions named an odd number of times, ascending
    key = pos[sups]
    if not single:
        key, times = np.unique(np.repeat(np.arange(d) * m, intp(np.diff(sup_ptr))) + key, return_counts=True)
        key = key[times & 1 == 1]
    odds = (np.bincount(intp(key // m), minlength=d), key % m) if not single else (np.ones(d, dtype=np.int64), key)
    on = drow[_sort(dq)].tolist()
    cut = [0, *np.cumsum(np.bincount(intp(dq), minlength=n)).tolist()]

    return SimpleNamespace(items=items, xy=xy, body=body, order=order, odds=odds,
                           qubits=(count, dq), on=[on[i:j] for i, j in zip(cut, cut[1:])], dets=(d, drow, dq, dl))  # fmt: skip


def _pack_corners(
    rows: int, n: int, row: np.ndarray, qubit: np.ndarray, letter: np.ndarray, swap: bool = False
) -> np.ndarray:
    # sparse corners to packed symplectic rows, X part then Z part (Z first with `swap`: the forms)
    w = _abi.width(2 * n)
    x, z = (letter >> 1, letter & 1) if swap else (letter & 1, letter >> 1)
    bit = np.concatenate([qubit[x == 1], n + qubit[z == 1]])
    at = np.concatenate([row[x == 1], row[z == 1]]) * w + (bit >> 3)
    flat = np.bincount(intp(at), weights=(1 << (bit & 7)).astype(np.float64), minlength=rows * w)

    return flat.astype(np.uint8).reshape(rows, w)


def _check_bits(code, swap: bool = False) -> np.ndarray:
    lens, qubit, letter = code._corners

    return _pack_corners(len(lens), code.num_qubits, np.repeat(np.arange(len(lens)), intp(lens)), qubit, letter, swap)


def _frame(n: int, items: tuple, on: list, tracked) -> tuple[list[str], np.ndarray]:
    """
    The product basis the data are prepared and read out in: each qubit takes the letter of the tracked logicals on it,
    then of every detector Pauli that agrees with what is set on its qubits, from the logicals outwards. Returns the
    letter per data qubit and, per detector, whether it fits, so the preparation fixes it and the readout rebuilds it.
    """
    cut, qs, ls = items
    letter: list = [None] * n
    seeds = []
    for op in tracked:
        for q, p in op:
            p = _CODE[p]
            if letter[q] is None:
                letter[q] = p
                seeds.append(on[q])
            elif letter[q] != p:
                Check.fail("basis", "pick logicals that agree on every qubit they share", tracked,
                           "Give the Code logical_x and logical_z that never put two letters on one qubit.")  # fmt: skip
    # per detector: 0 unseen, 1 closed, 2 never fits (letters are only added, so a misfit stays one)
    state = [0] * (len(cut) - 1)

    def walk(queue: list) -> None:
        for ks in queue:
            for k in ks:
                if state[k]:
                    continue
                lo, hi = cut[k], cut[k + 1]
                for i in range(lo, hi):
                    have = letter[qs[i]]
                    if have is not None and have != ls[i]:
                        state[k] = 2
                        break
                else:
                    state[k] = 1
                    for i in range(lo, hi):
                        if letter[qs[i]] is None:
                            letter[qs[i]] = ls[i]
                            queue.append(on[qs[i]])

    walk(seeds)
    for k in range(len(state)):
        if not state[k]:
            walk([[k]])
    if None in letter:
        for q, p in zip(qs, ls):
            if letter[q] is None:
                letter[q] = p

    return ["ZXZY"[p or 0] for p in letter], np.array(state) == 1


def memory(code, rounds: int, basis: str | None, *, reset: bool):
    """
    The memory circuit: reset every qubit, prepare the data in the product basis of the tracked logicals, run `rounds`
    rounds of every check (check i on ancilla n + i), and read the data out in the same basis. Each detector Pauli is
    compared round to round, and also with the preparation and readout where they fix it, and the tracked logicals are
    the observables.
    """
    if basis is None:
        return Both(X=memory(code, rounds, "X", reset=reset), Z=memory(code, rounds, "Z", reset=reset))

    from ..circuit import Circuit, Tuples

    rounds = int(Check.at_least(rounds, "rounds", 1))
    xs, zs = code._pairs
    k = len(zs)
    if not k:
        Check.fail(
            repr(code),
            "encode at least one logical qubit for memory",
            0,
            "Use fewer independent checks than data qubits.",
        )
    if basis in ("X", "Z"):
        basis *= k
    if not isinstance(basis, str) or len(basis) != k or set(basis) - {"X", "Z"}:
        Check.fail(
            "basis",
            f"be 'X', 'Z', or one letter X or Z per logical qubit ({k})",
            basis,
            "Pass basis='X', or leave basis out for both.",
        )
    tracked = [(xs if b == "X" else zs)[i] for i, b in enumerate(basis)]
    p = code._plan
    letter, closed = _frame(code.num_qubits, p.items, p.on, tracked)

    n, m = code.num_qubits, len(p.order)
    one, mid, mid_xyt = _rounds(code, rounds, reset)
    c = Circuit()
    turn = [q for q in range(n) if letter[q] != "Z"]
    ys = [q for q in range(n) if letter[q] == "Y"]
    c.append("R", range(n + len(code._corners[0])))
    if turn:
        c.append("H", turn)
    if ys:
        c.append("S", ys)
    c.instructions += one * rounds
    c.num_measurements += m * rounds
    c.tick()
    if ys:
        c.append("S_DAG", ys)
    if turn:
        c.append("H", turn)
    data = c.num_measurements
    c.append("M", range(n))
    first = _take(*p.odds, closed)
    last = [(rounds - 1) * m] if reset or rounds == 1 else [(rounds - 2) * m, (rounds - 1) * m]
    end = _join(*[(first[0], first[1] + o) for o in last], _take(p.qubits[0], p.qubits[1] + data, closed))
    lens = np.concatenate([first[0], mid[0], end[0]])
    ptr = np.zeros(len(lens) + 1, dtype=np.int64)
    np.cumsum(lens, out=ptr[1:])
    c.detectors = Tuples(ptr, np.concatenate([first[1], mid[1], end[1]]))
    if p.xy is not None:
        ends = p.xy[closed]
        xyt = np.concatenate([_xyt(ends, [0]), mid_xyt, _xyt(ends, [rounds])])
        c.detector_coords = Tuples(np.arange(0, xyt.size + 1, 3), xyt.ravel())
    for i, op in enumerate(tracked):
        c.observable(i, *(data + q for q, _p in op))

    return c


@lru_cache(maxsize=1)
def _rounds(code, rounds: int, reset: bool) -> tuple:
    """
    What a memory's circuits share in every basis: one round's instructions, reused by every round, and the detectors of
    rounds 1 and on with their coordinates, as flat arrays.
    """
    p = code._plan
    n, m = code.num_qubits, len(p.order)
    # the tick precedes the read so every check reads in one window
    one = [*((name, tuple(targets), None) for name, targets in p.body), ("TICK", (), None)]
    one.append(("MR" if reset else "M", tuple(n + i for i in p.order), None))

    # Round t writes check order[j] to record t m + j. With reset a detector reads odd + (t - 1) m and odd + t m.
    # Without reset a value is the XOR of two records, so it reads odd + (t - 2) m and odd + t m (round 1: odd + m).
    odds = p.odds
    if reset:
        mid = _repeat(_join(odds, (odds[0], odds[1] + m)), m, rounds - 1)
    elif rounds > 1:
        mid = _repeat(_join(odds, (odds[0], odds[1] + 2 * m)), m, rounds - 2)
        mid = (np.concatenate([odds[0], mid[0]]), np.concatenate([odds[1] + m, mid[1]]))
    else:
        mid = (np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64))

    return one, mid, None if p.xy is None else _xyt(p.xy, range(1, rounds))


def _xyt(xy: np.ndarray, times) -> np.ndarray:
    out = np.empty((len(times), len(xy), 3))
    out[:, :, :2] = xy
    out[:, :, 2] = np.array(times, dtype=np.float64)[:, None]

    return out.reshape(-1, 3)


def _take(lens: np.ndarray, flat: np.ndarray, keep: np.ndarray) -> tuple:
    return lens[keep], flat[np.repeat(keep, intp(lens))]


def _join(*parts: tuple) -> tuple:
    rows = np.concatenate([np.repeat(np.arange(len(lens)), intp(lens)) for lens, _flat in parts])

    return sum(lens for lens, _flat in parts), np.concatenate([flat for _lens, flat in parts])[_sort(rows)]


def _repeat(rows: tuple, m: int, times: int) -> tuple:
    lens, flat = rows
    times = max(times, 0)

    return np.tile(lens, times), (flat + m * np.arange(times)[:, None]).ravel()
