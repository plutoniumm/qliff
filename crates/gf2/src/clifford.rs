//! Clifford blocks: a gate list's tableau, its re-synthesis on given qubit pairs, and a one-for-one fault check.
//! Ops are (code, a, b) with the codes of `qliff.simulator.GATE_OPCODE`, then reset, read and read-and-reset.
use std::collections::{HashMap, HashSet, VecDeque};
use std::sync::OnceLock;

pub const H: u8 = 0;
pub const S: u8 = 1;
pub const SD: u8 = 2;
pub const X: u8 = 3;
pub const Y: u8 = 4;
pub const Z: u8 = 5;
pub const CX: u8 = 6;
pub const CZ: u8 = 7;
pub const SWAP: u8 = 8;
pub const R: u8 = 9;
pub const M: u8 = 10;
pub const MR: u8 = 11;

pub type Op = (u8, usize, usize);

pub fn two(g: u8) -> bool {
    matches!(g, CX | CZ | SWAP)
}

fn inverse((g, a, b): Op) -> Op {
    (
        match g {
            S => SD,
            SD => S,
            g => g,
        },
        a,
        b,
    )
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Pauli {
    pub x: Vec<bool>,
    pub z: Vec<bool>,
    pub r: bool,
}

impl Pauli {
    fn unit(n: usize, q: usize, z: bool) -> Self {
        let mut p = Pauli { x: vec![false; n], z: vec![false; n], r: false };
        if z {
            p.z[q] = true
        } else {
            p.x[q] = true
        }
        p
    }

    pub fn apply(&mut self, (g, a, b): Op) {
        if g == CZ {
            for op in [(H, b, b), (CX, a, b), (H, b, b)] {
                self.apply(op)
            }
            return;
        }
        let (x, z) = (&mut self.x, &mut self.z);
        match g {
            H => {
                self.r ^= x[a] & z[a];
                std::mem::swap(&mut x[a], &mut z[a]);
            }
            S => {
                self.r ^= x[a] & z[a];
                z[a] ^= x[a];
            }
            SD => {
                self.r ^= x[a] & !z[a];
                z[a] ^= x[a];
            }
            X => self.r ^= z[a],
            Z => self.r ^= x[a],
            Y => self.r ^= x[a] ^ z[a],
            CX => {
                self.r ^= x[a] & z[b] & !(x[b] ^ z[a]);
                x[b] ^= x[a];
                z[a] ^= z[b];
            }
            SWAP => {
                x.swap(a, b);
                z.swap(a, b);
            }
            _ => {}
        }
    }
}

/// The images of X_0, Z_0, X_1, Z_1, ... under the gates, signs included.
pub fn tableau(n: usize, ops: &[Op]) -> Vec<Pauli> {
    let mut t: Vec<Pauli> = (0..2 * n).map(|i| Pauli::unit(n, i / 2, i % 2 == 1)).collect();
    for &op in ops {
        for p in t.iter_mut() {
            p.apply(op)
        }
    }
    t
}

type One = [(bool, bool, bool); 2];

fn one(t: &[Pauli; 2]) -> One {
    [(t[0].x[0], t[0].z[0], t[0].r), (t[1].x[0], t[1].z[0], t[1].r)]
}

/// The shortest word of H, S, S_DAG, X, Y, Z for each of the 24 single-qubit Cliffords.
fn words() -> &'static HashMap<One, Vec<u8>> {
    static WORDS: OnceLock<HashMap<One, Vec<u8>>> = OnceLock::new();
    WORDS.get_or_init(|| {
        let start = [Pauli::unit(1, 0, false), Pauli::unit(1, 0, true)];
        let mut out = HashMap::from([(one(&start), vec![])]);
        let mut queue = VecDeque::from([(start, vec![])]);
        while let Some((t, w)) = queue.pop_front() {
            for g in [H, S, SD, X, Y, Z] {
                let mut t2 = t.clone();
                t2.iter_mut().for_each(|p| p.apply((g, 0, 0)));
                if !out.contains_key(&one(&t2)) {
                    let mut w2: Vec<u8> = w.clone();
                    w2.push(g);
                    out.insert(one(&t2), w2.clone());
                    queue.push_back((t2, w2));
                }
            }
        }
        out
    })
}

/// Merges single-qubit runs into shortest words and cancels equal adjacent two-qubit gates, until nothing changes.
pub fn tidy(n: usize, ops: &[Op]) -> Vec<Op> {
    let mut cur = ops.to_vec();
    loop {
        let next = tidy_once(n, &cur);
        if next.len() >= cur.len() {
            return cur;
        }
        cur = next;
    }
}

