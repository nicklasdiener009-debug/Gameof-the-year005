use ff_api::{PlayerId, TripId};
use ff_base::{id, wire_enum, wire_struct, Bad, Pos, Reader, Wire};
use ff_content::ItemId;
use std::collections::{BTreeMap, BTreeSet};

/// More than a round can count to. A forged save doesn't begin near the end of a number.
const MANY: u32 = 1 << 31;

/// How many of each item. Never zero of one.
pub type Goods = BTreeMap<ItemId, u32>;

id! {
    /// Something that lies on the ground of a round.
    PileId(u32);
}

pub use ff_api::Size;

wire_struct! {
    pub struct Pile {
        pub item: ItemId,
        pub amount: u32,
        pub pos: Pos,
        /// Whoever brought it here, until their trip is settled. Nobody, when it was found.
        pub of: Option<TripId>,
        /// The ledger has been asked, see `HandOver`. Until it answers, nobody gets this.
        pub asked: bool,
    }
}

wire_struct! {
    /// A question for the ledger: may these goods belong to another trip from now on?
    /// `epoch` and `number` name it for good, also when it is sent again after a restart in a
    /// later epoch: under another name the ledger would hand the goods over twice. They only
    /// rise. The ledger ignores one that is lower than the last, so the world sends one at a
    /// time, and gives the same answer again when the last one is repeated.
    #[derive(Copy)]
    pub struct HandOver {
        pub epoch: u32,
        pub number: u64,
        pub pile: PileId,
        pub item: ItemId,
        pub amount: u32,
        pub from: TripId,
        pub to: TripId,
        pub player: PlayerId,
    }
}

wire_enum! {
    /// How a trip ends. Once it stands here it never changes.
    pub enum Settle {
        /// These goods go home, and everything else of the trip stays here for good.
        1 Close { home: Goods },
        /// The player never came in and never will: everything goes back.
        2 Cancel {},
    }
}

/// What the world has to carry out, in the same step.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Outcome {
    /// Out alive. The body and the bag leave this world.
    GotOut { player: PlayerId, trip: TripId },
    /// Dead, gone too long or left inside. The body and the bag leave this world.
    Lost { player: PlayerId, trip: TripId },
    /// Put this into the player's bag.
    Got { player: PlayerId, item: ItemId, amount: u32 },
}

wire_struct! {
    pub struct Traveller {
        pub trip: TripId,
        pub group: u32,
        /// What belongs to the trip according to the ledger and is still with the player, in
        /// the bag or the pocket. Everything else they carry was found.
        pub brought: Goods,
        pub pocket: Goods,
        /// When the exit lets them out.
        pub leaves: Option<u64>,
        pub hit: Option<u64>,
        /// Since when the connection is gone.
        pub gone: Option<u64>,
    }
}

/// The state of a round. It is part of the save of the round's world.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Round {
    pub(crate) size: Size,
    pub(crate) began: u64,
    pub(crate) ends: u64,
    pub(crate) groups: u32,
    pub(crate) people: BTreeMap<PlayerId, Traveller>,
    /// Everybody who ever came in. Nobody does it twice.
    pub(crate) been: BTreeSet<PlayerId>,
    /// Every trip that came in or was turned away. None of them comes in again.
    pub(crate) known: BTreeSet<TripId>,
    pub(crate) to_settle: BTreeMap<TripId, Settle>,
    pub(crate) piles: BTreeMap<PileId, Pile>,
    pub(crate) next_pile: u32,
    pub(crate) asks: BTreeMap<u64, HandOver>,
    pub(crate) next_ask: u64,
}

impl Round {
    /// The tick at which the round began, and the one at which it ends.
    pub fn began(&self) -> u64 {
        self.began
    }
    pub fn ends(&self) -> u64 {
        self.ends
    }
    /// The tick at which the exit lets this player out, while they stand there.
    pub fn leaves(&self, id: PlayerId) -> Option<u64> {
        self.people.get(&id).and_then(|t| t.leaves)
    }
    /// Has this trip come in or been turned away? Then it never comes in again.
    pub fn knows(&self, trip: TripId) -> bool {
        self.known.contains(&trip)
    }
    pub fn groups(&self) -> u32 {
        self.groups
    }
    pub fn inside_players(&self) -> impl Iterator<Item = PlayerId> + '_ {
        self.people.keys().copied()
    }
    pub fn finished(&self, id: PlayerId) -> bool {
        self.been.contains(&id) && !self.people.contains_key(&id)
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        self.size.put(out);
        (self.began, self.ends, self.groups).put(out);
        self.people.put(out);
        self.been.put(out);
        self.known.put(out);
        self.to_settle.put(out);
        self.piles.put(out);
        self.next_pile.put(out);
        self.asks.put(out);
        self.next_ask.put(out);
    }

    /// Reads what `write` made. Damaged bytes never cause a panic or a second copy of a trip.
    pub fn read(r: &mut Reader) -> Result<Self, Bad> {
        let size = Wire::get(r)?;
        let (began, ends, groups) = Wire::get(r)?;
        let round = Self {
            size,
            began,
            ends,
            groups,
            people: Wire::get(r)?,
            been: Wire::get(r)?,
            known: Wire::get(r)?,
            to_settle: Wire::get(r)?,
            piles: Wire::get(r)?,
            next_pile: Wire::get(r)?,
            asks: Wire::get(r)?,
            next_ask: Wire::get(r)?,
        };
        round.sound().then_some(round).ok_or(Bad::Value)
    }

    fn sound(&self) -> bool {
        let mut inside = BTreeSet::new();
        let person = |t: &Traveller| {
            inside.insert(t.trip) && self.known.contains(&t.trip) && !self.to_settle.contains_key(&t.trip)
        };
        let (mut asked, mut askers) = (BTreeSet::new(), BTreeSet::new());
        let ask = |(number, a): (&u64, &HandOver)| {
            *number == a.number
                && *number < self.next_ask
                && asked.insert(a.pile)
                && askers.insert(a.player)
                && self.piles.get(&a.pile).is_some_and(|p| {
                    p.asked
                        && (p.item, p.amount) == (a.item, a.amount)
                        && p.of.is_none_or(|t| t == a.from)
                        && a.from != a.to
                })
        };
        let far = self.groups < MANY && self.next_pile < MANY && self.next_ask < MANY.into();
        far && self.began <= self.ends
            && self.people.values().all(person)
            && self.people.keys().all(|p| self.been.contains(p))
            && self.to_settle.keys().all(|t| self.known.contains(t))
            && self.asks.iter().all(ask)
            && self.piles.iter().all(|(id, p)| id.0 < self.next_pile && p.amount > 0)
            && self.piles.values().filter(|p| p.asked).count() == self.asks.len()
            && self.piles.values().all(|p| p.of.is_none_or(|t| self.known.contains(&t)))
    }
}
