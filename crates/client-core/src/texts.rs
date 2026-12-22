//! Texts and lists that C may point to for as long as their owner lives.

use std::ffi::{c_char, CString};

pub fn text(s: &str) -> CString {
    CString::new(s.replace('\0', "")).unwrap_or_default()
}

#[derive(Default)]
pub struct Texts(Vec<CString>);

impl Texts {
    pub fn keep(&mut self, s: &str) -> *const c_char {
        self.0.push(text(s));
        self.0.last().map_or(std::ptr::null(), |t| t.as_ptr())
    }
}

/// Short lists, each in a place of its own.
pub struct Lists<T>(Vec<Box<[T]>>);

impl<T> Default for Lists<T> {
    fn default() -> Self {
        Self(vec![])
    }
}

impl<T> Lists<T> {
    pub fn keep(&mut self, list: impl IntoIterator<Item = T>) -> (*const T, usize) {
        let list: Box<[T]> = list.into_iter().collect();
        let face = (list.as_ptr(), list.len());
        self.0.push(list);
        face
    }
}