fn tidy_once(n: usize, ops: &[Op]) -> Vec<Op> {
    let id = [Pauli::unit(1, 0, false), Pauli::unit(1, 0, true)];
    let mut pend = vec![id.clone(); n];
    let mut out: Vec<Option<Op>> = vec![];
    let mut last: Vec<Option<usize>> = vec![None; n];
    let flush = |q: usize, pend: &mut Vec<[Pauli; 2]>, out: &mut Vec<Option<Op>>, last: &mut Vec<Option<usize>>| {
        for &g in &words()[&one(&pend[q])] {
            out.push(Some((g, q, q)));
            last[q] = Some(out.len() - 1);
        }
        pend[q] = id.clone();
    };
    for &(g, a, b) in ops {
        if !two(g) {
            pend[a].iter_mut().for_each(|p| p.apply((g, 0, 0)));
            continue;
        }
        flush(a, &mut pend, &mut out, &mut last);
        flush(b, &mut pend, &mut out, &mut last);
        let same = |o: Op| o.0 == g && ((o.1, o.2) == (a, b) || (g != CX && (o.1, o.2) == (b, a)));
        match (last[a], last[b]) {
            (Some(i), Some(j)) if i == j && out[i].is_some_and(same) => {
                out[i] = None;
                (last[a], last[b]) = (None, None);
            }
            _ => {
                out.push(Some((g, a, b)));
                (last[a], last[b]) = (Some(out.len() - 1), Some(out.len() - 1));
            }
        }
    }
    for q in 0..n {
        flush(q, &mut pend, &mut out, &mut last);
    }
    out.into_iter().flatten().collect()
}

fn adjacency(n: usize, pairs: &[(usize, usize)]) -> Vec<Vec<usize>> {
    let mut g = vec![vec![]; n];
    for &(a, b) in pairs {
        if a != b && !g[a].contains(&b) {
            g[a].push(b);
            g[b].push(a);
        }
    }
    g
}

/// Whether taking `q` out cuts its part of the graph of the qubits still alive in two.
fn splits(g: &[Vec<usize>], alive: &[bool], q: usize) -> bool {
    let nb: Vec<usize> = g[q].iter().copied().filter(|&v| alive[v]).collect();
    if nb.len() < 2 {
        return false;
    }
    let mut seen = vec![false; g.len()];
    (seen[q], seen[nb[0]]) = (true, true);
    let mut stack = vec![nb[0]];
    while let Some(u) = stack.pop() {
        for &v in &g[u] {
            if alive[v] && !seen[v] {
                seen[v] = true;
                stack.push(v);
            }
        }
    }
    nb.iter().any(|&v| !seen[v])
}

/// A tree on the alive qubits joining `root` to `terms`: nodes below the root in post-order, and each one's parent.
fn steiner(g: &[Vec<usize>], alive: &[bool], root: usize, terms: &[usize]) -> Option<(Vec<usize>, Vec<usize>)> {
    // Nearest-terminal heuristic (Takahashi and Matsuyama), within 2x of the best tree.
    let n = g.len();
    let mut parent = vec![usize::MAX; n];
    let mut inside = vec![false; n];
    inside[root] = true;
    let mut want: HashSet<usize> = terms.iter().copied().filter(|&t| t != root).collect();
    while !want.is_empty() {
        let mut prev = vec![usize::MAX; n];
        let mut seen = inside.clone();
        let mut queue: VecDeque<usize> = (0..n).filter(|&v| inside[v]).collect();
        let mut hit = None;
        'bfs: while let Some(u) = queue.pop_front() {
            for &v in &g[u] {
                if alive[v] && !seen[v] {
                    (seen[v], prev[v]) = (true, u);
                    if want.contains(&v) {
                        hit = Some(v);
                        break 'bfs;
                    }
                    queue.push_back(v);
                }
            }
        }
        let mut v = hit?;
        while !inside[v] {
            (inside[v], parent[v]) = (true, prev[v]);
            want.remove(&v);
            v = prev[v];
        }
    }
    let mut kids = vec![vec![]; n];
    for v in 0..n {
        if parent[v] != usize::MAX {
            kids[parent[v]].push(v)
        }
    }
    let (mut order, mut stack) = (vec![], vec![(root, false)]);
    while let Some((v, done)) = stack.pop() {
        if done {
            if v != root {
                order.push(v)
            }
            continue;
        }
        stack.push((v, true));
        stack.extend(kids[v].iter().map(|&c| (c, false)));
    }
    Some((order, parent))
}

fn letter(p: &Pauli, j: usize) -> usize {
    p.x[j] as usize | (p.z[j] as usize) << 1
}

