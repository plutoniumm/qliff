//! The sweep as one kernel: two shots a plane of 32 threads, each thread one column of the matrix
//! being factored. A shot that is done masks its steps, so the two never part across a barrier.
use cubecl::prelude::*;

pub const OPEN: u32 = 1;
pub const LOCAL: u32 = 2;
pub const DOUBLE: u32 = 3;
pub const RIGHT: u32 = 4;
pub const LEFT: u32 = 5;
pub const CUT: u32 = 6;
pub const RESCALE: u32 = 7;
pub const PIN: u32 = 8;
pub const END: u32 = 9;
/// No detector (an observable's site), or the scalar instead of a buffer.
pub const NONE: u32 = u32::MAX;
/// Threads a shot, and shots a plane of 32.
pub const W: usize = 16;
pub const SHOTS: usize = 2;
/// The most rows of a column a thread holds.
pub const T: usize = 32;
/// The most columns of a factored matrix (and rows of a cut).
pub const K: usize = 16;

/// The sum of x over the shot's 16 threads, the same in every one of them.
#[cube]
fn ssum<F: Float>(x: F) -> F {
    let mut v = x;
    v += plane_shuffle_xor(v, 1u32);
    v += plane_shuffle_xor(v, 2u32);
    v += plane_shuffle_xor(v, 4u32);
    v += plane_shuffle_xor(v, 8u32);
    v
}

/// The largest x over the shot's 16 threads.
#[cube]
fn smax<F: Float>(x: F) -> F {
    let mut v = x;
    let a = plane_shuffle_xor(v, 1u32);
    if a > v {
        v = a;
    }
    let a = plane_shuffle_xor(v, 2u32);
    if a > v {
        v = a;
    }
    let a = plane_shuffle_xor(v, 4u32);
    if a > v {
        v = a;
    }
    let a = plane_shuffle_xor(v, 8u32);
    if a > v {
        v = a;
    }
    v
}

/// The smallest x over the shot's 16 threads.
#[cube]
fn smin(x: u32) -> u32 {
    let mut v = x;
    let a = plane_shuffle_xor(v, 1u32);
    if a < v {
        v = a;
    }
    let a = plane_shuffle_xor(v, 2u32);
    if a < v {
        v = a;
    }
    let a = plane_shuffle_xor(v, 4u32);
    if a < v {
        v = a;
    }
    let a = plane_shuffle_xor(v, 8u32);
    if a < v {
        v = a;
    }
    v
}

/// 2^k, exact (|k| < 128).
#[cube]
fn pow2<F: Float>(k: i32) -> F {
    let mut a = k;
    if k < 0 {
        a = -k;
    }
    let mut f = F::new(1.0);
    let mut b = F::new(2.0);
    while a > 0 {
        if (a & 1) == 1 {
            f *= b;
        }
        a = a >> 1;
        if a > 0 {
            b = b * b;
        }
    }
    if k < 0 {
        f = F::new(1.0) / f;
    }
    f
}

/// Householder QR, column c in thread c's `col`: after it `col[..k]` is column c of R and row j of `h`
/// (at ho) the j-th reflection; returns k = min(len, n).
#[cube]
#[allow(clippy::too_many_arguments)]
fn qr_cols<F: Float>(col: &mut Array<F>, h: &mut SharedMemory<F>, ho: usize, pb: &mut SharedMemory<F>, po: usize, len: usize, n: usize, #[comptime] rows: usize) -> usize {
    let c = UNIT_POS as usize % W;
    let mut k = len;
    if n < len {
        k = n;
    }
    for j in 0..k {
        reflect::<F>(col, h, ho, pb, po, j, len, true, rows);
        if c > j && c < n {
            apply::<F>(col, h, ho, j, rows);
        }
    }
    k
}

