One save for every version ever released. Never changed, never deleted.

`container/` holds one file per version of the save file itself (header, table, packing). The world inside is the small stand-in from `crates/save/tests/common`, because the real one can't be saved yet; `crates/save/tests/files.rs` loads them. Saves of the real world, which also show the versions of the sections, go directly into this folder.