// single-qubit gates taking a letter (1 X, 2 Z, 3 Y) to X, or to Z
const TO_X: [&[u8]; 4] = [&[], &[], &[H], &[SD]];
const TO_Z: [&[u8]; 4] = [&[], &[H], &[], &[SD, H]];

fn put(op: Op, p: &mut Pauli, q: &mut Pauli, ops: &mut Vec<Op>) {
    p.apply(op);
    q.apply(op);
    ops.push(op);
}

/// Gates on alive qubits and pairs that take the anticommuting pair (p, q) to (X, Z) on `root`.
fn clear(g: &[Vec<usize>], alive: &[bool], p: &Pauli, q: &Pauli, root: usize) -> Option<Vec<Op>> {
    let n = g.len();
    let (mut p, mut q, mut ops) = (p.clone(), q.clone(), vec![]);
    for j in (0..n).filter(|&j| alive[j]) {
        let word = if letter(&p, j) != 0 { TO_X[letter(&p, j)] } else { TO_Z[letter(&q, j)] };
        for &w in word {
            put((w, j, j), &mut p, &mut q, &mut ops)
        }
    }
    // p's X onto the root down a tree: fill its inner nodes, then clear every node from its parent
    let (order, parent) = steiner(g, alive, root, &(0..n).filter(|&j| p.x[j]).collect::<Vec<_>>())?;
    for &v in &order {
        if p.x[v] && !p.x[parent[v]] {
            put((CX, v, parent[v]), &mut p, &mut q, &mut ops)
        }
    }
    for &v in &order {
        put((CX, parent[v], v), &mut p, &mut q, &mut ops)
    }
    // q: Y on the root to Z keeping X there, elsewhere to Z; then its Z onto the root the same way
    if q.x[root] {
        for w in [H, S, H] {
            put((w, root, root), &mut p, &mut q, &mut ops)
        }
    }
    for j in (0..n).filter(|&j| alive[j] && j != root) {
        for &w in TO_Z[letter(&q, j)] {
            put((w, j, j), &mut p, &mut q, &mut ops)
        }
    }
    let (order, parent) = steiner(g, alive, root, &(0..n).filter(|&j| q.z[j]).collect::<Vec<_>>())?;
    for &v in &order {
        if q.z[v] && !q.z[parent[v]] {
            put((CX, parent[v], v), &mut p, &mut q, &mut ops)
        }
    }
    for &v in &order {
        put((CX, v, parent[v]), &mut p, &mut q, &mut ops)
    }
    Some(ops)
}

/// Greedy re-synthesis (after Bravyi et al.): next, the qubit whose rows clear onto it cheapest; Paulis fix signs.
pub fn greedy(n: usize, ops: &[Op], pairs: &[(usize, usize)]) -> Option<Vec<Op>> {
    let g = adjacency(n, pairs);
    let mut t = tableau(n, ops);
    let (mut alive, mut left) = (vec![true; n], vec![]);
    for _ in 0..n {
        let mut best: Option<((usize, usize), usize, Vec<Op>)> = None;
        for q in (0..n).filter(|&q| alive[q] && !splits(&g, &alive, q)) {
            if let Some(gs) = clear(&g, &alive, &t[2 * q], &t[2 * q + 1], q) {
                let c = (gs.iter().filter(|o| two(o.0)).count(), gs.len());
                if best.as_ref().map_or(true, |b| c < b.0) {
                    best = Some((c, q, gs))
                }
            }
        }
        let (_, q, gs) = best?;
        for &op in &gs {
            t.iter_mut().for_each(|p| p.apply(op))
        }
        left.extend(gs);
        alive[q] = false;
    }
    let mut out = vec![];
    for q in 0..n {
        match (t[2 * q].r, t[2 * q + 1].r) {
            (true, true) => out.push((Y, q, q)),
            (true, false) => out.push((Z, q, q)),
            (false, true) => out.push((X, q, q)),
            _ => {}
        }
    }
    out.extend(left.iter().rev().map(|&o| inverse(o)));
    let out = tidy(n, &out);
    (tableau(n, &out) == tableau(n, ops)).then_some(out)
}

pub const SMALL: usize = 6;
type Key = [u16; 2 * SMALL];
const NONE: u16 = u16::MAX;

/// The tableau without signs, x bits low and z bits from bit SMALL.
fn key(t: &[Pauli]) -> Key {
    let mut k = [0u16; 2 * SMALL];
    for (i, p) in t.iter().enumerate() {
        for j in 0..p.x.len() {
            k[i] |= (p.x[j] as u16) << j | (p.z[j] as u16) << (j + SMALL);
        }
    }
    k
}

