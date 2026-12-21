//! One byte encoding for hashes, saves, snapshots and messages.
//! Numbers take as few bytes as they need; every value has exactly one encoding.

use std::collections::{BTreeMap, BTreeSet, VecDeque};

/// Why some bytes could not be read.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Bad {
    /// The bytes ended too early.
    Short,
    /// A value outside its range, or an unknown tag.
    Value,
    /// Bytes were left over.
    Long,
}

impl std::fmt::Display for Bad {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(match self {
            Bad::Short => "the data ends too early",
            Bad::Value => "the data holds a value that is not allowed",
            Bad::Long => "the data goes on after its end",
        })
    }
}

impl std::error::Error for Bad {}

pub trait Wire: Sized {
    fn put(&self, out: &mut Vec<u8>);
    fn get(r: &mut Reader) -> Result<Self, Bad>;

    fn to_bytes(&self) -> Vec<u8> {
        let mut out = Vec::new();
        self.put(&mut out);
        out
    }

    /// Reads one value and insists that nothing follows it.
    fn from_bytes(bytes: &[u8]) -> Result<Self, Bad> {
        let mut r = Reader::new(bytes);
        let value = Self::get(&mut r)?;
        r.end()?;
        Ok(value)
    }
}

pub struct Reader<'a> {
    rest: &'a [u8],
    names: Option<&'a Renumber>,
}

/// For reading a save made with other content: for each kind of content id, what the
/// save's number is today. `None` for things that no longer exist.
#[derive(Clone, Default, Debug)]
pub struct Renumber(pub BTreeMap<u8, Vec<Option<u16>>>);

impl<'a> Reader<'a> {
    pub fn new(bytes: &'a [u8]) -> Self {
        Self { rest: bytes, names: None }
    }

    /// Reads content ids as `names` says.
    pub fn renumbered(bytes: &'a [u8], names: &'a Renumber) -> Self {
        Self { rest: bytes, names: Some(names) }
    }

    /// Today's number of a content id.
    pub fn content_id(&self, kind: u8, number: u16) -> Result<u16, Bad> {
        let Some(names) = self.names else { return Ok(number) };
        let today = names.0.get(&kind).and_then(|k| k.get(usize::from(number)));
        today.copied().flatten().ok_or(Bad::Value)
    }

    pub fn left(&self) -> usize {
        self.rest.len()
    }

    pub fn end(&self) -> Result<(), Bad> {
        if self.rest.is_empty() {
            Ok(())
        } else {
            Err(Bad::Long)
        }
    }

    pub fn bytes(&mut self, n: usize) -> Result<&'a [u8], Bad> {
        if n > self.rest.len() {
            return Err(Bad::Short);
        }
        let (a, b) = self.rest.split_at(n);
        self.rest = b;
        Ok(a)
    }

    pub fn array<const N: usize>(&mut self) -> Result<[u8; N], Bad> {
        let mut a = [0; N];
        a.copy_from_slice(self.bytes(N)?);
        Ok(a)
    }

    pub fn byte(&mut self) -> Result<u8, Bad> {
        Ok(self.bytes(1)?[0])
    }

    /// Reads a length. Every entry takes at least one byte, so a length can never be
    /// larger than what is left: a forged one can't make us reserve much memory.
    pub fn length(&mut self) -> Result<usize, Bad> {
        let n = u64::get(self)?;
        if n > self.rest.len() as u64 {
            return Err(Bad::Short);
        }
        Ok(n as usize)
    }
}

impl Wire for u64 {
    fn put(&self, out: &mut Vec<u8>) {
        let mut x = *self;
        while x >= 128 {
            out.push(x as u8 | 128);
            x >>= 7;
        }
        out.push(x as u8);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let mut x = 0u64;
        for i in 0..10 {
            let b = r.byte()?;
            // The tenth byte holds one bit; a last byte of zero would be a second encoding.
            if (i == 9 && b > 1) || (i > 0 && b == 0) {
                return Err(Bad::Value);
            }
            x |= u64::from(b & 127) << (7 * i);
            if b < 128 {
                return Ok(x);
            }
        }
        Err(Bad::Value)
    }
}

