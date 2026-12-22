use crate::{DepositId, EntityId, PlayerId, PortRef, RouteStop, TeamId};
use ff_base::{wire_enum, Pos};
use ff_content::{ItemId, MachineId, RecipeId, StructureId, TransportId, UnlockId};

wire_enum! {
    /// Everything that reaches the simulation from outside. All of it is logged.
    pub enum Command {
        1 Player { player: PlayerId, command: PlayerCommand },
        2 Server { command: ServerCommand },
    }
}

wire_enum! {
    /// What a player wants. Never what happens.
    pub enum PlayerCommand {
        /// Direction relative to the view, each -127 to 127. Holds until the next one.
        1 Move { right: i8, forward: i8, turn: u16, jump: bool, sprint: bool },
        /// `pos` is the middle of the floor, `turn` counts quarter turns.
        2 Place { kind: BuildKind, pos: Pos, turn: u8 },
        /// A belt, lift or shaft between two ports, through the points in `via`.
        3 PlaceLine { kind: TransportId, from: PortRef, to: PortRef, via: Vec<Pos> },
        4 Remove { entity: EntityId },
        5 SetRecipe { entity: EntityId, recipe: Option<RecipeId> },
        6 SetSwitch { entity: EntityId, on: bool },
        7 Take { entity: EntityId, item: ItemId, amount: u32 },
        8 Put { entity: EntityId, item: ItemId, amount: u32 },
        9 Mine { deposit: DepositId },
        10 CraftByHand { recipe: RecipeId, times: u16 },
        /// Brings a part of what an unlock costs. It is reached with the last missing piece,
        /// and more than is missing is refused. `amount` 0 only when nothing is missing any
        /// more, which can be so after the content has changed.
        11 GiveForUnlock { unlock: UnlockId, item: ItemId, amount: u32 },
        /// The same for the big delivery that ends the team's stage.
        12 GiveForStage { item: ItemId, amount: u32 },
        /// At a Market Hall of the team, within reach. The team gets the coins.
        13 Sell { market: EntityId, item: ItemId, amount: u32 },
        14 Buy { market: EntityId, item: ItemId, amount: u32 },
        /// Into the saddle of a horse, or to the handles of a hand cart. From then on `Move`
        /// steers it, and the player is where it is.
        30 Mount { entity: EntityId },
        /// Off again, to a free place beside it.
        31 Dismount {},
        /// A round of stops for horse carts: a new one, or in place of an old one that has
        /// no carts. `Remove` takes it away again. Given at one of its yards.
        32 SetRoute { route: Option<EntityId>, stops: Vec<RouteStop> },
        /// Puts one more cart on a route, at the nearest of its yards. `Remove` gives back
        /// a cart with everything on it.
        33 AssignCart { route: EntityId, kind: TransportId },
    }
}

wire_enum! {
    pub enum BuildKind {
        1 Machine { id: MachineId },
        /// A splitter, merger or gearbox. Lines go through `PlaceLine`.
        2 Junction { id: TransportId },
        3 Structure { id: StructureId },
        /// A riding horse or a hand cart. Once it stands there it is no building any more.
        4 Vehicle { id: TransportId },
    }
}

wire_enum! {
    /// What the server itself reports to the simulation.
    pub enum ServerCommand {
        /// First command after every start. `epoch` rises with each start.
        1 Started { epoch: u32 },
        /// A new player, or one who comes back. `name` tells them apart.
        2 Join { name: String, team: TeamId },
        /// The connection is gone. The body stays where it is.
        3 Leave { player: PlayerId },
    }
}

wire_enum! {
    /// Why a command was not carried out. Nothing changed in that case.
    pub enum Refusal {
        1 NoSuchThing {},
        2 TooFar {},
        3 NotYours {},
        4 NotUnlocked {},
        5 NotEnoughItems {},
        6 NoRoom {},
        7 Blocked {},
        8 PortTaken {},
        9 WrongPort {},
        10 TooLong {},
        11 TooSteep {},
        12 AcrossSites {},
        13 NotPossibleHere {},
        14 Busy {},
        15 NotInGame {},
        16 Invalid {},
    }
}
