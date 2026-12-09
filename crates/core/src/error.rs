//! The two ways a core call fails. The glue maps them to Python.
use std::fmt;

#[derive(Debug, Clone, PartialEq)]
pub enum Error {
    /// The input is wrong: Python `ValueError` (`qliff.errors.QliffError`).
    Invalid(String),
    /// The input is fine but this path cannot run it: Python `qliff.errors.Unsupported`.
    Unsupported(String),
}

pub type Result<T> = std::result::Result<T, Error>;

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Invalid(m) | Error::Unsupported(m) => f.write_str(m),
        }
    }
}

impl std::error::Error for Error {}

/// "{name} must {rule}, got {value}": the one message shape (Python's `Check.fail`).
pub fn invalid<T>(name: &str, rule: &str, value: impl fmt::Debug) -> Result<T> {
    Err(Error::Invalid(format!("{name} must {rule}, got {value:?}.")))
}

pub fn unbuilt<T>(what: &str) -> Result<T> {
    Err(Error::Unsupported(format!("{what} is not built yet (qliff 1.0 skeleton).")))
}
