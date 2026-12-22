One save and one action log for every version ever released. Never changed, never deleted. (Until the first release, version 1 may still change in place.)

`container/` holds one file per version of the save file itself (header, table, packing). The world inside is the small stand-in from `crates/save/tests/common`, because the real one can't be saved yet; `crates/save/tests/files.rs` loads them. Saves of the real world, which also show the versions of the sections, go directly into this folder.

`log/` holds one action log per log version; `crates/save/tests/log.rs` reads them.
