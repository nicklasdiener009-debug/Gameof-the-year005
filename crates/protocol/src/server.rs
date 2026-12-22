use crate::kinds::{messages, split, HEAD};
use crate::snapshot::{MOST_PARTS, PART_BYTES};
use crate::{JoinCode, LARGEST_LOSSY, LONGEST_NAME_BYTES, MOST_COMMANDS, MOST_POINTS};
use ff_api::{BuildKind, EntityId, Event, PlayerId, PortRef, Refusal, SiteChange, SiteId, Stack, TeamId};
use ff_base::{wire_enum, wire_struct, Bad, Pos, Reader, StateHash, Wire};
use ff_content::{ItemId, StageId, TransportId, UnlockId};

pub const MOST_SLOTS: usize = 256;
const LIST_BYTES: usize = 64 * 1024;
const MOST_ENTRIES: usize = 4096;
const MOST_BODIES: usize = 128;
const MOST_WANTED: usize = 256;
const LONGEST_REASON: usize = 1000;

messages! {
    /// From server to client.
    pub enum ServerMessage {
        /// You are in. Never carries the world seed. A known name comes back into its old
        /// `team`. `done` is the number of the last command of this player that was carried
        /// out, 0 if none. `same_run`: no other program of this player has given commands
        /// since the last connection, so the numbers up to `done` mean the same to both
        /// sides. `map` is the hash of the map pack: walking is only predicted
        /// rightly on the same land. `code` lets others into this team.
        1 Welcome {
            player: PlayerId, team: TeamId, step: u64, done: u32, same_run: bool, map: StateHash, code: JoinCode,
        } Reliable 128;
        /// What became of commands. Sent only when it is safely on the server's disk.
        2 Answers { list: Vec<Answered> } Reliable 2048;
        /// One part of the full state of a site at a tick. See `SnapshotParts`.
        3 SiteSnapshot { site: SiteId, tick: u64, part: u16, parts: u16, bytes: Blob } Reliable PART_BYTES + HEAD;
        /// What was really changed from outside, in the order in which it was done.
        4 SiteChanges { site: SiteId, list: Vec<(u64, SiteChange)> } Reliable LIST_BYTES;
        5 SiteHash { site: SiteId, tick: u64, hash: StateHash } Reliable 32;
        /// Placed things, new to this client, and those that are gone.
        6 Buildings { placed: Vec<Placed>, removed: Vec<EntityId> } Reliable LIST_BYTES;
        /// The whole bag of this player.
        7 Bag { slots: Vec<Option<Stack>> } Reliable 4096;
        /// Bodies at the end of a step. More than fit are spread over several messages, so
        /// keep the newest step of each body. `your_move` is the last number of this
        /// client's `Moves` that is inside `you`, the own body, which is not in the list.
        8 Bodies { step: u64, your_move: u32, you: OwnBody, list: Vec<Body> } Lossy LARGEST_LOSSY;
        9 Events { list: Vec<Event> } Reliable LIST_BYTES;
        /// Everything this team has unlocked, in rising order.
        10 Unlocks { list: Vec<UnlockId> } Reliable 16 * 1024;
        11 Pong { id: u64, step: u64 } Lossy 32;
        /// The server ends the connection, and why, for a person to read. `again`: the
        /// client may come back by itself, for example after a restart.
        12 Bye { reason: String, again: bool } Reliable 1024;
        /// No more news of this site: too far away, or nothing of the team is left there.
        13 SiteLeft { site: SiteId } Reliable 8;
        /// How the own team is doing, whenever that changes.
        14 Team { news: TeamNews } Reliable 32 * 1024;
        /// Whether doors and gates are shut now: all that came into sight, right after
        /// `Buildings`, and those that have moved.
        15 Doors { list: Vec<(EntityId, bool)> } Reliable LIST_BYTES;
    }
}

wire_struct! {
    /// `step` is when the command was carried out or refused, also for an old answer.
    pub struct Answered { pub number: u32, pub step: u64, pub answer: Answer }
}

wire_struct! {
    /// The own body with everything that is needed to walk on from there.
    #[derive(Copy, Default)]
    pub struct OwnBody {
        pub pos: Pos,
        /// Parts of a millimetre (1/65536) beyond `pos`, and the speed upwards.
        pub rest: (u16, u16, u16),
        pub up: i32,
    }
}

wire_struct! {
    #[derive(Default)]
    pub struct TeamNews {
        pub stage: StageId,
        /// The last delivery of the last stage is made.
        pub finished: bool,
        pub coins: u64,
        /// The big delivery that ends the stage.
        pub delivery: Vec<Delivery>,
        /// Unlocks for which something was brought, in rising order, with what is still
        /// missing. The others cost what the content says.
        pub begun: Vec<(UnlockId, Vec<(ItemId, u32)>)>,
        /// What the market sells to this team.
        pub offers: Vec<Offer>,
    }
}

wire_struct! {
    #[derive(Copy)]
    pub struct Delivery { pub item: ItemId, pub all: u32, pub missing: u32 }
}

wire_struct! {
    /// `price` in coins for one piece; `left` pieces today.
    #[derive(Copy)]
    pub struct Offer { pub item: ItemId, pub price: u64, pub left: u32 }
}

wire_enum! {
    pub enum Answer {
        1 Done {},
        2 Refused { why: Refusal },
        /// The number is too old: nobody knows any more what became of it.
        3 Forgotten {},
    }
}

wire_struct! {
    /// Something that was built, with all that a client needs to draw it or connect to it.
    pub struct Placed { pub entity: EntityId, pub team: TeamId, pub site: SiteId, pub shape: Shape }
}

