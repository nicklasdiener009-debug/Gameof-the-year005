//! What the servers say to the lobby, and what it answers (docs/plan/INTERFACES.md,
//! section 9). Every request can be repeated safely. Who asks comes from the key of the
//! connection, never from the message.

use crate::{LedgerAnswer, LedgerRequest, NamedGoods};
use ff_api::{TeamId, TripId};
use ff_base::{wire_enum, wire_struct};
use std::collections::BTreeMap;

/// The most teams that one world sends for one hour.
pub const MOST_TEAMS: usize = 64;
/// The longest address of a server, in bytes.
pub const LONGEST_ADDRESS: usize = 255;

wire_struct! {
    /// A team that is bound to the hour. Nothing about its base or its stocks.
    pub struct Entrant {
        pub team: TeamId,
        pub stage: u32,
        pub strength: u32,
        /// Members online. So many raiders the other side lets in at first.
        pub online: u32,
        /// False when it has suffered enough raids for today.
        pub may_be_raided: bool,
        /// How much longer the team's line to another world is than the line of those at
        /// home there, in milliseconds, by world. A world that is missing counts as 0.
        pub gaps_ms: BTreeMap<u64, u32>,
    }
}

wire_struct! {
    /// A team of the asking world, and whom it has to do with.
    pub struct Matched {
        pub raid: u64,
        pub team: TeamId,
        /// True when this team goes over to the other one.
        pub raiding: bool,
        pub world: u64,
        /// Where the other world's server is.
        pub address: String,
        /// Members of the raiding team that were online.
        pub raiders: u32,
        pub stage: u32,
    }
}

wire_struct! {
    /// A raider of another world whose trip to the asking one is open in the ledger.
    pub struct Visitor {
        pub trip: TripId,
        /// 0 when the lobby has forgotten who crosses, after a restart. Such a trip is cancelled.
        pub raid: u64,
        pub name: String,
        /// The hash of the ticket with which the raider comes in.
        pub ticket: [u8; 32],
        pub content: [u8; 32],
        pub goods: NamedGoods,
    }
}

wire_enum! {
    pub enum LobbyRequest {
        /// Once sign-up has closed. Sending it again replaces it, until the lobby decides.
        1 Teams { hour: u32, content: [u8; 32], address: String, teams: Vec<Entrant> },
        /// Who do my teams meet?
        2 Matches { hour: u32 },
        /// This world will open these raids.
        3 Confirm { hour: u32, raids: Vec<u64> },
        /// From the full hour on: which of them did the other world confirm too?
        4 Ready { hour: u32 },
        /// From the home world: this raider crosses now. `raid` is the one the other world
        /// plays. Sending it again replaces the ticket.
        5 Cross { trip: TripId, raid: u64, name: String, ticket: [u8; 32] },
        /// Who comes to the asking world?
        6 Visitors {},
        /// The lobby keeps the ledger of the trips between worlds.
        7 Ledger { request: LedgerRequest },
    }
}

wire_enum! {
    pub enum LobbyAnswer {
        /// The lobby has not decided yet. Ask again.
        1 Waiting {},
        /// A team that is not listed found nobody.
        2 Matches { matches: Vec<Matched> },
        3 Noted {},
        4 No { why: LobbyNo },
        5 Visitors { list: Vec<Visitor> },
        6 Ledger { answer: LedgerAnswer },
    }
}

wire_enum! {
    #[derive(Copy)]
    pub enum LobbyNo {
        /// Too many or too long, or an hour that is long gone or far ahead.
        1 Invalid {},
        /// The lobby has decided on this hour already.
        2 TooLate {},
    }
}
