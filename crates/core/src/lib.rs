//! qliff-core: the tableau engines and shared types every qliff Rust package builds on.
pub mod bits;
pub mod device;
pub mod decode;
pub mod dem;
pub mod error;
#[cfg(feature = "gpu")]
pub mod gpu;
pub mod keep;
pub mod lower;
pub mod program;
pub mod rng;
pub mod sample;
pub mod tableau;
pub mod wire;

pub use bits::{BitMat, BitRows};
pub use decode::{Decoded, Decoder};
pub use dem::Dem;
pub use error::{Error, Result};
pub use keep::Kept;
pub use program::Program;
