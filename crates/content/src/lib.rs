//! Loads and checks the data in `content/data`, format 1.
//!
//! `tools/content-format/check_content.py` is the full check of the format. This loader
//! refuses everything it can't use, and turns text ids into short numbers. The numbers
//! follow the alphabet, so they depend only on which ids exist. They are never written
//! to a save without the list of names beside them.

mod load;
mod types;

pub use types::*;

ff_base::id! {
    ItemId(u16);
    RecipeId(u16);
    MachineId(u16);
    TransportId(u16);
    StructureId(u16);
    ResourceId(u16);
    StageId(u16);
    UnlockId(u16);
}