/// One form per class under input-side single-qubit gates: each qubit's rows become the least two Paulis they generate.
fn canon(mut k: Key, n: usize) -> Key {
    for i in 0..n {
        let mut v = [k[2 * i], k[2 * i + 1], k[2 * i] ^ k[2 * i + 1]];
        v.sort_unstable();
        (k[2 * i], k[2 * i + 1]) = (v[0], v[1]);
    }
    k
}

fn conj(k: &mut Key, n: usize, (g, a, b): Op) {
    for row in k.iter_mut().take(2 * n) {
        let (xa, za) = (*row >> a & 1, *row >> (a + SMALL) & 1);
        match g {
            H if xa != za => *row ^= 1 << a | 1 << (a + SMALL),
            S | SD if xa == 1 => *row ^= 1 << (a + SMALL),
            CX => {
                *row ^= xa << b;
                *row ^= (*row >> (b + SMALL) & 1) << (a + SMALL);
            }
            _ => {}
        }
    }
}

/// The nine CNOT-like gates C(P, Q) on each pair: what one CNOT does between free single-qubit gates.
fn classes(pairs: &[(usize, usize)]) -> Vec<Vec<Op>> {
    let mut out = vec![];
    for &(a, b) in pairs {
        for pl in 1..4 {
            for ql in 1..4 {
                let pre: Vec<Op> = TO_Z[pl].iter().map(|&g| (g, a, a)).chain(TO_X[ql].iter().map(|&g| (g, b, b))).collect();
                let mut m = pre.clone();
                m.push((CX, a, b));
                m.extend(pre.iter().rev().map(|&o| inverse(o)));
                out.push(m);
            }
        }
    }
    out
}

/// Fewest-CNOT circuit on the allowed pairs (2504.00634: search over canonical forms, here from both ends).
pub fn exact(n: usize, ops: &[Op], pairs: &[(usize, usize)], below: usize, budget: usize) -> Option<Vec<Op>> {
    if n > SMALL || below == 0 {
        return None;
    }
    let mut uniq: Vec<(usize, usize)> = pairs.iter().map(|&(a, b)| (a.min(b), a.max(b))).filter(|p| p.0 != p.1).collect();
    uniq.sort_unstable();
    uniq.dedup();
    let moves = classes(&uniq);
    let step = |k: &Key, m: usize| {
        let mut k = *k;
        moves[m].iter().for_each(|&op| conj(&mut k, n, op));
        canon(k, n)
    };
    let (start, goal) = (canon(key(&tableau(n, ops)), n), canon(key(&tableau(n, &[])), n));
    let mut seen: [HashMap<Key, (u16, u8)>; 2] = [HashMap::from([(start, (NONE, 0))]), HashMap::from([(goal, (NONE, 0))])];
    let (mut front, mut depth) = ([vec![start], vec![goal]], [0usize; 2]);
    let mut meet: Option<(Key, usize)> = (start == goal).then_some((start, 0));
    while meet.is_none() {
        if depth[0] + depth[1] + 1 >= below || front[0].is_empty() || front[1].is_empty() {
            return None;
        }
        let s = if front[0].len() <= front[1].len() { 0 } else { 1 };
        let mut next = vec![];
        for k in std::mem::take(&mut front[s]) {
            for m in 0..moves.len() {
                let k2 = step(&k, m);
                if seen[s].contains_key(&k2) {
                    continue;
                }
                seen[s].insert(k2, (m as u16, depth[s] as u8 + 1));
                if let Some(&(_, d)) = seen[1 - s].get(&k2) {
                    let len = depth[s] + 1 + d as usize;
                    if meet.map_or(true, |(_, l)| len < l) {
                        meet = Some((k2, len))
                    }
                }
                next.push(k2);
            }
        }
        if seen[0].len() + seen[1].len() > budget {
            return None;
        }
        depth[s] += 1;
        front[s] = next;
    }
    let (m, len) = meet?;
    if len >= below {
        return None;
    }
    let walk = |s: usize| {
        let (mut out, mut k) = (vec![], m);
        while let Some(&(mv, _)) = seen[s].get(&k) {
            if mv == NONE {
                break;
            }
            out.push(mv as usize);
            k = step(&k, mv as usize);
        }
        out
    };
    // canon(C_j..C_1 U) = canon(D_i..D_1): U = (C_1..C_j D_i..D_1) L, so in time order L, D_1..D_i, C_j..C_1
    let (f, b) = (walk(0), walk(1));
    let mut w: Vec<Op> = b.iter().rev().chain(f.iter()).flat_map(|&mv| moves[mv].clone()).collect();
    let mut rest = ops.to_vec();
    rest.extend(w.iter().rev().map(|&o| inverse(o)));
    let t = tableau(n, &rest);
    let mut out = vec![];
    for q in 0..n {
        let (p, r) = (&t[2 * q], &t[2 * q + 1]);
        if (0..n).any(|j| j != q && (p.x[j] || p.z[j] || r.x[j] || r.z[j])) {
            return None;
        }
        out.extend(words()[&[(p.x[q], p.z[q], p.r), (r.x[q], r.z[q], r.r)]].iter().map(|&g| (g, q, q)));
    }
    out.append(&mut w);
    let out = tidy(n, &out);
    (tableau(n, &out) == tableau(n, ops)).then_some(out)
}

