use ff_base::wire_struct;

wire_struct! {
    /// One player's way to another world and back, see "Trips" in docs/plan/INTERFACES.md.
    /// Given out by the home world, never twice: the epoch rises with every start of its
    /// server, and the counter within it.
    #[derive(Copy, PartialOrd, Ord)]
    pub struct TripId { pub home: u64, pub epoch: u32, pub counter: u32 }
}

use crate::PlayerId;
use ff_base::wire_enum;
use ff_content::ItemId;
use std::collections::BTreeMap;

wire_enum! {
    /// The most who come and leave as a group. Rounds of different sizes never mix.
    #[derive(Copy)]
    pub enum Size {
        1 Solo {},
        2 Duo {},
        3 Squad {},
    }
}

impl Size {
    pub fn most(self) -> usize {
        match self {
            Self::Solo {} => 1,
            Self::Duo {} => 2,
            Self::Squad {} => 4,
        }
    }
}

wire_struct! {
    /// Local players with goods confirmed by the ledger.
    pub struct Arrival { pub trip: TripId, pub player: PlayerId, pub goods: BTreeMap<ItemId,u32> }
}