impl Wire for i64 {
    fn put(&self, out: &mut Vec<u8>) {
        (((*self << 1) ^ (*self >> 63)) as u64).put(out);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let x = u64::get(r)?;
        Ok((x >> 1) as i64 ^ -((x & 1) as i64))
    }
}

macro_rules! smaller {
    ($($t:ty => $wide:ty),*) => {$(
        impl Wire for $t {
            fn put(&self, out: &mut Vec<u8>) { <$wide>::from(*self).put(out) }
            fn get(r: &mut Reader) -> Result<Self, Bad> {
                <$wide>::get(r)?.try_into().map_err(|_| Bad::Value)
            }
        }
    )*};
}
smaller!(u8 => u64, u16 => u64, u32 => u64, i8 => i64, i16 => i64, i32 => i64);

impl Wire for bool {
    fn put(&self, out: &mut Vec<u8>) {
        out.push(u8::from(*self));
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        match r.byte()? {
            0 => Ok(false),
            1 => Ok(true),
            _ => Err(Bad::Value),
        }
    }
}

impl Wire for String {
    fn put(&self, out: &mut Vec<u8>) {
        (self.len() as u64).put(out);
        out.extend_from_slice(self.as_bytes());
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let n = r.length()?;
        String::from_utf8(r.bytes(n)?.to_vec()).map_err(|_| Bad::Value)
    }
}

impl<const N: usize> Wire for [u8; N] {
    fn put(&self, out: &mut Vec<u8>) {
        out.extend_from_slice(self);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        r.array()
    }
}

impl<T: Wire> Wire for Option<T> {
    fn put(&self, out: &mut Vec<u8>) {
        self.is_some().put(out);
        if let Some(x) = self {
            x.put(out);
        }
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(if bool::get(r)? { Some(T::get(r)?) } else { None })
    }
}

impl<T: Wire> Wire for Vec<T> {
    fn put(&self, out: &mut Vec<u8>) {
        (self.len() as u64).put(out);
        self.iter().for_each(|x| x.put(out));
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let n = r.length()?;
        // Grows as entries really arrive: entries can be far larger in memory than here.
        let mut v = Vec::with_capacity(n.min(1024));
        for _ in 0..n {
            v.push(T::get(r)?);
        }
        Ok(v)
    }
}

impl<T: Wire> Wire for VecDeque<T> {
    fn put(&self, out: &mut Vec<u8>) {
        (self.len() as u64).put(out);
        self.iter().for_each(|x| x.put(out));
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Vec::get(r)?.into())
    }
}

impl<K: Wire + Ord, V: Wire> Wire for BTreeMap<K, V> {
    fn put(&self, out: &mut Vec<u8>) {
        (self.len() as u64).put(out);
        for (k, v) in self {
            k.put(out);
            v.put(out);
        }
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let n = r.length()?;
        let mut map = BTreeMap::new();
        for _ in 0..n {
            let k = K::get(r)?;
            // Renumbered keys may come in another order, but never twice.
            if r.names.is_none() && map.last_key_value().is_some_and(|(last, _)| *last >= k) {
                return Err(Bad::Value);
            }
            if map.insert(k, V::get(r)?).is_some() {
                return Err(Bad::Value);
            }
        }
        Ok(map)
    }
}

impl<K: Wire + Ord> Wire for BTreeSet<K> {
    fn put(&self, out: &mut Vec<u8>) {
        (self.len() as u64).put(out);
        self.iter().for_each(|k| k.put(out));
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let n = r.length()?;
        let mut set = BTreeSet::new();
        for _ in 0..n {
            let k = K::get(r)?;
            if (r.names.is_none() && set.last().is_some_and(|last| *last >= k)) || !set.insert(k) {
                return Err(Bad::Value);
            }
        }
        Ok(set)
    }
}

macro_rules! tuples {
    ($($($t:ident $i:tt),+;)*) => {$(
        impl<$($t: Wire),+> Wire for ($($t,)+) {
            fn put(&self, out: &mut Vec<u8>) { $(self.$i.put(out);)+ }
            fn get(r: &mut Reader) -> Result<Self, Bad> { Ok(($($t::get(r)?,)+)) }
        }
    )*};
}
tuples! { A 0, B 1; A 0, B 1, C 2; A 0, B 1, C 2, D 3; }

