//! What stands at the ends of belts, and what it does at a tick at which it is woken.

use crate::belt::Belt;
use crate::clock::{Clock, NEVER};
use crate::power::Pin;
use crate::share::Share;
use crate::slab::Slab;
use crate::Flows;
use ff_api::{Deposit, EntityId, Filter, TeamId};
use ff_base::TICKS_PER_SECOND;
use ff_content::{
    Content, Form, Guild, GuildRules, ItemId, Machine, MachineId, MachineKind, RecipeId, SlotPart, Source, TransportId,
    Yield, BOOST_SLOTS, PART_SLOTS,
};
use std::collections::BTreeMap;

/// No content allows a machine to run faster, in percent.
pub const MOST_SPEED: u32 = 250;
/// What is in the slots of a machine: tool, drive, mount, then three for speed parts.
pub type Slots = [Option<ItemId>; PART_SLOTS + BOOST_SLOTS];

/// The largest share an exit of a splitter can have.
pub const MOST_SHARE: u8 = 8;

/// No junction can have more.
pub const MOST_EXITS: usize = 8;
/// No belt or no network.
pub const NONE: u32 = u32::MAX;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Machine(MachineId),
    Junction(TransportId),
}

impl Default for Kind {
    fn default() -> Self {
        Self::Machine(MachineId(0))
    }
}

/// How far a machine has been improved.
#[derive(Clone, Copy, PartialEq, Eq, Default)]
pub struct Grade {
    /// 0 for the plain machine, else a place in `Machine::tiers` plus 1.
    pub tier: u8,
    /// The key part of this tier is in. Those of the tiers before are built in for good.
    pub part: bool,
}

impl Grade {
    /// The key part that this tier asks for.
    pub fn key_part(self, m: &Machine) -> Option<ItemId> {
        m.tiers.get(usize::from(self.tier).checked_sub(1)?)?.key_part
    }
    pub fn is_missing(self, m: &Machine) -> bool {
        !self.part && self.key_part(m).is_some()
    }
    /// Speed and power in percent of the plain machine. Without its key part it is as fast as
    /// the tier before.
    pub fn percent(self, m: &Machine) -> (u32, u32) {
        let like = usize::from(self.tier) - usize::from(self.is_missing(m));
        like.checked_sub(1).and_then(|i| m.tiers.get(i)).map_or((100, 100), |t| (t.speed_pct, t.power_pct))
    }
}

/// The part, if it fits this machine at all: from which tier on.
pub fn fits(part: &SlotPart, slot: usize, machine: MachineId) -> Option<u8> {
    part.fits
        .iter()
        .find(|(m, _)| *m == machine && usize::from(part.slot) == slot.min(PART_SLOTS))
        .map(|(_, tier)| *tier)
}

/// How many speed parts are in.
pub fn boosts(parts: &Slots) -> u32 {
    parts[PART_SLOTS..].iter().flatten().count() as u32
}

/// What the grade and the parts make of a machine.
pub struct Effects {
    /// Both in percent of the plain machine.
    pub speed: u32,
    pub power: u32,
    /// Every so many runs one takes nothing. 0: never.
    pub free_every: u8,
    /// Every so many runs of a recipe with a by-product one gives its first product twice.
    /// 0: never.
    pub extra_every: u8,
    /// The speed setting can't go above this.
    pub most_setting: u8,
}

/// What a guild gives this machine: nothing outside its craft.
pub fn craft(content: &Content, id: MachineId, guild: Option<Guild>) -> Option<&GuildRules> {
    content.guild(guild?).filter(|g| g.has_machine(id))
}

/// What comes from outside the factory: the guild clocks near a machine, and a raid its team went out on.
#[derive(Clone, Copy, PartialEq, Eq, Default, Debug)]
pub struct Aid {
    /// So many percent faster.
    pub speed: u8,
    /// So many percent less force.
    pub force: u8,
}

impl Aid {
    pub const MOST: u8 = 90;

    pub fn is_possible(self) -> bool {
        self.speed <= Self::MOST && self.force <= Self::MOST
    }
}

/// A part in a slot that its tier doesn't give yet, or whose key part is missing, sleeps.
pub fn effects(
    content: &Content,
    id: MachineId,
    m: &Machine,
    grade: Grade,
    parts: &Slots,
    guild: Option<Guild>,
    aid: Aid,
) -> Effects {
    let (speed, power) = grade.percent(m);
    let tier = usize::from(grade.tier) - usize::from(grade.is_missing(m));
    let mut e = Effects { speed, power, free_every: 0, extra_every: 0, most_setting: u8::MAX };
    if let Some(craft) = craft(content, id, guild) {
        e.speed = percent(e.speed, craft.speed_pct);
        (e.free_every, e.extra_every) = (craft.free_run_every, craft.extra_run_every);
    }
    e.speed = percent(e.speed, 100 + u32::from(aid.speed));
    e.power = percent(e.power, 100 - u32::from(aid.force));
    for (slot, item) in parts.iter().enumerate() {
        let Some(part) = item.and_then(|i| content.part(i)) else { continue };
        if fits(part, slot, id).is_none_or(|from| usize::from(from) > tier) {
            continue;
        }
        e.speed = (u64::from(e.speed) * u64::from(part.speed_pct) / 100).clamp(1, 10_000) as u32;
        e.power = percent(e.power, part.power_pct);
        if part.free_run_every > 0 && (e.free_every == 0 || part.free_run_every < e.free_every) {
            e.free_every = part.free_run_every;
        }
        if part.max_setting_pct > 0 {
            e.most_setting = e.most_setting.min(u8::try_from(part.max_setting_pct).unwrap_or(u8::MAX));
        }
    }
    e
}

