use crate::{Bad, Reader, Wire};

/// Seeded random numbers (SplitMix64). One for each purpose, stored in the save.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rng(u64);

impl Rng {
    pub fn new(seed: u64, purpose: &str) -> Self {
        let mut bytes = seed.to_le_bytes().to_vec();
        bytes.extend_from_slice(purpose.as_bytes());
        let mut first = [0; 8];
        first.copy_from_slice(&crate::hash32(&bytes)[..8]);
        Self(u64::from_le_bytes(first))
    }

    pub fn next_u64(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }

    /// A number from 0 to n-1. `n` must not be 0.
    pub fn below(&mut self, n: u64) -> u64 {
        ((u128::from(self.next_u64()) * u128::from(n)) >> 64) as u64
    }
}

impl Wire for Rng {
    fn put(&self, out: &mut Vec<u8>) {
        self.0.put(out);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self(u64::get(r)?))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn never_changes() {
        // These numbers are part of every save. If this test fails, old worlds would differ.
        let mut a = Rng::new(7, "loot");
        let got: Vec<u64> = (0..4).map(|_| a.below(1000)).collect();
        assert_eq!(got, GOLDEN);
        assert_ne!(Rng::new(7, "loot"), Rng::new(7, "animals"));
    }
    const GOLDEN: [u64; 4] = [180, 108, 963, 278];
}