/// Whether two small circuits have the same faults one for one: each atomic fault, carried to the end, has a match in
/// the other, up to faults that do nothing (a Z next to a reset or a read).
pub fn same_faults(n: usize, a: &[Op], b: &[Op], pairs: bool) -> bool {
    let reads = |ops: &[Op]| ops.iter().filter(|o| matches!(o.0, M | MR)).count();
    if n > 64 || reads(a) != reads(b) || 2 * n + reads(a) > 128 {
        return false;
    }
    let ((ea, ta), (eb, tb)) = (effects(n, a, pairs), effects(n, b, pairs));
    let mut basis: Vec<u128> = vec![];
    for v in ta.into_iter().chain(tb) {
        let v = reduce(v, &basis);
        if v != 0 {
            basis.push(v);
            basis.sort_unstable_by(|x, y| y.cmp(x));
        }
    }
    let set = |e: Vec<u128>| e.into_iter().map(|v| reduce(v, &basis)).filter(|&v| v != 0).collect::<HashSet<_>>();
    set(ea) == set(eb)
}

// basis: distinct leading bits, highest first
fn reduce(mut v: u128, basis: &[u128]) -> u128 {
    for &w in basis {
        if v >> (127 - w.leading_zeros()) & 1 == 1 {
            v ^= w
        }
    }
    v
}

/// (atomic effects, null effects): each the Pauli left on the qubits (x bits, then z bits) and the reads it flips.
fn effects(n: usize, ops: &[Op], pairs: bool) -> (Vec<u128>, Vec<u128>) {
    let mut read = vec![0; ops.len()];
    let mut r = 0;
    for (i, o) in ops.iter().enumerate() {
        if matches!(o.0, M | MR) {
            (read[i], r) = (r, r + 1)
        }
    }
    let run = |from: usize, mut x: u64, mut z: u64| -> u128 {
        let mut flips = 0u128;
        for (i, &(g, a, b)) in ops.iter().enumerate().skip(from) {
            let xa = x >> a & 1;
            match g {
                H if xa != z >> a & 1 => {
                    x ^= 1 << a;
                    z ^= 1 << a;
                }
                S | SD => z ^= xa << a,
                CX => {
                    x ^= xa << b;
                    z ^= (z >> b & 1) << a;
                }
                CZ => z ^= xa << b | (x >> b & 1) << a,
                SWAP => {
                    let (dx, dz) = ((x >> a ^ x >> b) & 1, (z >> a ^ z >> b) & 1);
                    x ^= dx << a | dx << b;
                    z ^= dz << a | dz << b;
                }
                R => (x, z) = (x & !(1 << a), z & !(1 << a)),
                M => flips ^= (xa as u128) << read[i],
                MR => {
                    flips ^= (xa as u128) << read[i];
                    (x, z) = (x & !(1 << a), z & !(1 << a));
                }
                _ => {}
            }
        }
        x as u128 | (z as u128) << n | flips << (2 * n)
    };
    let (mut atoms, mut idle, mut first) = (vec![], vec![], vec![true; n]);
    for (i, &(g, a, b)) in ops.iter().enumerate() {
        let on = if two(g) { vec![a, b] } else { vec![a] };
        for &q in &on {
            if std::mem::take(&mut first[q]) {
                atoms.extend((1..4u64).map(|l| run(i, (l & 1) << q, (l >> 1) << q)));
            }
        }
        match g {
            R => {
                atoms.push(run(i + 1, 1 << a, 0));
                idle.push(run(i + 1, 0, 1 << a));
            }
            M | MR => {
                atoms.push(1u128 << (2 * n + read[i]));
                idle.push(run(i, 0, 1 << a));
                if g == MR {
                    atoms.push(run(i + 1, 1 << a, 0));
                    idle.push(run(i + 1, 0, 1 << a));
                }
            }
            g if two(g) && pairs => {
                for l in 1..16u64 {
                    let (la, lb) = (l & 3, l >> 2);
                    atoms.push(run(i + 1, (la & 1) << a | (lb & 1) << b, (la >> 1) << a | (lb >> 1) << b));
                }
            }
            _ => {
                for &q in &on {
                    atoms.extend((1..4u64).map(|l| run(i + 1, (l & 1) << q, (l >> 1) << q)))
                }
            }
        }
    }
    (atoms, idle)
}