#[derive(Clone, Default)]
pub struct Node {
    pub entity: EntityId,
    pub kind: Kind,
    /// Of a machine.
    pub grade: Grade,
    pub parts: Slots,
    /// Whose craft it carries: that of the last player of a fitting guild who built or
    /// tuned it.
    pub guild: Option<Guild>,
    pub aid: Aid,
    pub team: TeamId,
    /// Index of the power network, or `NONE`.
    pub net: u32,
    /// Of the network as it was before its shafts changed in this tick; else unused and as
    /// new.
    pub pin: Pin,
    pub on: bool,
    /// The belt at each belt port, entrances and exits apart, in the order of the ports.
    pub ins: Vec<u32>,
    pub outs: Vec<u32>,
    /// The node at the other end of each shaft.
    pub links: Vec<u32>,
    /// Items from before the content changed that have no use here any more. They wait for
    /// a player and hinder nothing. Only machines that work and generators have them.
    pub parked: BTreeMap<ItemId, u32>,
    pub what: What,
}

#[derive(Clone, Default)]
pub enum What {
    /// Gearboxes, special machines, and free places in the list.
    #[default]
    Nothing,
    Works(Works),
    Engine(Engine),
    Store(Store),
    Tank(Tank),
    Junction(Junction),
    Tower(Tower),
    Clutch(Clutch),
    Pump(Pump),
}

/// One kind of item going into or out of a machine.
#[derive(Clone)]
pub struct Part {
    pub item: ItemId,
    /// Goes through pipes, not over belts.
    pub liquid: bool,
    /// Amount for one run.
    pub per: u32,
    pub have: u32,
    /// Inputs in the run being worked on. They are `per`, unless the content has changed
    /// since the run began.
    pub taken: u32,
    /// Most a player can put in, or that products pile up to.
    pub limit: u32,
    /// The most that any recipe of a pattern takes in one run; 0 without a pattern.
    pub most: u32,
}

impl Part {
    pub fn new(content: &Content, item: ItemId, per: u32) -> Self {
        let liquid = content.item(item).is_some_and(|i| i.form == Form::Liquid);
        let limit = stack(content, item).max(per.saturating_mul(2));
        Self { item, liquid, per, have: 0, taken: 0, limit, most: 0 }
    }
    /// Mains share out once a second, so a machine has room for two seconds of its work.
    /// A run takes `work`, and a tick does `pace` of it.
    pub fn lasting(mut self, work: u64, pace: u64) -> Self {
        if self.liquid {
            let runs = (2 * TICKS_PER_SECOND * pace).div_ceil(work.max(1)) + 1;
            self.limit = self.limit.max(self.per.saturating_mul(u32::try_from(runs).unwrap_or(u32::MAX)));
        }
        self
    }
    fn has_room_for(&self, runs: u32) -> bool {
        u64::from(self.have) + u64::from(self.per) * u64::from(runs) <= u64::from(self.limit)
    }
    /// Belts bring only enough for two runs.
    fn wanted(&self) -> bool {
        self.have < self.per.max(self.most).saturating_mul(2)
    }
}

