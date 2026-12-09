//! One flooding iteration's kernels (CubeCL), run in f64 with ldpc's arithmetic step for step.
//! Shot is the fast index (edge e of batch shot s at e * b + s); a thread is one (check or column, running shot).
use cubecl::prelude::*;

/// Words of per-shot state.
pub const ST: usize = 8;
/// 0 running, 1 converged, 2 stopped without converging, 3 never run
pub const DONE: usize = 0;
pub const IT: usize = 1;
/// Iteration whose check messages are in `snap`, NONE before the first.
pub const MARK: usize = 2;
pub const SKIP: usize = 3;
/// Flags: decision misses the syndrome; a check message changed; one differs from `snap`.
pub const BAD: usize = 4;
pub const MOVED: usize = 5;
pub const OFF: usize = 6;
pub const NONE: u32 = u32::MAX;
/// Bit-identical compare in floats: NaN meets NaN, -0 meets 0 (a zero's sign never reaches a decision).
#[cube]
fn same<F: Float>(a: F, b: F) -> bool {
    a == b || (a != a && b != b)
}

#[cube(launch)]
pub fn start<F: Float>(edge_col: &Array<u32>, llr0: &Array<F>, b2c: &mut Array<F>, b: u32) {
    let p = ABSOLUTE_POS;
    if p < b2c.len() {
        b2c[p] = llr0[edge_col[p / b as usize] as usize];
    }
}

#[cube(launch)]
pub fn checks<F: Float>(
    row_ptr: &Array<u32>,
    b2c: &Array<F>,
    c2b: &mut Array<F>,
    snap: &mut Array<F>,
    syn: &Array<u32>,
    act: &Array<u32>,
    st: &mut Array<u32>,
    na: u32,
    b: u32,
    #[comptime] deg: usize,
    #[comptime] min_sum: bool,
) {
    let na = na as usize;
    let b = b as usize;
    let p = ABSOLUTE_POS;
    if p >= na * (row_ptr.len() - 1) {
        terminate!();
    }
    let s = act[p % na] as usize;
    let i = p / na;
    let at = s * ST;
    if st[at + DONE] != 0 {
        terminate!();
    }
    let lo = row_ptr[i] as usize;
    let d = row_ptr[i + 1] as usize - lo;
    let it = st[at + IT];
    let skipped = st[at + SKIP] != 0;
    let cmp = st[at + MARK] != NONE && !skipped;
    let take = !skipped && it >= 15 && ((it + 1) & it) == 0;
    let odd = syn[i * b + s] != 0;
    let mut moved = false;
    let mut off = false;
    let mut pre = Array::<F>::new(deg);
    if min_sum {
        let mut total = odd as u32;
        let mut t = F::max_value();
        for k in 0..d {
            let x = b2c[(lo + k) * b + s];
            total += (x <= F::new(0.0)) as u32;
            pre[k] = t;
            let a = x.abs();
            if a < t {
                t = a;
            }
        }
        let mut t = F::max_value();
        for r in 0..d {
            let k = d - 1 - r;
            let e = (lo + k) * b + s;
            let x = b2c[e];
            let mag = if t < pre[k] { t } else { pre[k] };
            let msg = if ((total + (x <= F::new(0.0)) as u32) & 1) == 1 { -mag } else { mag };
            moved = moved || !same::<F>(msg, c2b[e]);
            if cmp {
                off = off || !same::<F>(msg, snap[e]);
            }
            if take {
                snap[e] = msg;
            }
            c2b[e] = msg;
            let a = x.abs();
            if a < t {
                t = a;
            }
        }
    } else {
        let mut th = Array::<F>::new(deg);
        let mut t = F::new(1.0);
        for k in 0..d {
            pre[k] = t;
            th[k] = (b2c[(lo + k) * b + s] / F::new(2.0)).tanh();
            t *= th[k];
        }
        let mut t = F::new(1.0);
        for r in 0..d {
            let k = d - 1 - r;
            let e = (lo + k) * b + s;
            let x = pre[k] * t;
            // ldpc's sign * ln(..): a negation, exact either way
            let lnr = ((F::new(1.0) + x) / (F::new(1.0) - x)).ln();
            let msg = if odd { -lnr } else { lnr };
            moved = moved || !same::<F>(msg, c2b[e]);
            if cmp {
                off = off || !same::<F>(msg, snap[e]);
            }
            if take {
                snap[e] = msg;
            }
            c2b[e] = msg;
            t *= th[k];
        }
    }
    // many threads raise a shot's flag: the same word, the same value
    if moved {
        st[at + MOVED] = 1;
    }
    if off {
        st[at + OFF] = 1;
    }
}