type Mat = Vec<Vec<bool>>;

fn xor_row(m: &mut Mat, dst: usize, src: usize) {
    let s = m[src].clone();
    m[dst].iter_mut().zip(s).for_each(|(d, s)| *d ^= s);
}

fn transpose(m: &Mat) -> Mat {
    (0..m[0].len()).map(|j| m.iter().map(|row| row[j]).collect()).collect()
}

fn identity(n: usize) -> Mat {
    (0..n).map(|i| (0..n).map(|j| i == j).collect()).collect()
}

/// Gauss-Jordan on [c | d]: c^-1 d, None when c is singular.
fn solve(c: &Mat, d: &Mat) -> Option<Mat> {
    let n = c.len();
    let mut m: Mat = (0..n).map(|i| c[i].iter().chain(&d[i]).copied().collect()).collect();
    for col in 0..n {
        let r = (col..n).find(|&r| m[r][col])?;
        m.swap(col, r);
        for r2 in 0..n {
            if r2 != col && m[r2][col] {
                xor_row(&mut m, r2, col)
            }
        }
    }
    Some(m.into_iter().map(|row| row[n..].to_vec()).collect())
}

/// The pivot columns of `c` in reduced row echelon form.
fn pivots(c: &Mat) -> Vec<bool> {
    let (mut m, n) = (c.clone(), c.len());
    let (mut piv, mut row) = (vec![false; n], 0);
    for col in 0..n {
        if let Some(r) = (row..n).find(|&r| m[r][col]) {
            m.swap(row, r);
            for r2 in 0..n {
                if r2 != row && m[r2][col] {
                    xor_row(&mut m, r2, row)
                }
            }
            (piv[col], row) = (true, row + 1);
        }
    }
    piv
}

/// Column `p` of `m` cleared to e_p over the alive rows down a Steiner tree rooted at p: the (dst, src) row additions.
fn sweep(m: &mut Mat, g: &[Vec<usize>], alive: &[bool], p: usize) -> Option<Vec<(usize, usize)>> {
    let terms: Vec<usize> = (0..m.len()).filter(|&r| alive[r] && m[r][p]).collect();
    let (order, parent) = steiner(g, alive, p, &terms)?;
    let mut out = vec![];
    for &v in &order {
        if m[v][p] && !m[parent[v]][p] {
            xor_row(m, parent[v], v);
            out.push((parent[v], v));
        }
    }
    for &v in &order {
        xor_row(m, v, parent[v]);
        out.push((v, parent[v]));
    }
    Some(out)
}

/// CNOTs on `g`'s pairs taking x to a x (Steiner-Gauss, after Kissinger and Meijer-van de Griend); None if impossible.
fn steiner_gauss(a: &Mat, g: &[Vec<usize>]) -> Option<Vec<Op>> {
    let n = a.len();
    let (mut m, mut alive, mut pre, mut post) = (a.clone(), vec![true; n], vec![], vec![]);
    for _ in 0..n {
        // The non-cut pivot with the fewest ones in its row and column; a lookahead if counts matter.
        let ones = |q: usize| (0..n).filter(|&r| alive[r] && (m[r][q] || m[q][r])).count();
        let p = (0..n).filter(|&q| alive[q] && !splits(g, &alive, q)).min_by_key(|&q| ones(q))?;
        for (d, s) in sweep(&mut m, g, &alive, p)? {
            post.push((CX, s, d));
        }
        let mut t = transpose(&m);
        for (d, s) in sweep(&mut t, g, &alive, p)? {
            pre.push((CX, d, s));
        }
        m = transpose(&t);
        alive[p] = false;
    }
    (m == identity(n)).then(|| pre.into_iter().chain(post.into_iter().rev()).collect())
}

