//! `Kept`: what a crate worked out about a program, kept for the next call (and shared across programs `alike`).
use crate::error::Result;
use std::any::Any;
use std::sync::{Arc, Mutex};

/// A few values, each found again by its type and a test of the caller's.
#[derive(Default)]
pub struct Kept(Mutex<Vec<Arc<dyn Any + Send + Sync>>>);

impl Kept {
    /// The kept `T` that `fits`, else `make()`, kept; the lock is held meanwhile, so `make` must not use this `Kept`.
    // A linear scan that never drops: a handful of plans per program. Cap it if something keeps one per call.
    pub fn get<T: Any + Send + Sync>(&self, fits: impl Fn(&T) -> bool, make: impl FnOnce() -> Result<T>) -> Result<Arc<T>> {
        let mut kept = self.0.lock().unwrap_or_else(|e| e.into_inner());
        for k in kept.iter() {
            if let Ok(found) = k.clone().downcast::<T>() {
                if fits(&found) {
                    return Ok(found);
                }
            }
        }
        let made = Arc::new(make()?);
        kept.push(made.clone());
        Ok(made)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::error::Error;

    #[test]
    fn made_once_by_type_and_test() {
        let kept = Kept::default();
        let a = kept.get(|x: &u32| *x == 1, || Ok(1u32)).unwrap();
        let again = kept.get(|x: &u32| *x == 1, || panic!("made twice")).unwrap();
        assert!(Arc::ptr_eq(&a, &again));
        assert_eq!(*kept.get(|x: &u32| *x == 2, || Ok(2u32)).unwrap(), 2);
        assert_eq!(*kept.get(|_: &u8| true, || Ok(7u8)).unwrap(), 7);
        assert!(kept.get(|_: &i8| true, || Err::<i8, _>(Error::Invalid("no".into()))).is_err());
        assert_eq!(*kept.get(|_: &i8| true, || Ok(3i8)).unwrap(), 3);
    }
}