/// The reflection taking thread j's column at rows j..len to alpha e_j, into row j of `h`; that
/// column becomes (R's rows above j, alpha, 0, ...). Not `live`: h = 0, alpha = 0.
#[cube]
#[allow(clippy::too_many_arguments)]
fn reflect<F: Float>(col: &mut Array<F>, h: &mut SharedMemory<F>, ho: usize, pb: &mut SharedMemory<F>, po: usize, j: usize, len: usize, live: bool, #[comptime] rows: usize) {
    let c = UNIT_POS as usize % W;
    if c == j {
        #[unroll]
        for row in 0..rows {
            pb[po + row] = col[row];
        }
    }
    sync_cube();
    let mut v0 = F::new(0.0);
    let mut v1 = F::new(0.0);
    if live && c >= j && c < len {
        v0 = pb[po + c];
    }
    if rows > W {
        if live && c + W >= j && c + W < len {
            v1 = pb[po + c + W];
        }
    }
    let mut x0 = F::new(0.0);
    if live {
        x0 = pb[po + j];
    }
    let n2 = ssum::<F>(v0 * v0 + v1 * v1);
    let norm = F::sqrt(n2);
    let mut alpha = norm;
    if x0 > F::new(0.0) {
        alpha = -norm;
    }
    if c == j {
        v0 -= alpha;
    }
    if rows > W {
        if c + W == j {
            v1 -= alpha;
        }
    }
    // |col - alpha e_j|^2 = n2 - 2 alpha x0 + alpha^2; a zero column: the identity (h = 0)
    let hn = n2 - F::new(2.0) * alpha * x0 + alpha * alpha;
    let mut inv = F::new(0.0);
    if hn > F::new(0.0) {
        inv = F::new(1.0) / F::sqrt(hn);
    }
    h[ho + j * T + c] = v0 * inv;
    if rows > W {
        h[ho + j * T + c + W] = v1 * inv;
    }
    if c == j {
        #[unroll]
        for row in 0..rows {
            if row == j {
                col[row] = alpha;
            }
            if row > j {
                col[row] = F::new(0.0);
            }
        }
    }
    sync_cube();
}

/// col -= 2 (h_j . col) h_j; four running sums so the adds do not wait on each other.
#[cube]
fn apply<F: Float>(col: &mut Array<F>, h: &SharedMemory<F>, ho: usize, j: usize, #[comptime] rows: usize) {
    let mut d0 = F::new(0.0);
    let mut d1 = F::new(0.0);
    let mut d2 = F::new(0.0);
    let mut d3 = F::new(0.0);
    let b = ho + j * T;
    #[unroll]
    for row in 0..rows / 4 {
        d0 += h[b + 4 * row] * col[4 * row];
        d1 += h[b + 4 * row + 1] * col[4 * row + 1];
        d2 += h[b + 4 * row + 2] * col[4 * row + 2];
        d3 += h[b + 4 * row + 3] * col[4 * row + 3];
    }
    let d = ((d0 + d1) + (d2 + d3)) * F::new(-2.0);
    #[unroll]
    for row in 0..rows {
        col[row] += d * h[b + row];
    }
}

/// Thread i < k: column i of Q = H_0 ... H_{k-1} into q.
#[cube]
fn form_q<F: Float>(q: &mut Array<F>, h: &SharedMemory<F>, ho: usize, k: usize) {
    let i = UNIT_POS as usize % W;
    #[unroll]
    for row in 0..T {
        q[row] = F::new(0.0);
        if row == i {
            q[row] = F::new(1.0);
        }
    }
    if i < k {
        let mut j = i + 1;
        while j > 0 {
            j -= 1;
            apply::<F>(q, h, ho, j, T);
        }
    }
}