/// Gates adding (x part) e to the z part of every Pauli (e symmetric, diagonal left to S): CZs where the pairs allow,
/// else CNOTs M, S on every qubit and M undone, with M^T M = e off the diagonal.
fn phases(e: &Mat, g: &[Vec<usize>]) -> Option<Vec<Op>> {
    let n = e.len();
    let cz: Vec<Op> = (0..n).flat_map(|a| (a + 1..n).map(move |b| (CZ, a, b))).filter(|&(_, a, b)| e[a][b]).collect();
    if cz.iter().all(|&(_, a, b)| g[a].contains(&b)) {
        return Some(cz);
    }
    // P^T (e + D) P = I, D the free diagonal set at each pivot; then M = P^-1
    let (mut m, mut p) = (e.clone(), identity(n));
    for i in 0..n {
        m[i][i] = true;
        for j in (i + 1..n).filter(|&j| m[j][i]).collect::<Vec<_>>() {
            xor_row(&mut m, j, i);
            for r in 0..n {
                (m[r][j], p[r][j]) = (m[r][j] ^ m[r][i], p[r][j] ^ p[r][i]);
            }
        }
    }
    let net = steiner_gauss(&p, g)?;
    let mut out: Vec<Op> = net.iter().rev().copied().collect();
    out.extend((0..n).map(|q| (S, q, q)));
    out.extend(net);
    Some(out)
}

fn parts(t: &[Pauli], rows: impl Iterator<Item = usize>) -> (Mat, Mat) {
    rows.map(|r| (t[r].x.clone(), t[r].z.clone())).unzip()
}

fn apply(gs: Vec<Op>, t: &mut [Pauli], left: &mut Vec<Op>) {
    for &o in &gs {
        t.iter_mut().for_each(|p| p.apply(o))
    }
    left.extend(gs);
}

/// Canonical layers after Maslov and Roetteler 2018: H, CNOTs, CZs and S, H on all, CZs and S, on the allowed pairs.
/// With `fresh` only the state counts: H, CZs and S, H on all, Xs (the graph-state form).
pub fn layers(n: usize, ops: &[Op], pairs: &[(usize, usize)], fresh: bool) -> Option<Vec<Op>> {
    let g = adjacency(n, pairs);
    let (mut t, mut left) = (tableau(n, ops), vec![]);
    let zs = || (0..n).map(|i| 2 * i + 1);
    // H where the Z images' x part lacks a pivot makes it invertible; CNOTs then make it I.
    let piv = pivots(&parts(&t, zs()).0);
    apply((0..n).filter(|&q| !piv[q]).map(|q| (H, q, q)).collect(), &mut t, &mut left);
    if !fresh {
        let net = steiner_gauss(&transpose(&parts(&t, zs()).0), &g)?;
        apply(net.into_iter().rev().collect(), &mut t, &mut left);
    }
    let sym = |t: &[Pauli], rows: &mut dyn Iterator<Item = usize>| {
        let (c, d) = parts(t, rows);
        solve(&c, &d)
    };
    let e = sym(&t, &mut zs())?;
    apply(phases(&e, &g)?, &mut t, &mut left);
    let e = sym(&t, &mut zs())?;
    apply((0..n).filter(|&q| e[q][q]).map(|q| (S, q, q)).collect(), &mut t, &mut left);
    apply((0..n).map(|q| (H, q, q)).collect(), &mut t, &mut left);
    let mut out = vec![];
    if fresh {
        // each Z image is +-Z^c now: the state is |s> with C s = the signs
        let (_, c) = parts(&t, zs());
        let s = solve(&c, &zs().map(|r| vec![t[r].r]).collect())?;
        out.extend((0..n).filter(|&q| s[q][0]).map(|q| (X, q, q)));
    } else {
        // the X images are x part I, z part symmetric
        let b = sym(&t, &mut (0..n).map(|i| 2 * i))?;
        apply(phases(&b, &g)?, &mut t, &mut left);
        let b = sym(&t, &mut (0..n).map(|i| 2 * i))?;
        apply((0..n).filter(|&q| b[q][q]).map(|q| (S, q, q)).collect(), &mut t, &mut left);
        for q in 0..n {
            match (t[2 * q].r, t[2 * q + 1].r) {
                (true, true) => out.push((Y, q, q)),
                (true, false) => out.push((Z, q, q)),
                (false, true) => out.push((X, q, q)),
                _ => {}
            }
        }
    }
    out.extend(left.iter().rev().map(|&o| inverse(o)));
    let out = tidy(n, &out);
    let good = if fresh { keeps_zero(n, &out, ops) } else { tableau(n, &out) == tableau(n, ops) };
    good.then_some(out)
}

