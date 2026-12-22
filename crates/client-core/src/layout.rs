//! The shape in memory of the structs that C sees.

/// Name, size, and of each field name, offset and size.
pub type Layout = (&'static str, usize, &'static [(&'static str, usize, usize)]);

/// Defines structs for C and writes their shape into a list. `tests/c_face.rs` compares it
/// with the header, on the compiler of each computer.
macro_rules! c_structs {
    ($list:ident $($(#[$m:meta])* pub struct $name:ident { $($(#[$fm:meta])* pub $f:ident: $t:ty,)* })*) => {
        $($(#[$m])* #[repr(C)] pub struct $name { $($(#[$fm])* pub $f: $t,)* })*

        pub const $list: &[$crate::layout::Layout] = &[$((
            stringify!($name),
            size_of::<$name>(),
            &[$((stringify!($f), std::mem::offset_of!($name, $f), size_of::<$t>())),*],
        )),*];
    };
}
pub(crate) use c_structs;
