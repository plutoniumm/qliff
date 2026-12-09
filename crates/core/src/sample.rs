//! What a sampler is asked for and hands back, shared by crates/frame and crates/shot.
use crate::bits::BitMat;

/// Which arrays to make. A table not asked for comes back with zero rows.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Want {
    pub records: bool,
    pub detectors: bool,
    pub observables: bool,
    pub truth: bool,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Raw {
    /// (shots, n_records)
    pub records: BitMat,
    /// (shots, n_detectors): detection events, the noiseless parity already folded in.
    pub detectors: BitMat,
    /// (shots, n_observables): observable flips.
    pub observables: BitMat,
    /// Empty when every weight is 1, else one signed weight per shot.
    pub weights: Vec<f64>,
    /// The frame path with atom loss: (shots, n_records), the records flagged lost; empty without.
    pub lost: BitMat,
    pub truth: Option<Truth>,
    /// Shots the fast path could not make exactly, with their faults (CSR, as in `Truth`), to replay on the shot path.
    pub redo: Vec<u32>,
    pub redo_ptr: Vec<u64>,
    pub redo_faults: Vec<[u32; 2]>,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Truth {
    /// Fault range of each shot in `faults`: `[shots + 1]`.
    pub fault_ptr: Vec<u64>,
    /// `[site ordinal, branch]` of every fired branch, in circuit order; `branch` counts non-identity branches from 0.
    pub faults: Vec<[u32; 2]>,
    /// Pauli frame at every mark, row `shot * n_marks + mark`: bit q is the X (`fx`) or Z (`fz`) part on q of the fired
    /// Paulis pushed to that mark (a reset clears the qubit; random-outcome kicks are left out).
    pub fx: BitMat,
    pub fz: BitMat,
    /// `[shot, qubit, op where it leaked, op where it came back or u64::MAX]`.
    pub leaks: Vec<[u64; 4]>,
    /// `shots * n_marks * n_chains` bytes: every hidden chain's state at every mark.
    pub states: Vec<u8>,
    /// Shots the frame does not tell whole: a leak, reset or signed branch, or a conditioned gate after a fault.
    pub lost: Vec<u32>,
    /// `[shot, record]` of every record flip that fired (`readouts`), by shot then record.
    pub flips: Vec<[u32; 2]>,
}
