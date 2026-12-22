use crate::{EntityId, PlayerId, SiteId, TeamId};
use ff_base::{wire_enum, Pos};
use ff_content::{ItemId, StageId, UnlockId};

wire_enum! {
    /// Who may learn about an event.
    pub enum Audience {
        1 Player { player: PlayerId },
        2 Team { team: TeamId },
        /// Everybody who can see this place.
        3 Place { pos: Pos },
        4 World {},
    }
}

wire_enum! {
    /// What happened. Events never change the world.
    pub enum Event {
        1 Joined { player: PlayerId, name: String, team: TeamId },
        2 Left { player: PlayerId },
        3 Placed { entity: EntityId, site: SiteId, by: PlayerId },
        4 Removed { entity: EntityId, site: SiteId, by: PlayerId },
        5 GotItems { item: ItemId, amount: u32 },
        6 Crafted { item: ItemId, amount: u32 },
        7 Unlocked { unlock: UnlockId },
        /// The team is now in this stage.
        8 StageReached { stage: StageId },
        /// The team has made the last delivery of the last stage.
        9 Finished {},
        /// It was hurt too much and lies down for a while. Until then anybody can open its
        /// luggage. `thrown` rode it.
        40 HorseDown { entity: EntityId, thrown: Option<PlayerId> },
        41 HorseUp { entity: EntityId },
        /// A new route for horse carts, or new stops for an old one.
        42 RouteSet { route: EntityId, by: PlayerId },
        43 RouteGone { route: EntityId, by: PlayerId },
    }
}
