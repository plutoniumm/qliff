//! Counts a fit reads off packed sampled tables: the shots in which a parity of some columns is odd,
//! and each shot's detection events per tick.
use qliff_core::bits::width;
use qliff_core::tableau::transpose64;
use rayon::prelude::*;

/// Shot-major packed rows as columns of 64-shot words: word i of column j holds shots 64 i .. 64 i + 63.
pub fn columns(table: &[u8], shots: usize, bits: usize) -> Vec<u64> {
    let (w, sw) = (width(bits), shots.div_ceil(64));
    let mut out = vec![0u64; bits * sw];
    out.par_chunks_mut(64 * sw.max(1)).enumerate().for_each(|(k, part)| {
        let j0 = 64 * k;
        for i in 0..sw {
            let (mut blk, at, n) = ([0u64; 64], j0 / 8, (w - j0 / 8).min(8));
            for (b, word) in blk.iter_mut().enumerate().take((shots - 64 * i).min(64)) {
                let mut bytes = [0u8; 8];
                bytes[..n].copy_from_slice(&table[(64 * i + b) * w + at..][..n]);
                *word = u64::from_le_bytes(bytes);
            }
            transpose64(&mut blk);
            for (c, &word) in blk.iter().enumerate().take((bits - j0).min(64)) {
                part[c * sw + i] = word;
            }
        }
    });
    out
}

/// Per CSR set of columns, the (weighted) shots where its parity is odd and where none of its columns is
/// `lost`, in total and per block `edges[b] .. edges[b + 1]`.
#[allow(clippy::type_complexity)]
pub fn parities(cols: &[u64], lost: Option<&[u64]>, shots: usize, ptr: &[u32], idx: &[u32], weights: Option<&[f64]>, edges: &[usize]) -> (Vec<f64>, Vec<f64>, Vec<f64>, Vec<f64>) {
    let sw = shots.div_ceil(64);
    let blocks = edges.len().saturating_sub(1);
    let whole = [0, shots];
    let edges = if blocks > 0 { edges } else { &whole[..] };
    let rows: Vec<(f64, f64, Vec<f64>, Vec<f64>)> = ptr
        .par_windows(2)
        .map(|r| {
            let (mut odd, mut miss) = (vec![0u64; sw], vec![0u64; sw]);
            for &j in &idx[r[0] as usize..r[1] as usize] {
                let j = j as usize;
                odd.iter_mut().zip(&cols[j * sw..(j + 1) * sw]).for_each(|(a, b)| *a ^= b);
                if let Some(l) = lost {
                    miss.iter_mut().zip(&l[j * sw..(j + 1) * sw]).for_each(|(a, b)| *a |= b);
                }
            }
            odd.iter_mut().zip(&miss).for_each(|(a, m)| *a &= !m);
            let (mut ob, mut rb) = (Vec::with_capacity(edges.len() - 1), Vec::with_capacity(edges.len() - 1));
            for e in edges.windows(2) {
                let (lo, hi) = (e[0] / 64, e[1].div_ceil(64));
                match weights {
                    None => {
                        ob.push(ones(e[0], e[1], |i| odd[i]) as f64);
                        rb.push((e[1] - e[0]) as u64 as f64 - ones(e[0], e[1], |i| miss[i]) as f64);
                    }
                    Some(w) => {
                        let sum = |v: &[u64]| -> f64 {
                            let mut t = 0.0;
                            for (i, &x) in v[lo..hi].iter().enumerate() {
                                let mut x = x & inside(lo + i, e[0], e[1]);
                                while x != 0 {
                                    t += w[(lo + i) * 64 + x.trailing_zeros() as usize];
                                    x &= x - 1;
                                }
                            }
                            t
                        };
                        ob.push(sum(&odd));
                        rb.push(w[e[0]..e[1]].iter().sum::<f64>() - sum(&miss));
                    }
                }
            }
            (ob.iter().sum(), rb.iter().sum(), ob, rb)
        })
        .collect();
    let mut out = (Vec::with_capacity(rows.len()), Vec::with_capacity(rows.len()), Vec::new(), Vec::new());
    for (o, r, ob, rb) in rows {
        out.0.push(o);
        out.1.push(r);
        if blocks > 0 {
            out.2.extend(ob);
            out.3.extend(rb);
        }
    }
    out
}

/// Per pair (`ci[p]`, `cj[p]`) and block, the shots where both columns are 1; (j, j) counts column j.
pub fn pairs(cols: &[u64], shots: usize, ci: &[u32], cj: &[u32], edges: &[usize]) -> Vec<u64> {
    let whole = [0, shots];
    let edges = if edges.len() > 1 { edges } else { &whole[..] };
    let sw = shots.div_ceil(64);
    ci.par_iter()
        .zip(cj)
        .flat_map_iter(|(&a, &b)| {
            let (a, b) = (&cols[a as usize * sw..][..sw], &cols[b as usize * sw..][..sw]);
            edges.windows(2).map(move |e| ones(e[0], e[1], |i| a[i] & b[i]))
        })
        .collect()
}

/// Set bits of `word(i)` over shots lo..hi, shot s being bit s % 64 of word s / 64.
fn ones(lo: usize, hi: usize, word: impl Fn(usize) -> u64) -> u64 {
    if lo >= hi {
        return 0;
    }
    let (a, b) = (lo / 64, (hi - 1) / 64);
    if a == b {
        return (word(a) & inside(a, lo, hi)).count_ones() as u64;
    }
    let mid: u64 = (a + 1..b).map(|i| word(i).count_ones() as u64).sum();
    (word(a) & inside(a, lo, hi)).count_ones() as u64 + mid + (word(b) & inside(b, lo, hi)).count_ones() as u64
}

