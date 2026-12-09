//! Arrays as little-endian bytes across the Python boundary (Python side: `qliff._abi`).
use crate::error::{invalid, Result};

pub trait Le: Copy + Default {
    const SIZE: usize;
    fn read(b: &[u8]) -> Self;
    fn write(self, out: &mut Vec<u8>);
}

macro_rules! le {
    ($($t:ty),*) => {$(
        impl Le for $t {
            const SIZE: usize = std::mem::size_of::<$t>();
            #[inline]
            fn read(b: &[u8]) -> Self {
                <$t>::from_le_bytes(b.try_into().unwrap())
            }
            #[inline]
            fn write(self, out: &mut Vec<u8>) {
                out.extend_from_slice(&self.to_le_bytes());
            }
        }
    )*};
}
le!(u8, u32, u64, i32, i64, f32, f64);

pub fn unpack<T: Le>(name: &str, b: &[u8]) -> Result<Vec<T>> {
    if b.len() % T::SIZE != 0 {
        return invalid(name, &format!("be whole {}-byte values", T::SIZE), b.len());
    }
    Ok(b.chunks_exact(T::SIZE).map(T::read).collect())
}

pub fn unpack_rows<T: Le, const N: usize>(name: &str, b: &[u8]) -> Result<Vec<[T; N]>> {
    if b.len() % (T::SIZE * N) != 0 {
        return invalid(name, &format!("be whole rows of {N} values"), b.len());
    }
    Ok(b.chunks_exact(T::SIZE * N)
        .map(|r| {
            let mut row = [T::default(); N];
            for (x, c) in row.iter_mut().zip(r.chunks_exact(T::SIZE)) {
                *x = T::read(c);
            }
            row
        })
        .collect())
}

pub fn pack<T: Le>(v: &[T]) -> Vec<u8> {
    let mut out = Vec::with_capacity(v.len() * T::SIZE);
    v.iter().for_each(|x| x.write(&mut out));
    out
}

pub fn pack_rows<T: Le, const N: usize>(v: &[[T; N]]) -> Vec<u8> {
    let mut out = Vec::with_capacity(v.len() * N * T::SIZE);
    v.iter().flatten().for_each(|x| x.write(&mut out));
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn round_trip() {
        let v = vec![[1u32, 2], [3, u32::MAX]];
        assert_eq!(unpack_rows::<u32, 2>("v", &pack_rows(&v)).unwrap(), v);
        assert_eq!(unpack::<f64>("w", &pack(&[0.5f64, -1.0])).unwrap(), vec![0.5, -1.0]);
        assert!(unpack::<u32>("x", &[0u8; 5]).is_err());
    }
}