/// Shots 2 CUBE_POS and 2 CUBE_POS + 1. `mem`: per shot `nbuf` buffers of `cap`; `out`: per shot
/// `ow` numbers (scalar, then sites left), `oe` its log2 scale; `syn[shot * nd + det]`: 1 if fired;
/// fl[0..3]: the rescale window and unit roundoff, then each flip's (p, 1 - p).
#[cube(launch)]
#[allow(clippy::too_many_arguments)]
pub fn sweep<F: Float>(
    prog: &Array<u32>,
    fl: &Array<F>,
    boost: &Array<i32>,
    syn: &Array<u32>,
    mem: &mut Array<F>,
    out: &mut Array<F>,
    oe: &mut Array<i32>,
    nd: u32,
    nbuf: u32,
    cap: u32,
    ow: u32,
) {
    let big = fl[0];
    let small = fl[1];
    let eps = fl[2];
    let half = UNIT_POS as usize / W;
    let c = UNIT_POS as usize % W;
    let shot = CUBE_POS as usize * SHOTS + half;
    let nd = nd as usize;
    let base = shot * nbuf as usize * cap as usize;
    let cap = cap as usize;
    // per shot: reflections (or a cut's R) at ho, scratch at so (V^T at so, U S at so + K * K), a
    // cut's row norms and order at qo (shared as run-time indexed; every thread writes the same)
    let mut h = SharedMemory::<F>::new(SHOTS * K * T);
    let mut sm = SharedMemory::<F>::new(SHOTS * 2 * K * K);
    let mut sq = SharedMemory::<F>::new(SHOTS * K);
    let mut ord = SharedMemory::<u32>::new(SHOTS * K);
    let ho = half * K * T;
    let so = half * 2 * K * K;
    let qo = half * K;
    let mut col = Array::<F>::new(T);
    let mut aux = Array::<F>::new(T);
    let mut e = 0i32;
    let mut cs = F::new(1.0);
    let mut ip = 0usize;
    let mut run = true;
    while run {
        let op = prog[ip];
        if op == OPEN {
            let dst = base + prog[ip + 1] as usize * cap;
            let d = prog[ip + 2] as usize;
            let mut i = c;
            while i < d * 2 * d {
                mem[dst + i] = F::new(0.0);
                i += W;
            }
            sync_storage();
            let mut x = c;
            while x < d {
                mem[dst + x * 2 * d + x] = F::new(1.0);
                x += W;
            }
            ip += 3;
        } else if op == LOCAL || op == DOUBLE {
            // (1 - p) + p X on one site (LOCAL, in place), or one site of a span doubled (DOUBLE)
            let dbl = op == DOUBLE;
            let mut o = 0usize;
            if dbl {
                o = 1;
            }
            let src = base + prog[ip + 1] as usize * cap;
            let dst = base + prog[ip + 1 + o] as usize * cap;
            let l = prog[ip + 2 + o] as usize;
            let r = prog[ip + 3 + o] as usize;
            let mut flags = 7u32;
            if dbl {
                flags = prog[ip + 5];
            }
            let det = prog[ip + 4 + o + o];
            let fi = prog[ip + 5 + o + o] as usize;
            let p = fl[fi];
            let q = fl[fi + 1];
            let mut k = 0i32;
            if det != NONE {
                if syn[shot * nd + det as usize] != 0 {
                    k = boost[det as usize];
                }
            }
            let up = pow2::<F>(k);
            let down = pow2::<F>(-k);
            if !dbl {
                let mut i = c;
                while i < l * r {
                    let x = i / r;
                    let y = i % r;
                    let i0 = src + x * 2 * r + y;
                    let i1 = src + (x * 2 + 1) * r + y;
                    let a0 = mem[i0];
                    let a1 = mem[i1];
                    mem[i0] = q * a0 + p * down * a1;
                    mem[i1] = q * a1 + p * up * a0;
                    i += W;
                }
                ip += 6;
            } else {
                let lo = (flags & 1) == 1;
                let hi = (flags & 2) == 2;
                let f = ((flags >> 2) & 1) as usize;
                let mut nl = 2 * l;
                if lo {
                    nl = l;
                }
                let mut nr = 2 * r;
                if hi {
                    nr = r;
                }
                let ol = nl - l;
                let or = nr - r;
                let mut w0 = F::new(1.0);
                let mut w1 = F::new(1.0);
                if lo {
                    w0 = q;
                    w1 = p;
                }
                let mut i = c;
                while i < nl * 2 * nr {
                    mem[dst + i] = F::new(0.0);
                    i += W;
                }
                sync_storage();
                let mut i = c;
                while i < l * 2 * r {
                    let x = i / (2 * r);
                    let s = (i / r) % 2;
                    let y = i % r;
                    let v = mem[src + i];
                    let mut ws = w1;
                    if f == 1 {
                        if s == 0 {
                            ws = w1 * up;
                        } else {
                            ws = w1 * down;
                        }
                    }
                    mem[dst + (x * 2 + s) * nr + y] = w0 * v;
                    mem[dst + ((ol + x) * 2 + (s ^ f)) * nr + or + y] = ws * v;
                    i += W;
                }
                ip += 8;
            }
        } else if op == RIGHT || op == LEFT {
            let ss = base + prog[ip + 1] as usize * cap;
            let sd = base + prog[ip + 2] as usize * cap;
            let ts = base + prog[ip + 3] as usize * cap;
            let td = base + prog[ip + 4] as usize * cap;
            let l = prog[ip + 5] as usize;
            let r = prog[ip + 6] as usize;
            let nt = prog[ip + 7] as usize;
            if op == RIGHT {
                // site s (2l x r) = Q R: Q stays, R times its right neighbour t (r x 2 nt)
                let m = 2 * l;
                let n = r;
                #[unroll]
                for row in 0..T {
                    col[row] = F::new(0.0);
                    if c < n && row < m {
                        col[row] = mem[ss + row * n + c];
                    }
                }
                let k = qr_cols::<F>(&mut col, &mut h, ho, &mut sm, so, m, n, T);
                if c < n {
                    #[unroll]
                    for row in 0..K {
                        if row < k {
                            sm[so + row * n + c] = col[row];
                        }
                    }
                }
                form_q::<F>(&mut aux, &h, ho, k);
                if c < k {
                    #[unroll]
                    for row in 0..T {
                        if row < m {
                            mem[sd + row * k + c] = aux[row];
                        }
                    }
                }
                sync_cube();
                let tn = 2 * nt;
                #[unroll]
                for pass in 0..2usize {
                    let cc = c + pass * W;
                    if cc < tn {
                        #[unroll]
                        for z in 0..K {
                            aux[z] = F::new(0.0);
                            if z < n {
                                aux[z] = mem[ts + z * tn + cc];
                            }
                        }
                        for row in 0..k {
                            let mut acc = F::new(0.0);
                            #[unroll]
                            for z in 0..K {
                                if z < n {
                                    acc += sm[so + row * n + z] * aux[z];
                                }
                            }
                            mem[td + row * tn + cc] = acc;
                        }
                    }
                }
            } else {
                // site s (l x 2r) = L Q: Q stays, its left neighbour t (2 nt x l) times L
                let len = 2 * r;
                let n = l;
                #[unroll]
                for q in 0..T {
                    col[q] = F::new(0.0);
                    if c < n && q < len {
                        col[q] = mem[ss + c * len + q];
                    }
                }
                let k = qr_cols::<F>(&mut col, &mut h, ho, &mut sm, so, len, n, T);
                if c < n {
                    #[unroll]
                    for j in 0..K {
                        if j < k {
                            sm[so + j * n + c] = col[j];
                        }
                    }
                }
                form_q::<F>(&mut aux, &h, ho, k);
                if c < k {
                    #[unroll]
                    for q in 0..T {
                        if q < len {
                            mem[sd + c * len + q] = aux[q];
                        }
                    }
                }
                sync_cube();
                #[unroll]
                for pass in 0..2usize {
                    let row = c + pass * W;
                    if row < 2 * nt {
                        #[unroll]
                        for z in 0..K {
                            aux[z] = F::new(0.0);
                            if z < n {
                                aux[z] = mem[ts + row * n + z];
                            }
                        }
                        for j in 0..k {
                            let mut acc = F::new(0.0);
                            #[unroll]
                            for z in 0..K {
                                if z < n {
                                    acc += aux[z] * sm[so + j * n + z];
                                }
                            }
                            mem[td + row * k + j] = acc;
                        }
                    }
                }
            }
            ip += 8;
        } else if op == CUT {
            // site s (m = l x n = 2r) cut to `keep` values: V^T stays, U S into u (2 lu x l)
            let ss = base + prog[ip + 1] as usize * cap;
            let sd = base + prog[ip + 2] as usize * cap;
            let us = base + prog[ip + 3] as usize * cap;
            let ud = base + prog[ip + 4] as usize * cap;
            let m = prog[ip + 5] as usize;
            let n = 2 * prog[ip + 6] as usize;
            let lu = prog[ip + 7] as usize;
            let keep = prog[ip + 8] as usize;
            let mut acc = F::new(0.0);
            #[unroll]
            for x in 0..K {
                col[x] = F::new(0.0);
                if c < n && x < m {
                    col[x] = mem[ss + x * n + c];
                }
                acc += col[x] * col[x];
            }
            let mut pid = c;
            let total = ssum::<F>(acc);
            let noise = eps * eps * total;
            // a shot whose remaining columns are noise stops, its steps masked
            let mut kr = 0usize;
            let mut live = true;
            let mut mn = m;
            if n < m {
                mn = n;
            }
            for j in 0..mn {
                let mut nr = F::new(-1.0);
                if c >= j && c < n {
                    nr = F::new(0.0);
                    #[unroll]
                    for x in 0..K {
                        if x >= j {
                            nr += col[x] * col[x];
                        }
                    }
                }
                let most = smax::<F>(nr);
                live = live && most > noise;
                let mut idx = 1000u32;
                if nr == most {
                    idx = c as u32;
                }
                let mut p = smin(idx) as usize;
                if !live {
                    p = j;
                }
                // thread j's column to sm[so..], thread p's to sm[so + T..], then crossed
                let mut mine = 2usize;
                if p != j {
                    if c == j {
                        mine = 0usize;
                    }
                    if c == p {
                        mine = 1usize;
                    }
                }
                if mine < 2 {
                    #[unroll]
                    for x in 0..K {
                        sm[so + mine * T + x] = col[x];
                    }
                    sm[so + 2 * T + mine] = F::cast_from(pid as u32);
                }
                sync_cube();
                if mine < 2 {
                    let other = 1 - mine;
                    #[unroll]
                    for x in 0..K {
                        col[x] = sm[so + other * T + x];
                    }
                    pid = u32::cast_from(sm[so + 2 * T + other]) as usize;
                }
                sync_cube();
                reflect::<F>(&mut col, &mut h, ho, &mut sm, so, j, m, live, K);
                if c > j && c < n {
                    apply::<F>(&mut col, &h, ho, j, K);
                }
                if live {
                    kr = j + 1;
                }
            }
            // R into h, thread c's column at h[ho + i * T + c]
            sync_cube();
            #[unroll]
            for i in 0..K {
                let mut x = col[i];
                if i >= kr {
                    x = F::new(0.0);
                }
                h[ho + i * T + c] = x;
            }
            // one-sided Jacobi, round-robin order (Brent and Luk): 8 disjoint pairs a round, 2 threads a pair
            let tol2 = F::cast_from(n as u32) * eps * eps;
            let pr = c / 2;
            let part = c % 2;
            let mut nsw: u32 = 0u32;
            let mut moved = true;
            // the plane's most rows: CUDA's sync shuffles hang unless all 32 threads reach them
            let other = plane_shuffle_xor(kr as u32, 16u32) as usize;
            let mut krp = kr;
            if other > krp {
                krp = other;
            }
            while moved && nsw < 60u32 {
                nsw += 1u32;
                sync_cube();
                for i in 0..krp {
                    let x = h[ho + i * T + c];
                    sq[qo + i] = ssum::<F>(x * x);
                }
                let mut mv = false;
                for rnd in 0..K - 1 {
                    // the circle: row 0 fixed, the others turning one place a round
                    let mut a = 0usize;
                    if pr > 0 {
                        a = 1 + (rnd + pr - 1) % (K - 1);
                    }
                    let b = 1 + (rnd + K - 1 - pr - 1) % (K - 1);
                    let mut i = a;
                    let mut j = b;
                    if b < a {
                        i = b;
                        j = a;
                    }
                    let ok = j < kr;
                    let mut pi = Array::<F>::new(8usize);
                    let mut qj = Array::<F>::new(8usize);
                    let mut g = F::new(0.0);
                    #[unroll]
                    for t in 0..8usize {
                        pi[t] = F::new(0.0);
                        qj[t] = F::new(0.0);
                        if ok {
                            pi[t] = h[ho + i * T + part + 2 * t];
                            qj[t] = h[ho + j * T + part + 2 * t];
                        }
                        g += pi[t] * qj[t];
                    }
                    let ga = g + plane_shuffle_xor(g, 1u32);
                    let mut al = F::new(0.0);
                    let mut be = F::new(0.0);
                    if ok {
                        al = sq[qo + i];
                        be = sq[qo + j];
                    }
                    let turn = ok && al > noise && be > noise && ga * ga > tol2 * al * be;
                    let mut ni = F::new(0.0);
                    let mut nj = F::new(0.0);
                    let mut tg = F::new(0.0);
                    if turn {
                        mv = true;
                        let d = be - al;
                        let g2 = F::new(2.0) * ga;
                        let rr = F::sqrt(d * d + g2 * g2);
                        let u = rr + F::abs(d);
                        let w = F::new(1.0) / F::sqrt(F::new(2.0) * rr * u);
                        let mut sg = g2;
                        if d < F::new(0.0) {
                            sg = -g2;
                        }
                        let cn = u * w;
                        let sn = sg * w;
                        #[unroll]
                        for t in 0..8usize {
                            let x = cn * pi[t] - sn * qj[t];
                            let y = sn * pi[t] + cn * qj[t];
                            h[ho + i * T + part + 2 * t] = x;
                            h[ho + j * T + part + 2 * t] = y;
                            ni += x * x;
                            nj += y * y;
                        }
                        tg = sg / u * ga;
                    }
                    ni += plane_shuffle_xor(ni, 1u32);
                    nj += plane_shuffle_xor(nj, 1u32);
                    if turn {
                        // a turn moves tan * ga between the norms; reread one where that cancels most of it
                        let ai = al - tg;
                        let bj = be + tg;
                        if ai < F::new(0.25) * al {
                            sq[qo + i] = ni;
                        } else {
                            sq[qo + i] = ai;
                        }
                        if bj < F::new(0.25) * be {
                            sq[qo + j] = nj;
                        } else {
                            sq[qo + j] = bj;
                        }
                    }
                    sync_cube();
                }
                moved = plane_any(mv);
            }
            // the rows by norm, descending (ties: the lower row), and how many are above rounding
            for i in 0..krp {
                let x = h[ho + i * T + c];
                sq[qo + i] = F::sqrt(ssum::<F>(x * x));
            }
            let tiny = F::sqrt(total) * eps;
            let mut kl = 0usize;
            let mut prefix = true;
            let mut first = 0u32;
            let mut taken = 0u32;
            for rr in 0..keep {
                let mut best = F::new(-1.0);
                let mut bi = 0u32;
                for i in 0..kr {
                    let bit = (taken >> (i as u32)) & 1u32;
                    if bit == 0u32 && sq[qo + i] > best {
                        best = sq[qo + i];
                        bi = i as u32;
                    }
                }
                let one = 1u32;
                taken = taken | (one << bi);
                ord[qo + rr] = bi;
                if rr == 0 {
                    first = bi;
                }
                if rr < kr && prefix && best > tiny {
                    kl += 1;
                } else {
                    prefix = false;
                }
            }
            if kl == 0 {
                kl = 1;
            }
            // V^T (keep x n) at sm[so..], then U S = a V at sm[so + K * K..]
            let mut i = c;
            while i < keep * n {
                sm[so + i] = F::new(0.0);
                i += W;
            }
            sync_cube();
            if c < n {
                for rr in 0..kl {
                    if rr < kr {
                        let o = ord[qo + rr] as usize;
                        let mut v = F::new(0.0);
                        if sq[qo + o] > F::new(0.0) {
                            v = h[ho + o * T + c] / sq[qo + o];
                        }
                        sm[so + rr * n + pid] = v;
                    }
                }
            }
            let mut zero = kr == 0;
            if !zero {
                zero = sq[qo + first as usize] == F::new(0.0);
            }
            if zero && c == 0 {
                sm[so] = F::new(1.0);
            }
            sync_cube();
            let mut i = c;
            while i < keep * n {
                mem[sd + i] = sm[so + i];
                i += W;
            }
            if c < m {
                #[unroll]
                for q in 0..K {
                    aux[q] = F::new(0.0);
                    if q < n {
                        aux[q] = mem[ss + c * n + q];
                    }
                }
                for rr in 0..keep {
                    let mut acc = F::new(0.0);
                    #[unroll]
                    for q in 0..K {
                        if q < n {
                            acc += aux[q] * sm[so + rr * n + q];
                        }
                    }
                    sm[so + K * K + c * keep + rr] = acc;
                }
            }
            sync_cube();
            #[unroll]
            for pass in 0..2usize {
                let row = c + pass * W;
                if row < 2 * lu {
                    #[unroll]
                    for z in 0..K {
                        aux[z] = F::new(0.0);
                        if z < m {
                            aux[z] = mem[us + row * m + z];
                        }
                    }
                    for j in 0..keep {
                        let mut acc = F::new(0.0);
                        #[unroll]
                        for z in 0..K {
                            if z < m {
                                acc += aux[z] * sm[so + K * K + z * keep + j];
                            }
                        }
                        mem[ud + row * keep + j] = acc;
                    }
                }
            }
            ip += 9;
        } else if op == RESCALE {
            let b = prog[ip + 1];
            let size = prog[ip + 2] as usize;
            let mut most = F::new(0.0);
            if b == NONE {
                most = F::abs(cs);
            } else {
                let at = base + b as usize * cap;
                let mut i = c;
                while i < size {
                    let x = F::abs(mem[at + i]);
                    if x > most {
                        most = x;
                    }
                    i += W;
                }
                most = smax::<F>(most);
            }
            if most > F::new(0.0) && (most > big || most < small) {
                let k = i32::cast_from(F::round(F::ln(most) / F::ln(F::new(2.0))));
                let f = pow2::<F>(-k);
                e += k;
                if b == NONE {
                    cs = cs * f;
                } else {
                    let at = base + b as usize * cap;
                    let mut i = c;
                    while i < size {
                        mem[at + i] = mem[at + i] * f;
                        i += W;
                    }
                }
            }
            ip += 3;
        } else if op == PIN {
            // pin site s (l x 2 x r) into its left (dir 0) or right (dir 1) neighbour, or the scalar (dir 2)
            let sb = base + prog[ip + 1] as usize * cap;
            let l = prog[ip + 2] as usize;
            let r = prog[ip + 3] as usize;
            let det = prog[ip + 4] as usize;
            let nbs = base + prog[ip + 5] as usize * cap;
            let nbd = base + prog[ip + 6] as usize * cap;
            let dir = prog[ip + 7];
            let nn = prog[ip + 8] as usize;
            let s = syn[shot * nd + det] as usize;
            if s == 1 {
                e -= boost[det];
            }
            let mut i = c;
            while i < l * r {
                let x = i / r;
                let y = i % r;
                sm[so + i] = mem[sb + (x * 2 + s) * r + y];
                i += W;
            }
            sync_cube();
            if dir == 0 {
                #[unroll]
                for pass in 0..2usize {
                    let row = c + pass * W;
                    if row < 2 * nn {
                        #[unroll]
                        for z in 0..K {
                            aux[z] = F::new(0.0);
                            if z < l {
                                aux[z] = mem[nbs + row * l + z];
                            }
                        }
                        for y in 0..r {
                            let mut acc = F::new(0.0);
                            #[unroll]
                            for z in 0..K {
                                if z < l {
                                    acc += aux[z] * sm[so + z * r + y];
                                }
                            }
                            mem[nbd + row * r + y] = acc;
                        }
                    }
                }
            } else if dir == 1 {
                let tn = 2 * nn;
                #[unroll]
                for pass in 0..2usize {
                    let cc = c + pass * W;
                    if cc < tn {
                        #[unroll]
                        for z in 0..K {
                            aux[z] = F::new(0.0);
                            if z < r {
                                aux[z] = mem[nbs + z * tn + cc];
                            }
                        }
                        for x in 0..l {
                            let mut acc = F::new(0.0);
                            #[unroll]
                            for z in 0..K {
                                if z < r {
                                    acc += sm[so + x * r + z] * aux[z];
                                }
                            }
                            mem[nbd + x * tn + cc] = acc;
                        }
                    }
                }
            } else {
                cs = cs * sm[so];
            }
            ip += 9;
        } else {
            // END: the scalar and the sites left, packed
            let n = prog[ip + 1] as usize;
            let o = shot * ow as usize;
            if c == 0 {
                out[o] = cs;
                oe[shot] = e;
            }
            let mut at = o + 1;
            for t in 0..n {
                let b = base + prog[ip + 2 + 2 * t] as usize * cap;
                let size = prog[ip + 3 + 2 * t] as usize;
                let mut i = c;
                while i < size {
                    out[at + i] = mem[b + i];
                    i += W;
                }
                at += size;
            }
            run = false;
        }
        sync_storage();
        sync_cube();
    }
}