fn inside(i: usize, lo: usize, hi: usize) -> u64 {
    let (a, b) = (lo.max(i * 64).min((i + 1) * 64) - i * 64, hi.max(i * 64).min((i + 1) * 64) - i * 64);
    if a >= b {
        0
    } else {
        (u64::MAX >> (64 - (b - a))) << a
    }
}

/// Each shot's set bits per tick, `tick[j]` being column j's; shots x ticks, shot-major.
pub fn ticks(table: &[u8], shots: usize, bits: usize, tick: &[u32], ticks: usize) -> Vec<u32> {
    let w = width(bits);
    let mut out = vec![0u32; shots * ticks];
    out.par_chunks_mut(ticks.max(1)).zip(table.par_chunks(w.max(1))).for_each(|(row, bytes)| {
        for (k, &byte) in bytes.iter().enumerate() {
            let mut b = byte;
            while b != 0 {
                row[tick[8 * k + b.trailing_zeros() as usize] as usize] += 1;
                b &= b - 1;
            }
        }
    });
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::rng::Rng;

    #[test]
    fn counts_are_the_brute_force_counts() {
        let (shots, bits) = (1000, 70);
        let mut rng = Rng::new(7);
        let bit: Vec<Vec<bool>> = (0..shots).map(|_| (0..bits).map(|_| rng.next_f64() < 0.1).collect()).collect();
        let gone: Vec<Vec<bool>> = (0..shots).map(|_| (0..bits).map(|_| rng.next_f64() < 0.02).collect()).collect();
        let pack = |m: &Vec<Vec<bool>>| -> Vec<u8> {
            let w = width(bits);
            let mut t = vec![0u8; shots * w];
            for (s, row) in m.iter().enumerate() {
                for (j, &b) in row.iter().enumerate() {
                    t[s * w + j / 8] |= (b as u8) << (j % 8);
                }
            }
            t
        };
        let (cols, lost) = (columns(&pack(&bit), shots, bits), columns(&pack(&gone), shots, bits));
        let sets: Vec<Vec<u32>> = vec![vec![0], vec![3, 69], vec![1, 2, 64, 65], vec![]];
        let mut ptr = vec![0u32];
        sets.iter().for_each(|s| ptr.push(ptr.last().unwrap() + s.len() as u32));
        let idx: Vec<u32> = sets.concat();
        let weights: Vec<f64> = (0..shots).map(|s| 1.0 - 2.0 * (s % 3 == 0) as u8 as f64 * 0.7).collect();
        let edges = [0, 300, 641, shots]; // unaligned, so blocks cut words at both ends
        for w in [None, Some(&weights[..])] {
            let (odd, read, odd_b, read_b) = parities(&cols, Some(&lost), shots, &ptr, &idx, w, &edges);
            for (r, set) in sets.iter().enumerate() {
                for b in 0..3 {
                    let (mut o, mut n) = (0.0, 0.0);
                    for s in edges[b]..edges[b + 1] {
                        let ws = w.map_or(1.0, |w| w[s]);
                        if set.iter().any(|&j| gone[s][j as usize]) {
                            continue;
                        }
                        n += ws;
                        if set.iter().filter(|&&j| bit[s][j as usize]).count() % 2 == 1 {
                            o += ws;
                        }
                    }
                    assert!((odd_b[r * 3 + b] - o).abs() < 1e-9 && (read_b[r * 3 + b] - n).abs() < 1e-9, "set {set:?} block {b}");
                }
                assert!((odd[r] - (0..3).map(|b| odd_b[r * 3 + b]).sum::<f64>()).abs() < 1e-9 && read[r] > 0.0);
            }
        }
        let tick: Vec<u32> = (0..bits as u32).map(|j| j % 4).collect();
        let per = ticks(&pack(&bit), shots, bits, &tick, 4);
        for s in 0..shots {
            for t in 0..4 {
                assert_eq!(per[s * 4 + t] as usize, (0..bits).filter(|&j| j % 4 == t && bit[s][j]).count());
            }
        }
    }

    #[test]
    fn pairs_are_the_brute_force_counts() {
        let (shots, bits) = (5000, 90);
        let mut rng = Rng::new(3);
        let bit: Vec<Vec<bool>> = (0..shots).map(|_| (0..bits).map(|_| rng.next_f64() < 0.2).collect()).collect();
        let w = width(bits);
        let mut t = vec![0u8; shots * w];
        for (s, row) in bit.iter().enumerate() {
            for (j, &b) in row.iter().enumerate() {
                t[s * w + j / 8] |= (b as u8) << (j % 8);
            }
        }
        let cols = columns(&t, shots, bits);
        let (ci, cj): (Vec<u32>, Vec<u32>) = (0..bits as u32).flat_map(|a| (a..bits as u32).map(move |b| (a, b))).unzip();
        let edges = [0, 1024, 2048, shots];
        let n = pairs(&cols, shots, &ci, &cj, &edges);
        for (p, (&a, &b)) in ci.iter().zip(&cj).enumerate() {
            for k in 0..3 {
                let want = (edges[k]..edges[k + 1]).filter(|&s| bit[s][a as usize] && bit[s][b as usize]).count() as u64;
                assert_eq!(n[p * 3 + k], want, "pair {a} {b} block {k}");
            }
        }
    }
}