/// Defines a struct whose fields are written in the order they stand here.
#[macro_export]
macro_rules! wire_struct {
    ($(#[$m:meta])* pub struct $name:ident { $($(#[$fm:meta])* pub $f:ident: $t:ty),* $(,)? }) => {
        $(#[$m])*
        #[derive(Clone, PartialEq, Eq, Debug)]
        pub struct $name { $($(#[$fm])* pub $f: $t),* }
        impl $crate::Wire for $name {
            fn put(&self, _out: &mut Vec<u8>) { $($crate::Wire::put(&self.$f, _out);)* }
            fn get(_r: &mut $crate::Reader) -> Result<Self, $crate::Bad> {
                Ok(Self { $($f: $crate::Wire::get(_r)?),* })
            }
        }
    };
}

/// Defines an enum with a fixed number for each variant. A number is never used
/// again for something else, and variants always have braces.
#[macro_export]
macro_rules! wire_enum {
    ($(#[$m:meta])* pub enum $name:ident {
        $($(#[$vm:meta])* $tag:literal $v:ident { $($f:ident: $t:ty),* $(,)? }),* $(,)?
    }) => {
        $(#[$m])*
        #[derive(Clone, PartialEq, Eq, Debug)]
        pub enum $name { $($(#[$vm])* $v { $($f: $t),* }),* }
        impl $crate::Wire for $name {
            fn put(&self, out: &mut Vec<u8>) {
                match self { $(Self::$v { $($f),* } => {
                    out.push($tag);
                    $($crate::Wire::put($f, out);)*
                }),* }
            }
            fn get(r: &mut $crate::Reader) -> Result<Self, $crate::Bad> {
                Ok(match r.byte()? {
                    $($tag => Self::$v { $($f: $crate::Wire::get(r)?),* },)*
                    _ => return Err($crate::Bad::Value),
                })
            }
        }
    };
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::Rng;

    fn same<T: Wire + PartialEq + std::fmt::Debug>(x: T) {
        assert_eq!(T::from_bytes(&x.to_bytes()), Ok(x));
    }

    #[test]
    fn values_come_back() {
        for x in [0, 1, 127, 128, 16384, u64::MAX - 1, u64::MAX] {
            same(x);
        }
        for x in [0, -1, 1, i64::MIN, i64::MAX] {
            same(x);
        }
        same((i32::MIN, u16::MAX, true, String::from("Glück")));
        same(vec![Some(3u8), None]);
        same(BTreeMap::from([(1u8, vec![2u32]), (5, vec![])]));
        same(BTreeSet::from([4u8, 9]));
    }

    #[test]
    fn golden_bytes() {
        assert_eq!((300u32, -3i32, true, String::from("ab")).to_bytes(), [172, 2, 5, 1, 2, 97, 98]);
    }

    #[test]
    fn only_one_encoding() {
        assert_eq!(u64::from_bytes(&[128, 0]), Err(Bad::Value));
        assert_eq!(u8::from_bytes(&[128, 2]), Err(Bad::Value));
        assert_eq!(bool::from_bytes(&[2]), Err(Bad::Value));
        assert_eq!(BTreeSet::<u8>::from_bytes(&[2, 5, 5]), Err(Bad::Value));
        assert_eq!(u8::from_bytes(&[1, 1]), Err(Bad::Long));
    }

    #[test]
    fn forged_lengths_are_refused() {
        assert_eq!(Vec::<u64>::from_bytes(&[255, 255, 255, 255, 15]), Err(Bad::Short));
    }

    wire_enum! {
        pub enum Sample { 1 Empty {}, 7 Full { a: u32, b: Vec<u8> } }
    }

    #[test]
    fn random_bytes_never_panic_and_accepted_ones_are_canonical() {
        let mut rng = Rng::new(1, "wire test");
        let mut accepted = 0;
        for _ in 0..200_000 {
            let n = rng.below(12) as usize;
            let bytes: Vec<u8> = (0..n).map(|_| [0, 1, 1, 2, 3, 7, 128, 255][rng.below(8) as usize]).collect();
            if let Ok(x) = Vec::<Sample>::from_bytes(&bytes) {
                accepted += 1;
                assert_eq!(x.to_bytes(), bytes);
            }
        }
        assert!(accepted > 1000);
    }
}
