//! Random numbers and the seed rules every sampler shares.
use rayon::prelude::*;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

static COUNTER: AtomicU64 = AtomicU64::new(0);

pub const GOLDEN: u64 = 0x9E37_79B9_7F4A_7C15;

// Shots per random unit of the frame path: each unit has its own streams, so bits ignore block size and threads.
pub const UNIT: usize = 64;
// The legacy frame sampler's chunk (`legacy.rs`); its bits follow it.
pub const FRAME_CHUNK: usize = 1024;
// Most shots per task on the tableau path; a grain only, as each shot has its own streams.
pub const SHOT_CHUNK: usize = 32;
pub const DECODE_CHUNK: usize = 256;

pub fn splitmix_finalize(z: u64) -> u64 {
    let z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    let z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

// splitmix64; not crypto.
#[derive(Clone, Copy)]
pub struct Rng {
    s: u64,
}

impl Rng {
    pub fn new(seed: u64) -> Self {
        Rng { s: seed }
    }

    #[inline]
    pub fn next_u64(&mut self) -> u64 {
        self.s = self.s.wrapping_add(GOLDEN);
        splitmix_finalize(self.s)
    }

    #[inline]
    pub fn next_bool(&mut self) -> bool {
        self.next_u64() >> 63 == 1
    }

    // top 53 bits -> uniform in [0, 1)
    #[inline]
    pub fn next_f64(&mut self) -> f64 {
        (self.next_u64() >> 11) as f64 / ((1u64 << 53) as f64)
    }
}

// Coin and noise seeds of unit `u`, keyed by its number alone, as Philox keys a stream by a counter.
pub fn unit_seeds(seed: u64, u: usize) -> (u64, u64) {
    // A plain `seed + GOLDEN` would give unit 0's noise seed to unit 1's coin for a seed sharing no bit with GOLDEN.
    let noise = splitmix_finalize(seed ^ GOLDEN);
    let mix = |base: u64| splitmix_finalize(base ^ (u as u64).wrapping_mul(GOLDEN));
    (mix(seed), mix(noise))
}

// f(shots, coin, noise) per chunk c on `unit_seeds(seed, c)`, in order; the legacy samplers' bits follow the chunk.
pub fn par_shots<T: Send>(
    shots: usize,
    chunk: usize,
    seed: u64,
    f: impl Fn(usize, u64, u64) -> T + Sync,
) -> Vec<T> {
    let one = |c: usize| {
        let (coin, noise) = unit_seeds(seed, c);
        f((shots - c * chunk).min(chunk), coin, noise)
    };
    if shots <= chunk {
        // On the caller: a trip into the pool costs more than a few shots of a small circuit.
        return (0..shots.div_ceil(chunk)).map(one).collect();
    }
    (0..shots.div_ceil(chunk)).into_par_iter().map(one).collect()
}

pub fn entropy_seed() -> u64 {
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos() as u64)
        .unwrap_or(0x1234_5678);
    nanos ^ COUNTER.fetch_add(1, Ordering::Relaxed).wrapping_mul(GOLDEN)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashSet;

    #[test]
    fn chunk_seeds_never_collide() {
        for seed in [0u64, 1, 2, 8, 10, 32, 34, 40, 0x6000_0000_0000_0000, u64::MAX] {
            let seeds = par_shots(64 * 4, 4, seed, |n, coin, noise| (n, coin, noise));
            assert!(seeds.len() == 64 && seeds.iter().all(|s| s.0 == 4));
            let all: HashSet<u64> = seeds.iter().flat_map(|s| [s.1, s.2]).collect();
            assert_eq!(all.len(), 128, "seed {seed:#x}");
            assert_eq!(par_shots(9, 4, seed, |n, coin, noise| (n, coin, noise)), [seeds[0], seeds[1], (1, seeds[2].1, seeds[2].2)]);
        }
    }
}