wire_enum! {
    pub enum Shape {
        /// `pos` is the middle of the floor, `turn` counts quarter turns.
        1 Block { kind: BuildKind, pos: Pos, turn: u8 },
        /// A belt, lift or shaft. `points` holds the whole way, both ends included.
        2 Line { kind: TransportId, from: PortRef, to: PortRef, points: Vec<Pos> },
    }
}

wire_struct! {
    #[derive(Copy)]
    pub struct Body { pub player: PlayerId, pub team: TeamId, pub pos: Pos, pub turn: u16, pub moving: Moving }
}

/// How a body moves, for its animation. A sum of the constants.
#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Moving(u8);

impl Moving {
    pub const STANDS: Self = Self(0);
    pub const WALKS: Self = Self(1);
    pub const SPRINTS: Self = Self(2);
    pub const IN_AIR: Self = Self(4);

    pub fn and(self, other: Self) -> Self {
        Self(self.0 | other.0)
    }

    pub fn has(self, other: Self) -> bool {
        self.0 & other.0 == other.0
    }
}

impl Wire for Moving {
    fn put(&self, out: &mut Vec<u8>) {
        out.push(self.0);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let flags = r.byte()?;
        if flags < 8 {
            Ok(Self(flags))
        } else {
            Err(Bad::Value)
        }
    }
}

/// Raw bytes. A `Vec<u8>` would write each byte as a number, two bytes from 128 on.
#[derive(Clone, PartialEq, Eq)]
pub struct Blob(pub Vec<u8>);

impl std::fmt::Debug for Blob {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Blob({} bytes)", self.0.len())
    }
}

impl Wire for Blob {
    fn put(&self, out: &mut Vec<u8>) {
        (self.0.len() as u64).put(out);
        out.extend_from_slice(&self.0);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let n = r.length()?;
        Ok(Self(r.bytes(n)?.to_vec()))
    }
}

/// These make as many messages as a list needs, in order.
impl ServerMessage {
    pub fn answers(list: Vec<Answered>) -> impl Iterator<Item = Self> {
        split(list, MOST_COMMANDS, 2048 - HEAD).into_iter().map(|list| Self::Answers { list })
    }

    pub fn site_changes(site: SiteId, list: Vec<(u64, SiteChange)>) -> impl Iterator<Item = Self> {
        let pieces = split(list, MOST_ENTRIES, LIST_BYTES - HEAD);
        pieces.into_iter().map(move |list| Self::SiteChanges { site, list })
    }

    pub fn buildings(placed: Vec<Placed>, removed: Vec<EntityId>) -> impl Iterator<Item = Self> {
        let gone = split(removed, MOST_ENTRIES, LIST_BYTES - HEAD).into_iter();
        let new = split(placed, MOST_ENTRIES, LIST_BYTES - HEAD).into_iter();
        gone.map(|removed| Self::Buildings { placed: Vec::new(), removed })
            .chain(new.map(|placed| Self::Buildings { placed, removed: Vec::new() }))
    }

    pub fn doors(list: Vec<(EntityId, bool)>) -> impl Iterator<Item = Self> {
        split(list, MOST_ENTRIES, LIST_BYTES - HEAD).into_iter().map(|list| Self::Doors { list })
    }

    /// Always at least one, because of the own body.
    pub fn bodies(step: u64, your_move: u32, you: OwnBody, list: Vec<Body>) -> impl Iterator<Item = Self> {
        let mut pieces = split(list, MOST_BODIES, LARGEST_LOSSY - 2 * HEAD);
        if pieces.is_empty() {
            pieces.push(Vec::new());
        }
        pieces.into_iter().map(move |list| Self::Bodies { step, your_move, you, list })
    }

    pub fn events(list: Vec<Event>) -> impl Iterator<Item = Self> {
        split(list, MOST_ENTRIES, LIST_BYTES - HEAD).into_iter().map(|list| Self::Events { list })
    }

    pub(crate) fn fits(&self) -> bool {
        match self {
            Self::Answers { list } => list.len() <= MOST_COMMANDS,
            Self::SiteSnapshot { part, parts, bytes, .. } => {
                part < parts && *parts <= MOST_PARTS && bytes.0.len() <= PART_BYTES
            }
            Self::SiteChanges { list, .. } => {
                list.len() <= MOST_ENTRIES && list.windows(2).all(|two| two[0].0 <= two[1].0)
            }
            Self::Buildings { placed, removed } => {
                placed.len() + removed.len() <= MOST_ENTRIES
                    && placed.iter().all(|p| match &p.shape {
                        Shape::Block { turn, .. } => *turn < 4,
                        Shape::Line { points, .. } => (2..=MOST_POINTS).contains(&points.len()),
                    })
            }
            Self::Bag { slots } => slots.len() <= MOST_SLOTS,
            Self::Bodies { list, .. } => list.len() <= MOST_BODIES,
            Self::Events { list } => {
                list.len() <= MOST_ENTRIES
                    && list.iter().all(|e| !matches!(e, Event::Joined { name, .. } if name.len() > LONGEST_NAME_BYTES))
            }
            Self::Doors { list } => list.len() <= MOST_ENTRIES,
            Self::Unlocks { list } => list.len() <= MOST_ENTRIES && crate::kinds::rising(list.iter()),
            Self::Team { news } => {
                let lists = [news.delivery.len(), news.begun.len(), news.offers.len()];
                lists.iter().all(|n| *n <= MOST_WANTED)
                    && news.begun.iter().all(|(_, missing)| missing.len() <= MOST_WANTED)
                    && crate::kinds::rising(news.begun.iter().map(|b| b.0))
            }
            Self::Bye { reason, .. } => reason.len() <= LONGEST_REASON,
            Self::Welcome { code, .. } => code.text().len() <= JoinCode::LONGEST,
            Self::SiteHash { .. } | Self::Pong { .. } | Self::SiteLeft { .. } => true,
        }
    }
}
