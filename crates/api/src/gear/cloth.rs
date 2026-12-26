use crate::EntityId;
use ff_base::{wire_enum, wire_struct};

/// Patterns that a team's cloth can have, counted from 0: plain, halved, quartered, striped, checked, bordered,
/// a cross band, scales. The shapes: `content/patterns.json`.
pub const MOST_PATTERNS: u8 = 8;

wire_struct! {
    /// How a team dyes its cloth: a pattern in two dyes, which are numbers of components of the socket `dye`.
    #[derive(Copy, Default)]
    pub struct Cloth { pub pattern: u8, pub first: u16, pub second: u16 }
}

wire_enum! {
    pub enum ClothAct {
        /// The cloth of the own team from now on. What is hung already is dyed anew at no cost.
        1 Choose { cloth: Cloth },
        /// Hangs the team's cloth on an own machine, chest, cart or house, for goods from the bag, or takes it down.
        2 Dress { entity: EntityId, on: bool },
    }
}

wire_enum! {
    /// To the whole world.
    pub enum ClothSign {
        1 Chosen { cloth: Cloth },
    }
}
