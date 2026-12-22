use crate::EntityId;
use ff_base::{id, wire_enum, wire_struct, Pos};
use ff_content::{ItemId, MachineId, RecipeId, TransportId};

wire_struct! {
    #[derive(PartialOrd, Ord, Copy)]
    pub struct Stack { pub item: ItemId, pub amount: u32 }
}

wire_struct! {
    /// A port of something built, by its place in the content's list of ports.
    #[derive(PartialOrd, Ord, Copy)]
    pub struct PortRef { pub entity: EntityId, pub port: u8 }
}

wire_struct! {
    /// What an extractor stands on.
    #[derive(Copy)]
    pub struct Deposit { pub item: ItemId, pub purity_pct: u16 }
}

wire_struct! {
    /// One stop of a horse cart's round.
    pub struct RouteStop {
        pub yard: EntityId,
        /// Load here, or unload.
        pub load: bool,
        /// Only this item; `None` is everything.
        pub only: Option<ItemId>,
        /// The road from here to the next stop goes through these points.
        pub via: Vec<Pos>,
    }
}

wire_enum! {
    /// The only way to change a factory from outside. The world checks and applies it;
    /// the server sends the applied ones to clients that mirror the site. The same
    /// changes at the same ticks give the same site, so a mirror needs nothing else.
    pub enum SiteChange {
        1 AddMachine { entity: EntityId, kind: MachineId, deposit: Option<Deposit> },
        /// Splitter, merger or gearbox.
        2 AddJunction { entity: EntityId, kind: TransportId },
        /// `travel` and `gap` in ticks: the way along the belt, and between two items.
        3 AddBelt { entity: EntityId, kind: TransportId, from: PortRef, to: PortRef, travel: u32, gap: u32 },
        4 AddShaft { entity: EntityId, kind: TransportId, a: PortRef, b: PortRef },
        /// Takes it out. Refused with `PortTaken` while a belt or shaft still hangs on it.
        /// Everything inside comes back, see `Factory::contents`.
        5 Remove { entity: EntityId },
        /// Everything inside comes back, also the inputs being worked on.
        6 SetRecipe { entity: EntityId, recipe: Option<RecipeId> },
        7 SetSwitch { entity: EntityId, on: bool },
        8 Take { entity: EntityId, item: ItemId, amount: u32 },
        9 Put { entity: EntityId, item: ItemId, amount: u32 },
        10 AddPipe { entity: EntityId, kind: TransportId, from: PortRef, to: PortRef },
    }
}

id! {
    /// Number of ticks since the world began.
    Tick(u64);
}