/// Whether `new` and `old` make the same state from |0..0>: `old` undone after `new` keeps every Z_i a +Z product.
pub fn keeps_zero(n: usize, new: &[Op], old: &[Op]) -> bool {
    let w: Vec<Op> = new.iter().copied().chain(old.iter().rev().map(|&o| inverse(o))).collect();
    tableau(n, &w).iter().skip(1).step_by(2).all(|p| !p.r && !p.x.iter().any(|&b| b))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn random(n: usize, len: usize, seed: u64) -> Vec<Op> {
        let mut s = seed;
        let mut next = || {
            s ^= s << 13;
            s ^= s >> 7;
            s ^= s << 17;
            s
        };
        (0..len)
            .map(|_| {
                let g = (next() % 9) as u8;
                let a = (next() % n as u64) as usize;
                let b = (a + 1 + (next() % (n as u64 - 1)) as usize) % n;
                (g, a, if two(g) { b } else { a })
            })
            .collect()
    }

    fn all(n: usize) -> Vec<(usize, usize)> {
        (0..n).flat_map(|a| (a + 1..n).map(move |b| (a, b))).collect()
    }

    fn cnots(ops: &[Op]) -> usize {
        ops.iter().filter(|o| two(o.0)).count()
    }

    #[test]
    fn greedy_and_exact_keep_the_tableau() {
        for seed in 1..40 {
            let n = 2 + seed as usize % 5;
            let ops = random(n, 30, seed);
            let path: Vec<_> = (1..n).map(|a| (a - 1, a)).collect();
            for pairs in [all(n), path] {
                let g = greedy(n, &ops, &pairs).expect("greedy");
                assert_eq!(tableau(n, &g), tableau(n, &ops));
                assert!(g.iter().filter(|o| two(o.0)).all(|o| pairs.contains(&(o.1.min(o.2), o.1.max(o.2)))));
                if n <= 4 {
                    if let Some(e) = exact(n, &ops, &pairs, cnots(&g), 1 << 20) {
                        assert_eq!(tableau(n, &e), tableau(n, &ops));
                        assert!(cnots(&e) < cnots(&g));
                    }
                }
            }
        }
    }

    #[test]
    fn exact_counts() {
        let p = all(2);
        assert_eq!(cnots(&exact(2, &[(SWAP, 0, 1)], &p, 9, 1 << 16).unwrap()), 3);
        assert_eq!(cnots(&exact(2, &[(CZ, 0, 1), (CX, 0, 1), (CX, 1, 0)], &p, 9, 1 << 16).unwrap()), 2);
        assert_eq!(cnots(&exact(2, &[(H, 0, 0), (S, 1, 1)], &p, 9, 1 << 16).unwrap()), 0);
        assert!(exact(2, &[(CX, 0, 1), (CX, 1, 0)], &p, 2, 1 << 16).is_none());
    }

    #[test]
    fn swapped_gates_keep_or_lose_their_faults() {
        let gather = |o: [usize; 4]| -> Vec<Op> {
            let mut ops = vec![(R, 0, 0)];
            ops.extend(o.iter().map(|&d| (CX, d, 0)));
            ops.push((M, 0, 0));
            ops
        };
        for pairs in [false, true] {
            assert!(same_faults(5, &gather([1, 2, 3, 4]), &gather([1, 2, 3, 4]), pairs));
            assert!(!same_faults(5, &gather([1, 2, 3, 4]), &gather([1, 3, 2, 4]), pairs));
            let (a, b) = ([(R, 0, 0), (Z, 1, 1), (CX, 1, 0), (M, 0, 0)], [(R, 0, 0), (CX, 1, 0), (Z, 1, 1), (M, 0, 0)]);
            assert!(same_faults(2, &a, &b, pairs));
        }
    }
    #[test]
    fn canon_keeps_the_tableau_or_the_state() {
        for seed in 1..30 {
            let n = 2 + seed as usize % 7;
            let ops = random(n, 40, seed);
            let path: Vec<_> = (1..n).map(|a| (a - 1, a)).collect();
            for pairs in [all(n), path] {
                let c = layers(n, &ops, &pairs, false).expect("canon");
                assert_eq!(tableau(n, &c), tableau(n, &ops));
                assert!(c.iter().filter(|o| two(o.0)).all(|o| pairs.contains(&(o.1.min(o.2), o.1.max(o.2)))));
                let s = layers(n, &ops, &pairs, true).expect("state");
                assert!(keeps_zero(n, &s, &ops));
                assert!(s.iter().filter(|o| two(o.0)).all(|o| pairs.contains(&(o.1.min(o.2), o.1.max(o.2)))));
            }
        }
    }

    #[test]
    fn cnots_make_the_matrix() {
        let a: Mat = vec![vec![false, false, true], vec![false, true, false], vec![true, false, false]];
        let path = adjacency(3, &[(0, 1), (1, 2)]);
        let net = steiner_gauss(&a, &path).unwrap();
        let mut m = identity(3);
        for &(_, c, t) in &net {
            xor_row(&mut m, t, c)
        }
        assert_eq!(m, a);
    }
}