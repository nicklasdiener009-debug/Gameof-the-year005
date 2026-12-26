use crate::EntityId;
use ff_base::{wire_enum, Pos};
use ff_content::ItemId;

wire_enum! {
    /// What a pack hound does until it is told something else.
    pub enum Order {
        1 Follow {},
        /// Stays here and warns of whoever comes near.
        2 Watch {},
        /// Brings a parcel, a dropped thing, or what an own chest holds of what is in its pack already.
        3 Fetch { entity: EntityId },
        /// Takes what it carries to an own chest and comes back.
        4 Deliver { store: EntityId },
    }
}

wire_enum! {
    /// The pack hound: a machine with a spring, one for each player. It never bites. Not the hounds of a kennel.
    pub enum HoundAct {
        /// Sets it down beside its owner, or folds it up again when it stands there.
        1 Wake { piece: u16 },
        2 Tell { order: Order },
        /// Between the bag and its pack, within reach.
        3 Pack { item: ItemId, amount: u32, out: bool },
    }
}

wire_enum! {
    pub enum HoundSign {
        /// To its team: somebody who is no friend is there.
        1 Warns { at: Pos },
        /// To its owner.
        2 Brought { item: ItemId, amount: u32 },
        3 RanDown {},
    }
}