#[cube(launch)]
pub fn bits<F: Float>(
    col_ptr: &Array<u32>,
    col_edge: &Array<u32>,
    llr0: &Array<F>,
    c2b: &Array<F>,
    b2c: &mut Array<F>,
    llr: &mut Array<F>,
    act: &Array<u32>,
    st: &Array<u32>,
    na: u32,
    b: u32,
    #[comptime] deg: usize,
) {
    let na = na as usize;
    let b = b as usize;
    let p = ABSOLUTE_POS;
    if p >= na * (col_ptr.len() - 1) {
        terminate!();
    }
    let s = act[p % na] as usize;
    let j = p / na;
    if st[s * ST + DONE] != 0 {
        terminate!();
    }
    let lo = col_ptr[j] as usize;
    let d = col_ptr[j + 1] as usize - lo;
    let mut msg = Array::<F>::new(deg);
    let mut pre = Array::<F>::new(deg);
    let mut t = llr0[j];
    for k in 0..d {
        msg[k] = c2b[col_edge[lo + k] as usize * b + s];
        pre[k] = t;
        t += msg[k];
    }
    llr[j * b + s] = t;
    let mut t = F::new(0.0);
    for r in 0..d {
        let k = d - 1 - r;
        let e = col_edge[lo + k] as usize * b + s;
        b2c[e] = pre[k] + t;
        t += msg[k];
    }
}

/// Raises BAD where the decision (llr <= 0) misses a syndrome bit.
#[cube(launch)]
pub fn verify<F: Float>(row_ptr: &Array<u32>, edge_col: &Array<u32>, llr: &Array<F>, syn: &Array<u32>, act: &Array<u32>, st: &mut Array<u32>, na: u32, b: u32) {
    let na = na as usize;
    let b = b as usize;
    let p = ABSOLUTE_POS;
    if p >= na * (row_ptr.len() - 1) {
        terminate!();
    }
    let s = act[p % na] as usize;
    let i = p / na;
    if st[s * ST + DONE] != 0 {
        terminate!();
    }
    let mut par = syn[i * b + s];
    for e in row_ptr[i] as usize..row_ptr[i + 1] as usize {
        par ^= (llr[edge_col[e] as usize * b + s] <= F::new(0.0)) as u32;
    }
    if par != 0 {
        st[s * ST + BAD] = 1;
    }
}

#[cube(launch)]
pub fn step(act: &Array<u32>, st: &mut Array<u32>, na: u32, max_iter: u32) {
    let a = ABSOLUTE_POS;
    if a >= na as usize {
        terminate!();
    }
    let at = act[a] as usize * ST;
    if st[at + DONE] != 0 {
        terminate!();
    }
    // all reads before all writes: CubeCL 0.10 miscompiled `if ok { 1u32 } else { 2u32 }` when interleaved
    let ok = st[at + BAD] == 0;
    let same = st[at + MOVED] == 0;
    let off = st[at + OFF] != 0;
    let mark = st[at + MARK];
    let mut skip = st[at + SKIP];
    let mut it = st[at + IT];
    let stop = ok || (same && it > 0);
    let mut new_mark = mark;
    if !stop {
        if mark != NONE && skip == 0 && !off {
            let period = it - mark;
            it += (max_iter - 1 - it) / period * period;
            skip = 1;
        }
        if skip == 0 && it >= 15 && ((it + 1) & it) == 0 {
            new_mark = it;
        }
        it += 1;
    }
    st[at + IT] = it;
    st[at + MARK] = new_mark;
    st[at + SKIP] = skip;
    st[at + BAD] = 0;
    st[at + MOVED] = 0;
    st[at + OFF] = 0;
    if stop || it >= max_iter {
        // 1 converged, 2 not
        st[at + DONE] = 2 - ok as u32;
    }
}

/// Per observable and shot: decision parity, and q = prod tanh(llr / 2) (the host takes its logit).
#[cube(launch)]
pub fn observe<F: Float>(obs_ptr: &Array<u32>, obs_col: &Array<u32>, llr: &Array<F>, par: &mut Array<u32>, q: &mut Array<F>, b: u32) {
    let b = b as usize;
    let p = ABSOLUTE_POS;
    if p >= par.len() {
        terminate!();
    }
    let s = p % b;
    let o = p / b;
    let mut x = 0u32;
    let mut t = F::new(1.0);
    for k in obs_ptr[o] as usize..obs_ptr[o + 1] as usize {
        let l = llr[obs_col[k] as usize * b + s];
        x ^= (l <= F::new(0.0)) as u32;
        t *= (l / F::new(2.0)).tanh();
    }
    par[p] = x;
    q[p] = t;
}

/// Log-ratios of the picked shots, shot-major.
#[cube(launch)]
pub fn gather<F: Float>(llr: &Array<F>, pick: &Array<u32>, out: &mut Array<F>, n: u32, b: u32) {
    let n = n as usize;
    let p = ABSOLUTE_POS;
    if p >= out.len() {
        terminate!();
    }
    out[p] = llr[(p % n) * b as usize + pick[p / n] as usize];
}

/// Rows of a shot-minor array, picked shots only.
#[cube(launch)]
pub fn pack<T: Numeric>(src: &Array<T>, pick: &Array<u32>, dst: &mut Array<T>, b: u32) {
    let p = ABSOLUTE_POS;
    if p >= dst.len() {
        terminate!();
    }
    let na = pick.len();
    dst[p] = src[(p / na) * b as usize + pick[p % na] as usize];
}
