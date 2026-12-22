use std::ops::{Index, IndexMut};

/// A list whose free places are used again. An index stays valid until `remove`.
#[derive(Clone, Default)]
pub struct Slab<T> {
    all: Vec<T>,
    free: Vec<u32>,
}

impl<T: Default> Slab<T> {
    pub fn insert(&mut self, value: T) -> u32 {
        if let Some(at) = self.free.pop() {
            self[at] = value;
            return at;
        }
        self.all.push(value);
        self.all.len() as u32 - 1
    }

    pub fn remove(&mut self, at: u32) -> T {
        self.free.push(at);
        std::mem::take(&mut self[at])
    }

    /// Free places are included and hold the default.
    pub fn len(&self) -> u32 {
        self.all.len() as u32
    }
}

impl<T> Index<u32> for Slab<T> {
    type Output = T;
    fn index(&self, at: u32) -> &T {
        &self.all[at as usize]
    }
}

impl<T> IndexMut<u32> for Slab<T> {
    fn index_mut(&mut self, at: u32) -> &mut T {
        &mut self.all[at as usize]
    }
}