pub fn stack(content: &Content, item: ItemId) -> u32 {
    content.item(item).map_or(1, |i| i.stack.max(1))
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Job {
    Idle,
    Working,
    /// Finished, but there is no room for the products. The inputs still count as inside.
    Blocked,
}

/// Work that goes on by itself at `pace` per tick.
#[derive(Clone, Default)]
pub struct Run {
    /// Work left at tick `since`.
    left: u64,
    since: u64,
    pub pace: u64,
    pub done: u64,
}

impl Run {
    pub fn start(&mut self, now: u64, left: u64) {
        (self.left, self.since) = (left, now);
        self.done = if self.pace == 0 { NEVER } else { now + left.div_ceil(self.pace) };
    }
    /// Carries on at another pace. `running` says whether there is work at all.
    pub fn set_pace(&mut self, now: u64, pace: u64, running: bool) {
        let left = if running { self.left(now) } else { 0 };
        self.pace = pace;
        if running {
            self.start(now, left);
        }
    }
    pub fn left(&self, now: u64) -> u64 {
        self.left.saturating_sub(self.pace * (now - self.since))
    }
    fn overshoot(&self, now: u64) -> u64 {
        (self.pace * (now - self.since)).saturating_sub(self.left)
    }
}

/// One recipe of a pattern, with its amounts of every input and output of the pattern.
#[derive(Clone)]
pub struct Turn {
    pub recipe: RecipeId,
    pub takes: Vec<u32>,
    pub makes: Vec<u32>,
    pub work: u64,
}

/// A crafter with its recipe, or an extractor, which is a crafter without inputs.
#[derive(Clone)]
pub struct Works {
    pub recipe: Option<RecipeId>,
    /// The recipes a pattern works through, in their order; empty with fewer than two.
    /// `recipe`, `work` and the amounts of the parts are those of the one at `turn`.
    pub turns: Vec<Turn>,
    pub turn: usize,
    /// The machine can hold a pattern: its save says which recipes follow.
    pub pattern: bool,
    pub deposit: Option<Deposit>,
    pub inputs: Vec<Part>,
    pub outputs: Vec<Part>,
    /// Work of one run; 0 when there is nothing to do. At full power and the speed of 100%
    /// a tick of the plain machine does a million times `rate`.
    pub work: u64,
    pub rate: u64,
    /// How fast its tier is, in percent of the plain machine.
    pub gain: u32,
    /// Of its parts: every so many runs one takes nothing, and how many have begun since.
    pub free_every: u8,
    pub runs: u8,
    /// Of its craft: every so many runs with a by-product one gives more, and how many have
    /// ended since.
    pub extra_every: u8,
    pub extras: u8,
    /// What it draws while it works, at the speed of 100% and at the one that is set.
    pub watts: u32,
    pub draw: u32,
    /// Set by a player, in percent.
    pub speed: u8,
    pub job: Job,
    pub run: Run,
    pub share: Share,
}

/// What a machine that draws `watts` at 100% draws at another speed, rounded up. Between
/// the points of the curve it goes in straight lines, and from nothing to the first one.
fn power_at(curve: &[(u32, u32)], watts: u32, speed: u8) -> u32 {
    let speed = u64::from(speed);
    let mut from = (0, 0);
    for (x, y) in curve.iter().map(|(x, y)| (u64::from(*x), u64::from(*y))) {
        if speed <= x {
            let (wide, high) = (x - from.0, y - from.1);
            let watts = u64::from(watts) * (from.1 * wide + high * (speed - from.0));
            return watts.div_ceil(wide * 100).min(u64::from(u32::MAX)) as u32;
        }
        from = (x, y);
    }
    watts
}

/// The highest speed that can be set, in percent. `None` when there is nothing to set.
pub fn fastest(content: &Content, kind: Kind, boosts: u32) -> Option<u8> {
    let Kind::Machine(id) = kind else { return None };
    let machine = content.machine(id)?;
    let number = |name, without: u32| balance(content, name).unwrap_or(without);
    let most = number("speed_pct_most", 100).min(machine.speed_curve.last()?.0).min(MOST_SPEED);
    let with_parts = number("speed_pct_per_part", 0).saturating_mul(boosts);
    let speed = number("speed_pct_without_parts", 100).saturating_add(with_parts).min(most);
    matches!(machine.kind, MachineKind::Crafter | MachineKind::Extractor).then_some(speed.max(1) as u8)
}

/// A number of the balance files. A rule whose number is missing doesn't exist.
pub fn balance(content: &Content, name: &str) -> Option<u32> {
    content.balance.get(name).and_then(|n| u32::try_from(*n).ok())
}

/// A generator.
#[derive(Clone)]
pub struct Engine {
    pub watts: u32,
    /// How fast its tier burns fuel, in percent of the plain machine.
    pub burns: u32,
    /// Runs on water or wind.
    pub free: bool,
    /// In rising order of items, with the ticks one of each burns.
    pub fuels: Vec<(Part, u32)>,
    /// Liquids that it uses as it burns, with the amount a minute. `per` is for the fuel
    /// that lasts longest.
    pub needs: Vec<(Part, u32)>,
    /// What is burning: place in `fuels`.
    pub burning: Option<u8>,
    pub run: Run,
    /// What is left of the fuels, each item once. Belts take it away.
    pub outputs: Vec<Part>,
    pub leaves: Vec<Leaving>,
}

/// One fuel leaves this behind.
#[derive(Clone)]
pub struct Leaving {
    /// Places in `fuels` and `outputs`.
    pub fuel: u8,
    pub output: u8,
    pub amount: u32,
    pub per_fuel: u32,
    /// Pieces of the fuel that have burnt since the last time.
    pub burnt: u32,
}

/// A chest.
#[derive(Clone, Default)]
pub struct Store {
    pub slots: u16,
    /// In rising order, no zeros.
    pub items: Vec<(ItemId, u32)>,
    /// A rail yard, river dock or animal pen. They held nothing before, so what is inside them is
    /// saved after everything else, and old saves still load.
    pub later: bool,
    /// What it draws all the time: a station that works by force. 0 for a plain store.
    pub draw: u32,
    /// For what comes and goes with wagons and barges. Without room in all others.
    pub tank: Tank,
}

/// Stores force: a weight that is wound up with what the others leave, or a mill pond that
/// its river fills. It gives that back when the generators of its network are too weak.
///
/// Its charge is in watt-ticks and follows from `flow` and the time alone, so it may be
/// weighed at any tick.
#[derive(Clone, Default)]
pub struct Tower {
    /// At the tick `since`.
    pub charge: u64,
    /// In watts since then: more than 0 while it fills.
    pub flow: i64,
    pub since: u64,
    pub most: u64,
    /// What it takes from the generators, and what it gives.
    pub max_in: u32,
    pub max_out: u32,
    /// What its river pours in, whatever the network does.
    pub inflow: u32,
}

impl Tower {
    pub fn at(&self, now: u64) -> u64 {
        let past = i64::try_from(now - self.since).unwrap_or(i64::MAX);
        self.charge.saturating_add_signed(self.flow.saturating_mul(past)).min(self.most)
    }
    /// From now on it fills with `flow`.
    pub fn set(&mut self, now: u64, flow: i64) {
        (self.charge, self.since, self.flow) = (self.at(now), now, flow);
    }
    /// What it can give at most, evenly over the next second.
    pub fn can_give(&self, now: u64) -> u64 {
        u64::from(self.max_out).min(u64::from(self.inflow) + self.at(now) / TICKS_PER_SECOND)
    }
    pub fn gives(&self) -> u64 {
        (i64::from(self.inflow) - self.flow).max(0) as u64
    }
}

/// A clutch in a shaft line. Switched off it cuts the line. With a rank it opens by itself
/// before a pin would break, the lowest rank first, and only a player closes it again.
#[derive(Clone, Copy, Default)]
pub struct Clutch {
    pub rank: u8,
}

/// No clutch has a higher rank.
pub const MOST_RANK: u8 = 3;

/// A tank for one liquid at a time.
#[derive(Clone, Default)]
pub struct Tank {
    pub litres: u32,
    /// Says nothing while it is empty.
    pub item: ItemId,
    pub have: u32,
}

impl What {
    /// The tank of a cistern, a cross, or a yard for wagons and barges.
    pub fn tank(&self) -> Option<&Tank> {
        match self {
            What::Tank(t) => Some(t),
            What::Store(s) if s.tank.litres > 0 => Some(&s.tank),
            _ => None,
        }
    }
    pub fn tank_mut(&mut self) -> Option<&mut Tank> {
        match self {
            What::Tank(t) => Some(t),
            What::Store(s) if s.tank.litres > 0 => Some(&mut s.tank),
            _ => None,
        }
    }
}

/// Lifts liquid from the main at its entrance into the one at its exit. It holds nothing, and
/// draws its force as long as it is switched on, like a bellows that goes up and down.
#[derive(Clone, Default)]
pub struct Pump {
    /// The numbers of its openings.
    pub inlet: u8,
    pub outlet: u8,
    /// Litres a second.
    pub most: u32,
    pub watts: u32,
    pub lift_mm: u32,
    /// What went through in the last second, whether something waits before it, and what it
    /// is. For the eye only.
    pub moved: u32,
    pub waits: bool,
    pub item: Option<ItemId>,
}

/// Splitter, merger or sorter. Takes in one item per tick, from the entrances in turn or the
/// first that has one, for the exit that has waited longest.
#[derive(Clone, Default)]
pub struct Junction {
    pub turn_in: u8,
    /// The entrances don't take turns: the first in the order of the ports goes first.
    pub first: bool,
    pub exits: u8,
    /// See `order()`. In here and not in a list of its own, which would lie elsewhere in memory.
    pub order: [u8; MOST_EXITS],
    /// An item for each exit that waits for room on its belt. So a slow belt always finds
    /// its next item, also when goods come in seldom.
    pub held: [Option<ItemId>; MOST_EXITS],
    /// Of each exit of a sorter, and of a splitter with shares; others have none.
    pub filters: Vec<Filter>,
    /// With shares: what each exit has got in this round.
    pub given: [u8; MOST_EXITS],
    /// A post holds no item of its own.
    pub post: bool,
}

/// Everything of a site that nodes touch besides themselves.
#[derive(Clone, Default)]
pub struct Floor {
    pub belts: Slab<Belt>,
    pub clock: Clock,
    pub flows: Vec<Flows>,
    /// The recipe of a run that the node acting now has finished.
    pub finished: Option<RecipeId>,
}

impl Floor {
    pub fn flow(&mut self, item: ItemId) -> &mut Flows {
        let i = usize::from(item.0);
        if i >= self.flows.len() {
            self.flows.resize(i + 1, Flows::default());
        }
        &mut self.flows[i]
    }

    fn is_ready(&self, belt: u32) -> bool {
        belt != NONE && self.belts[belt].ready() <= self.clock.now
    }
    fn is_free(&self, belt: u32) -> bool {
        belt != NONE && self.belts[belt].free() <= self.clock.now
    }
    fn take(&mut self, belt: u32) -> Option<ItemId> {
        let b = &mut self.belts[belt];
        let item = b.pop(self.clock.now);
        if std::mem::take(&mut b.waiting) {
            self.clock.call(b.from, b.free());
        }
        item
    }
    fn put(&mut self, belt: u32, item: ItemId) {
        let b = &mut self.belts[belt];
        let was_empty = b.first().is_none();
        b.push(item, self.clock.now);
        if was_empty {
            self.clock.call(b.to, b.ready());
        }
    }
    /// When there will be room on this belt. If only its other end can tell, that end
    /// wakes us.
    fn when_free(&mut self, belt: u32) -> u64 {
        if belt == NONE {
            return NEVER;
        }
        let b = &mut self.belts[belt];
        let at = b.free();
        b.waiting |= at == NEVER;
        at
    }

    /// Takes one item from every entrance whose first item `accept` stows away.
    fn collect(&mut self, ins: &[u32], mut accept: impl FnMut(ItemId) -> bool) {
        for &b in ins {
            if self.is_ready(b) {
                if let Some(item) = self.belts[b].first() {
                    if accept(item) {
                        self.take(b);
                    }
                }
            }
        }
    }
    fn next_arrival(&self, ins: &[u32], wants: impl Fn(ItemId) -> bool) -> u64 {
        let wanted = ins.iter().filter(|b| **b != NONE && self.belts[**b].first().is_some_and(&wants));
        wanted.map(|b| self.belts[*b].ready()).min().unwrap_or(NEVER)
    }
}

impl Node {
    /// Makes speed and power fit to the grade. `repace` has to follow.
    /// `now` is the factory tick: what grows and what turns in water or wind follows the season.
    pub fn fit(&mut self, content: &Content, now: u64) {
        let season = content.season(now);
        let Kind::Machine(id) = self.kind else { return };
        let Some(m) = content.machine(id) else { return };
        match &mut self.what {
            What::Works(w) => {
                w.fit(content, id, m, self.grade, &self.parts, self.guild, self.aid);
                if w.deposit.is_some_and(|d| content.grows(d.item)) {
                    w.gain = percent(w.gain, content.season_pct(season, Yield::Field));
                }
            }
            // One that can't do its work any more has nothing to burn.
            What::Engine(e) if e.free || !e.fuels.is_empty() => {
                let (speed, power) = self.grade.percent(m);
                let force = craft(content, id, self.guild).map_or(100, |g| g.force_pct);
                (e.watts, e.burns) = (percent(percent(m.generates_w, speed), force), power);
                let driven = match m.source {
                    Some(Source::Water) => Some(Yield::Water),
                    Some(Source::Wind) => Some(Yield::Wind),
                    _ => None,
                };
                if let Some(driven) = driven {
                    e.watts = percent(e.watts, content.season_pct(season, driven));
                }
            }
            // A mill pond fills from its river as a wheel turns in it.
            What::Tower(t) if m.source == Some(Source::Water) => {
                t.inflow = percent(m.generates_w, content.season_pct(season, Yield::Water));
            }
            _ => {}
        }
    }

    /// A setting above what its speed parts allow comes down to that.
    pub fn slow_down(&mut self, content: &Content) {
        let Kind::Machine(id) = self.kind else { return };
        let most = fastest(content, self.kind, boosts(&self.parts));
        if let (What::Works(w), Some(most), Some(m)) = (&mut self.what, most, content.machine(id)) {
            w.set_speed(&m.speed_curve, w.speed.min(most));
        }
    }

    /// Does everything it can at this tick and gives back when it could do more. Two nodes
    /// that act at the same tick can't notice each other: an item put on a belt can be
    /// taken a tick later at the earliest, and an item taken off makes room at the other
    /// end only after the others moved up. So the order of nodes doesn't matter.
    pub fn act(&mut self, content: &Content, floor: &mut Floor) -> u64 {
        match &mut self.what {
            // Pipes fill and empty tanks: see `pipes.rs`.
            What::Nothing | What::Tank(_) | What::Tower(_) | What::Clutch(_) | What::Pump(_) => NEVER,
            What::Works(w) => w.act(self.on && (w.watts == 0 || self.net != NONE), &self.ins, &self.outs, floor),
            What::Engine(e) => e.act(&self.ins, &self.outs, floor),
            What::Store(s) => s.act(content, &self.ins, &self.outs, floor),
            What::Junction(j) => j.act(&self.ins, &self.outs, floor),
        }
    }
}

/// Rounded up.
fn percent(of: u32, pct: u32) -> u32 {
    (u64::from(of) * u64::from(pct)).div_ceil(100).min(u64::from(u32::MAX)) as u32
}

impl Works {
    /// See `Node::fit`.
    #[allow(clippy::too_many_arguments)]
    pub fn fit(
        &mut self,
        content: &Content,
        id: MachineId,
        m: &Machine,
        grade: Grade,
        parts: &Slots,
        guild: Option<Guild>,
        aid: Aid,
    ) {
        let Effects { speed, power, free_every, extra_every, most_setting } =
            effects(content, id, m, grade, parts, guild, aid);
        self.extra_every = extra_every;
        self.extras = if extra_every == 0 { 0 } else { self.extras.min(extra_every - 1) };
        self.free_every = free_every;
        self.runs = if free_every == 0 { 0 } else { self.runs.min(free_every - 1) };
        // A pattern draws what the machine draws, whichever recipe is on.
        let recipe = self.recipe.filter(|_| self.turns.is_empty()).and_then(|r| content.recipe(r));
        self.gain = speed;
        self.watts = percent(recipe.and_then(|r| r.power_w).unwrap_or(m.power_w), power);
        self.set_speed(&m.speed_curve, self.speed.min(most_setting));
    }
    /// Moves on to the recipe at `turn`.
    pub fn take_turn(&mut self, turn: usize) {
        let Some(next) = self.turns.get(turn) else { return };
        (self.turn, self.recipe, self.work) = (turn, Some(next.recipe), next.work);
        self.inputs.iter_mut().zip(&next.takes).for_each(|(p, per)| p.per = *per);
        self.outputs.iter_mut().zip(&next.makes).for_each(|(p, per)| p.per = *per);
    }
    /// The recipes chosen, the one being worked on first.
    pub fn chosen(&self) -> Vec<RecipeId> {
        if self.turns.is_empty() {
            return self.recipe.into_iter().collect();
        }
        self.turns.iter().cycle().skip(self.turn).take(self.turns.len()).map(|t| t.recipe).collect()
    }
    /// `curve` is that of the machine. Work that is done stays done, but `repace` has to
    /// follow.
    pub fn set_speed(&mut self, curve: &[(u32, u32)], speed: u8) {
        (self.speed, self.draw) = (speed, power_at(curve, self.watts, speed));
    }
    /// A crafter's run for which nothing left its inputs: only a part gives such a run.
    pub fn runs_for_free(&self) -> bool {
        let nothing = !self.inputs.is_empty() && self.inputs.iter().all(|p| p.taken == 0);
        self.deposit.is_none() && self.job != Job::Idle && nothing
    }
    /// Without such a part the run ends. Nothing goes with it, since nothing was taken.
    pub fn drop_free_run(&mut self) {
        if self.free_every == 0 && self.runs_for_free() {
            self.job = Job::Idle;
        }
    }
    pub fn supplied(&self) -> bool {
        self.work > 0 && self.missing().is_none()
    }
    pub fn has_room(&self) -> bool {
        self.too_much().is_none()
    }

    /// The first thing that is missing for the next run.
    pub fn missing(&self) -> Option<ItemId> {
        self.inputs.iter().find(|p| p.have < p.per).map(|p| p.item)
    }
    /// The first product that has no room.
    pub fn too_much(&self) -> Option<ItemId> {
        let twice = |i| i == 0 && self.gives_more();
        let full = |(i, p): &(usize, &Part)| !p.has_room_for(if twice(*i) { 2 } else { 1 });
        self.outputs.iter().enumerate().find(full).map(|(_, p)| p.item)
    }
    /// The run at work is one that gives its first product twice.
    pub fn gives_more(&self) -> bool {
        self.extra_every > 0 && self.outputs.len() > 1 && self.extras + 1 >= self.extra_every
    }
    /// After every change of `job` or of the pace.
    pub fn note(&mut self, now: u64) {
        self.share.set(now, self.job == Job::Working && self.run.pace > 0);
    }

    fn act(&mut self, may_start: bool, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        let now = floor.clock.now;
        // Work done beyond the end of a run counts for the next one if that starts now.
        let mut extra = 0;
        if self.job == Job::Working && self.run.done <= now {
            extra = self.run.overshoot(now);
            self.job = Job::Blocked;
        }
        if self.job == Job::Blocked && self.has_room() {
            for p in &mut self.inputs {
                let f = floor.flow(p.item);
                f.used = f.used.saturating_add(u64::from(std::mem::take(&mut p.taken)));
            }
            let more = self.gives_more();
            if self.extra_every > 0 && self.outputs.len() > 1 {
                self.extras = if more { 0 } else { self.extras + 1 };
            }
            for (i, p) in self.outputs.iter_mut().enumerate() {
                let made = if more && i == 0 { p.per.saturating_mul(2) } else { p.per };
                p.have += made;
                let f = floor.flow(p.item);
                let count = if self.recipe.is_some() { &mut f.made } else { &mut f.extracted };
                *count = count.saturating_add(u64::from(made));
            }
            self.job = Job::Idle;
            floor.finished = self.recipe;
            if !self.turns.is_empty() {
                self.take_turn((self.turn + 1) % self.turns.len());
            }
        }
        if self.job == Job::Idle && may_start && self.supplied() {
            // The run that a part gives for free needs its inputs there, but leaves them.
            let free = self.free_every > 0 && self.runs + 1 >= self.free_every;
            self.runs = if free || self.free_every == 0 { 0 } else { self.runs + 1 };
            for p in &mut self.inputs {
                p.taken = if free { 0 } else { p.per };
                p.have -= p.taken;
            }
            self.run.start(now, self.work.saturating_sub(extra).max(1));
            self.job = Job::Working;
        }
        self.note(now);

        let inputs = &mut self.inputs;
        floor.collect(ins, |item| match inputs.iter_mut().find(|p| p.item == item) {
            Some(p) if p.wanted() => {
                p.have += 1;
                true
            }
            _ => false,
        });
        let mut next = NEVER;
        for (port, &belt) in outs.iter().enumerate() {
            let mut waiting = self.outputs.iter_mut().filter(|p| !p.liquid).skip(port).step_by(outs.len());
            let mut waiting = waiting.by_ref().filter(|p| p.have > 0);
            if let Some(p) = waiting.next() {
                if floor.is_free(belt) {
                    floor.put(belt, p.item);
                    p.have -= 1;
                    if p.have == 0 && waiting.next().is_none() {
                        continue;
                    }
                }
                next = next.min(floor.when_free(belt));
            }
        }

        next = next.min(floor.next_arrival(ins, |i| self.inputs.iter().any(|p| p.item == i && p.wanted())));
        next.min(match self.job {
            Job::Working => self.run.done,
            Job::Blocked if self.has_room() => now + 1,
            Job::Idle if may_start && self.supplied() => now + 1,
            _ => NEVER,
        })
    }
}

/// How much burning for so long takes, in whole litres.
pub fn needed(per_min: u32, ticks: u32) -> u32 {
    let all = u64::from(per_min) * u64::from(ticks);
    u32::try_from(all.div_ceil(60 * TICKS_PER_SECOND)).unwrap_or(u32::MAX)
}

impl Engine {
    /// Can it give power right now?
    pub fn fuelled(&self) -> bool {
        self.free || self.burning.is_some() || self.ready().is_some()
    }
    /// The first fuel that is there, with enough of everything else to burn all of it.
    fn ready(&self) -> Option<usize> {
        let enough = |ticks| self.needs.iter().all(|(p, per_min)| p.have >= needed(*per_min, ticks));
        let fuels = self.fuels.iter().enumerate();
        fuels.into_iter().position(|(i, (p, ticks))| p.have > 0 && enough(*ticks) && self.has_room(i))
    }
    /// Is there room for all that the next piece of this fuel would leave?
    fn has_room(&self, fuel: usize) -> bool {
        self.leaves.iter().filter(|l| usize::from(l.fuel) == fuel && l.burnt + 1 >= l.per_fuel).all(|l| {
            let p = &self.outputs[usize::from(l.output)];
            p.have.saturating_add(l.amount) <= p.limit
        })
    }
    pub fn parts(&self) -> impl Iterator<Item = &Part> {
        self.fuels.iter().chain(&self.needs).map(|(p, _)| p)
    }
    pub fn parts_mut(&mut self) -> impl Iterator<Item = &mut Part> {
        self.fuels.iter_mut().chain(&mut self.needs).map(|(p, _)| p)
    }

    fn act(&mut self, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        let now = floor.clock.now;
        // What the last piece lacked to the end of its last tick comes from the next ones.
        let mut lacked = 0;
        if self.burning.is_some() && self.run.done <= now {
            lacked = self.run.overshoot(now);
            self.burning = None;
        }
        while self.burning.is_none() && self.run.pace > 0 {
            let Some(i) = self.ready() else { break };
            let (p, ticks) = &mut self.fuels[i];
            for (need, per_min) in &mut self.needs {
                let n = needed(*per_min, *ticks);
                need.have -= n;
                let f = floor.flow(need.item);
                f.used = f.used.saturating_add(n.into());
            }
            p.have -= 1;
            let f = floor.flow(p.item);
            f.burnt = f.burnt.saturating_add(1);
            for l in self.leaves.iter_mut().filter(|l| usize::from(l.fuel) == i) {
                l.burnt += 1;
                if l.burnt >= l.per_fuel {
                    l.burnt = 0;
                    let out = &mut self.outputs[usize::from(l.output)];
                    out.have += l.amount;
                    let f = floor.flow(out.item);
                    f.made = f.made.saturating_add(l.amount.into());
                }
            }
            let heat = u64::from(*ticks) * 100;
            if heat > lacked {
                self.run.start(now, heat - lacked);
                self.burning = Some(i as u8);
            }
            lacked = lacked.saturating_sub(heat);
        }
        let fuels = &mut self.fuels;
        floor.collect(ins, |item| match fuels.iter_mut().find(|(p, _)| p.item == item) {
            Some((p, _)) if p.wanted() => {
                p.have += 1;
                true
            }
            _ => false,
        });
        let mut next = NEVER;
        for (port, &belt) in outs.iter().enumerate() {
            let waiting = self.outputs.iter_mut().skip(port).step_by(outs.len()).find(|p| p.have > 0);
            if let Some(p) = waiting {
                if floor.is_free(belt) {
                    floor.put(belt, p.item);
                    p.have -= 1;
                }
                next = next.min(floor.when_free(belt));
            }
        }
        let arrival = floor.next_arrival(ins, |i| self.fuels.iter().any(|(p, _)| p.item == i && p.wanted()));
        next.min(arrival).min(match self.burning {
            Some(_) => self.run.done,
            None if self.run.pace > 0 && self.fuelled() && !self.free => now + 1,
            None => NEVER,
        })
    }
}

impl Store {
    /// How many more of this item fit.
    pub fn room(&self, content: &Content, item: ItemId) -> u32 {
        let slots = |i: ItemId, n: u32| u64::from(n.div_ceil(stack(content, i)));
        let used: u64 = self.items.iter().filter(|(i, _)| *i != item).map(|(i, n)| slots(*i, *n)).sum();
        let most = u64::from(self.slots).saturating_sub(used) * u64::from(stack(content, item));
        most.min(u64::from(u32::MAX)).saturating_sub(u64::from(self.count(item))) as u32
    }
    fn count(&self, item: ItemId) -> u32 {
        self.items.binary_search_by_key(&item, |e| e.0).map_or(0, |i| self.items[i].1)
    }
    /// The caller has made sure that they fit.
    pub fn add(&mut self, item: ItemId, amount: u32) {
        match self.items.binary_search_by_key(&item, |e| e.0) {
            Ok(i) => self.items[i].1 = self.items[i].1.saturating_add(amount),
            Err(i) => self.items.insert(i, (item, amount)),
        }
    }

    fn act(&mut self, content: &Content, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        floor.collect(ins, |item| {
            let fits = self.room(content, item) > 0;
            if fits {
                self.add(item, 1);
            }
            fits
        });
        let mut next = NEVER;
        for &belt in outs {
            let Some((item, n)) = self.items.first_mut() else { break };
            if floor.is_free(belt) {
                floor.put(belt, *item);
                *n -= 1;
                if *n == 0 {
                    self.items.remove(0);
                }
            }
        }
        if !self.items.is_empty() {
            next = outs.iter().map(|b| floor.when_free(*b)).min().unwrap_or(NEVER);
        }
        next.min(floor.next_arrival(ins, |i| self.room(content, i) > 0))
    }
}

impl Junction {
    /// With at most `MOST_EXITS`.
    pub fn new(exits: usize, sorts: bool, first: bool) -> Self {
        Self {
            first,
            exits: exits as u8,
            turn_in: 0,
            order: std::array::from_fn(|i| i as u8),
            held: [None; MOST_EXITS],
            filters: vec![Filter::Anything {}; if sorts { exits } else { 0 }],
            given: [0; MOST_EXITS],
            post: false,
        }
    }

    /// All exits, first the one that has got nothing for the longest time.
    pub fn order(&self) -> &[u8] {
        &self.order[..usize::from(self.exits)]
    }

    pub fn has_shares(&self) -> bool {
        self.filters.iter().any(|f| matches!(f, Filter::Share { .. }))
    }

    /// How many items this exit gets in each round.
    pub fn share(&self, exit: usize) -> u8 {
        match self.filters.get(exit) {
            Some(Filter::Share { parts }) => *parts,
            _ => 1,
        }
    }

    /// The first exit in `order` that is `open` and lets this item through. Those that are
    /// `soon` out of goods come before the others, and those for overflow after all.
    fn exit_for(&self, item: ItemId, open: impl Fn(usize) -> bool, soon: impl Fn(usize) -> bool) -> Option<usize> {
        if self.filters.is_empty() {
            let mut all = self.order().iter().map(|o| usize::from(*o)).filter(|o| open(*o));
            let first = all.next()?;
            // Mostly there is nothing to choose.
            let good = self.exits == 1 || soon(first);
            return if good { Some(first) } else { all.find(|o| soon(*o)).or(Some(first)) };
        }
        if self.has_shares() {
            // One that still has something to get in this round; if none that is open has,
            // the next round begins.
            let rank = |o: &usize| (self.given[*o] >= self.share(*o), !soon(*o));
            return self.order().iter().map(|o| usize::from(*o)).filter(|o| open(*o)).min_by_key(rank);
        }
        let names = |f: &Filter| matches!(f, Filter::Items { items } if items.contains(&item));
        let named = self.filters.iter().any(names);
        let mut best = None;
        for o in self.order().iter().map(|o| usize::from(*o)).filter(|o| open(*o)) {
            let fits = match self.filters.get(o) {
                None | Some(Filter::Anything {} | Filter::Overflow {} | Filter::Share { .. }) => true,
                Some(Filter::Nothing {}) => false,
                Some(f @ Filter::Items { .. }) => names(f),
                Some(Filter::Unnamed {}) => !named,
            };
            if !fits {
                continue;
            }
            let rank = (self.filters.get(o) == Some(&Filter::Overflow {}), !soon(o));
            if rank == (false, false) {
                return Some(o);
            }
            if best.is_none_or(|(r, _)| rank < r) {
                best = Some((rank, o));
            }
        }
        best.map(|(_, o)| o)
    }

    /// Would no exit with a belt ever take this item?
    pub fn is_lost(&self, item: ItemId, outs: &[u32]) -> bool {
        self.exit_for(item, |o| outs[o] != NONE, |_| true).is_none()
    }

    fn act(&mut self, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        for (held, &belt) in self.held.iter_mut().zip(outs) {
            if held.is_some() && floor.is_free(belt) {
                held.take().into_iter().for_each(|item| floor.put(belt, item));
            }
        }
        let mut turn = if self.first { 0 } else { usize::from(self.turn_in) };
        for _ in ins {
            let entrance = ins[turn];
            turn = if turn + 1 == ins.len() { 0 } else { turn + 1 };
            if !floor.is_ready(entrance) {
                continue;
            }
            let from = &floor.belts[entrance];
            // The next item comes a gap later at the earliest: too late for some exits.
            let soon = |o: usize| floor.belts[outs[o]].free_within(from.gap, floor.clock.now);
            let Some(item) = from.first() else { continue };
            let open = |o| self.is_open(o, outs) && (!self.post || floor.is_free(outs[o]));
            let Some(o) = self.exit_for(item, open, soon) else { continue };
            floor.take(entrance);
            if self.has_shares() {
                if self.given[o] >= self.share(o) {
                    self.given = [0; MOST_EXITS];
                }
                self.given[o] += 1;
            }
            if floor.is_free(outs[o]) {
                floor.put(outs[o], item);
            } else {
                self.held[o] = Some(item);
            }
            if !self.first {
                self.turn_in = turn as u8;
            }
            let mut served = self.order().iter().position(|x| usize::from(*x) == o).unwrap_or(0) + 1;
            while served < usize::from(self.exits) {
                self.order.swap(served - 1, served);
                served += 1;
            }
            break;
        }
        let (mut next, mut open) = (NEVER, false);
        for (held, &belt) in self.held.iter().zip(outs) {
            if held.is_some() {
                next = next.min(floor.when_free(belt));
            } else {
                open |= belt != NONE;
            }
        }
        // A post waits for the belt behind it.
        if self.post && open && !floor.is_free(outs[0]) {
            next = next.min(floor.when_free(outs[0]));
            open = false;
        }
        // What comes next can only go on if there is a place for it.
        if open {
            let goes =
                |item| self.filters.is_empty() || self.exit_for(item, |o| self.is_open(o, outs), |_| true).is_some();
            next = next.min(floor.next_arrival(ins, goes).max(floor.clock.now + 1));
        }
        next
    }

    fn is_open(&self, exit: usize, outs: &[u32]) -> bool {
        outs[exit] != NONE && self.held[exit].is_none()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// So that parts only need to be counted later.
    #[test]
    fn parts_allow_more_speed() {
        let folder = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data");
        let c = Content::load(&folder).unwrap();
        let kind = |name| Kind::Machine(c.find_machine(name).unwrap());
        assert_eq!(
            [0, 1, 2, 3, 9].map(|parts| fastest(&c, kind("hearth"), parts)),
            [100, 150, 200, 250, 250].map(Some)
        );
        assert_eq!([kind("water_wheel"), kind("chest")].map(|k| fastest(&c, k, 0)), [None, None]);
    }

    #[test]
    fn power_is_rounded_up() {
        let curve = [(25, 20), (100, 100)];
        let at = |speed| power_at(&curve, 1000, speed);
        // From nothing to the first point: 8 W for each percent. Then 10.67 W.
        assert_eq!([1, 25, 26, 99, 100].map(at), [8, 200, 211, 990, 1000]);
        assert_eq!((power_at(&curve, 1, 1), power_at(&curve, 0, 1), power_at(&[], 7, 100)), (1, 0, 7));
    }
}
