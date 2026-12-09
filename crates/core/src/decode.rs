//! The decoder interface: a batch of syndromes in, a prediction per observable out, logits where the decoder has them.
use crate::bits::{BitMat, BitRows};
use crate::error::{invalid, Result};
use crate::rng::DECODE_CHUNK;
use rayon::prelude::*;

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Decoded {
    /// (shots, observables): 1 where the decoder says the observable flipped.
    pub predictions: BitMat,
    /// Empty, or shot-major `shots * observables` logits log P(flipped | syndrome) - log P(not); positive is a flip.
    pub logits: Vec<f32>,
}

/// Every built-in decoder, built once from a `Dem`; `&self` so batches and shots decode in parallel.
pub trait Decoder: Send + Sync {
    fn n_detectors(&self) -> usize;
    fn n_observables(&self) -> usize;
    /// `syndromes`: (shots, n_detectors) detection events.
    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded>;
}

/// Runs `f(scratch, fired, prediction, logits)` per shot in parallel, in order: `fired` ascending, `prediction`
/// the zeroed row (bit o = observable o), `logits` a slot per observable when `soft`; chunks follow the batch size.
pub fn per_shot<S, I, F>(syndromes: BitRows<'_>, n_detectors: usize, n_obs: usize, soft: bool, init: I, f: F) -> Result<Decoded>
where
    I: Fn() -> S + Sync + Send,
    F: Fn(&mut S, &[u32], &mut [u8], &mut [f32]) -> Result<()> + Sync + Send,
{
    if syndromes.bits != n_detectors {
        return invalid("syndromes", &format!("have {n_detectors} detectors"), syndromes.bits);
    }
    let shots = syndromes.rows;
    let ow = n_obs.div_ceil(8);
    let nl = if soft { n_obs } else { 0 };
    // About 512 chunks: on 96 threads bp's uneven shots reach 12x with 65 chunks, 19x with 572; 2000 cost mwpm 40%.
    let size = (shots / 512).clamp(1, DECODE_CHUNK);
    let chunks: Vec<usize> = (0..shots.div_ceil(size)).collect();
    let parts: Result<Vec<(Vec<u8>, Vec<f32>)>> = chunks
        .par_iter()
        .map_init(
            || (init(), Vec::<u32>::new()),
            |(scratch, fired), &c| {
                let (lo, hi) = (c * size, ((c + 1) * size).min(shots));
                let mut pred = vec![0u8; (hi - lo) * ow];
                let mut logit = vec![0f32; (hi - lo) * nl];
                for s in lo..hi {
                    fired.clear();
                    syndromes.ones(s, fired);
                    let i = s - lo;
                    f(scratch, fired, &mut pred[i * ow..(i + 1) * ow], &mut logit[i * nl..(i + 1) * nl])?;
                }
                Ok((pred, logit))
            },
        )
        .collect();
    let mut out = Decoded { predictions: BitMat { data: Vec::with_capacity(shots * ow), rows: shots, bits: n_obs }, logits: Vec::new() };
    for (pred, logit) in parts? {
        out.predictions.data.extend_from_slice(&pred);
        out.logits.extend_from_slice(&logit);
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn per_shot_keeps_order_and_shape() {
        let shots = 3 * DECODE_CHUNK + 5;
        let mut syn = BitMat::zeros(shots, 10);
        for s in 0..shots {
            for j in 0..(s % 4) {
                syn.set(s, j, true);
            }
        }
        let out = per_shot(syn.as_rows(), 10, 1, true, || (), |_, fired, pred, logit| {
            pred[0] = (fired.len() & 1) as u8;
            logit[0] = fired.len() as f32;
            Ok(())
        })
        .unwrap();
        assert_eq!((out.predictions.rows, out.logits.len()), (shots, shots));
        assert!((0..shots).all(|s| out.predictions.get(s, 0) == ((s % 4) & 1 == 1) && out.logits[s] == (s % 4) as f32));
        assert!(per_shot(syn.as_rows(), 9, 1, false, || (), |_, _, _, _| Ok(())).is_err());
    }
}
