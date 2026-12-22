//! Raids between two teams of this world. They need no portal and no ledger: raiders walk
//! onto the raided team's land, and are home again when they walk off it. Until then what
//! they took is in their sack, which belongs to nobody yet.

use crate::commands::{Who, HAND_REACH_MM};
use crate::World;
use ff_api::{Audience, BuildKind, EntityId, Event, PlayerId, RaidSide, Refusal, SiteChange, Stack, TeamId};
use ff_base::{wire_struct, TICKS_PER_SECOND};
use ff_building::Shape;
use ff_content::{Content, Form, ItemId};
use ff_players::{body, Bag};
use ff_raids::{RaidId, WallNow};
use std::collections::{BTreeMap, BTreeSet};

/// Ids that a lobby gives out are below this.
const OWN_RAIDS: u64 = 1 << 63;
/// Defenders this near to a wall fight for it.
const GUARD_MM: u64 = 5000;

type Goods = BTreeMap<ItemId, u64>;

wire_struct! {
    /// The other half of a raid inside this world.
    #[derive(Copy)]
    pub struct Match { pub raiding: u64, pub raiders: TeamId, pub raided: TeamId }
}

wire_struct! {
    #[derive(Default)]
    pub struct Raiders {
        /// By the raid of the raided team.
        pub matches: BTreeMap<u64, Match>,
        pub sacks: BTreeMap<PlayerId, Goods>,
        /// What waits for a player or team until somebody has room for it.
        pub brought: BTreeMap<PlayerId, Goods>,
        pub returned: BTreeMap<TeamId, Goods>,
        /// Walls that lie open, until their raid is over and nobody stands in them.
        pub broken: BTreeSet<EntityId>,
    }
}

fn add(to: &mut Goods, goods: Goods) {
    for (item, n) in goods {
        let sum = to.entry(item).or_default();
        *sum = sum.saturating_add(n);
    }
}

fn as_much_as_fits(content: &Content, bag: &mut Bag, item: ItemId, amount: u64) -> u32 {
    let mut left = u32::try_from(amount).unwrap_or(u32::MAX);
    let (mut fits, mut try_now) = (0, left);
    while try_now > 0 {
        if bag.add(content, &[Stack { item, amount: try_now }]).is_ok() {
            fits += try_now;
            left -= try_now;
            try_now = left.min(try_now);
        } else {
            try_now /= 2;
        }
    }
    fits
}

impl Raiders {
    /// Everything that is in no bag and no store.
    pub fn goods(&self) -> impl Iterator<Item = (ItemId, u64)> + '_ {
        let all = self.sacks.values().chain(self.brought.values()).chain(self.returned.values());
        all.flatten().map(|(item, n)| (*item, *n))
    }

    pub fn sound(&self) -> bool {
        self.goods().all(|(_, n)| n > 0)
    }

    fn sack_to_team(&mut self, team: TeamId, player: PlayerId) {
        if let Some(sack) = self.sacks.remove(&player) {
            add(self.returned.entry(team).or_default(), sack);
        }
    }

    fn sack_to_player(&mut self, player: PlayerId) {
        if let Some(sack) = self.sacks.remove(&player) {
            add(self.brought.entry(player).or_default(), sack);
        }
    }
}

/// Opening.
impl World {
    /// Teams at the same stage or one apart raid each other in a ring, so that with three or
    /// more nobody is raided by the team they raid. Each hour the ring is another one.
    pub(crate) fn match_here(&mut self, hour: u32) -> Result<(), Refusal> {
        let now = self.tick();
        if self.hours.raids.needs_match(now) != Some(hour) {
            return Err(Refusal::Invalid {});
        }
        let mut teams: Vec<(u32, TeamId)> = Vec::new();
        let mut alone: Vec<TeamId> = Vec::new();
        for team in self.hours.raids.bound_teams() {
            match self.raid_stage(team) {
                Ok(stage) if self.hours.raids.can_be_raided(&self.hours.rules, team, hour) => teams.push((stage, team)),
                _ => alone.push(team),
            }
        }
        teams.sort_unstable();
        let mut number = 0;
        for ring in rings(&teams) {
            if ring.len() < 2 {
                alone.extend(ring.iter().map(|(_, team)| *team));
                continue;
            }
            let turn = 1 + hour as usize % (ring.len() - 1);
            for (n, (_, team)) in ring.iter().enumerate() {
                let (_, raided) = ring[(n + turn) % ring.len()];
                self.open_here(hour, number, *team, raided)?;
                number += 1;
            }
        }
        alone.into_iter().try_for_each(|team| self.no_raid(team, hour))
    }

    fn open_here(&mut self, hour: u32, number: u64, raiders: TeamId, raided: TeamId) -> Result<(), Refusal> {
        let id = OWN_RAIDS | u64::from(hour) << 16 | number << 1;
        let here = |team| self.players.all().filter(|(_, p)| p.here && p.team == team).count().clamp(1, 255) as u8;
        // Never more of them than there are to defend.
        let most = here(raiders).min(here(raided));
        self.raid_opens(id, hour, raided, RaidSide::Raided {}, most)?;
        self.raid_opens(id | 1, hour, raiders, RaidSide::Raiding {}, most)?;
        self.hours.raiders.matches.insert(id, Match { raiding: id | 1, raiders, raided });
        Ok(())
    }
}

/// Cuts sorted teams into groups whose stages lie at most one apart.
fn rings(teams: &[(u32, TeamId)]) -> Vec<&[(u32, TeamId)]> {
    let mut all = Vec::new();
    let mut rest = teams;
    while let Some((lowest, _)) = rest.first() {
        let n = rest.partition_point(|(stage, _)| *stage <= lowest + 1);
        let (ring, more) = rest.split_at(n);
        all.push(ring);
        rest = more;
    }
    all
}

/// Coming and going.
impl World {
    /// Once every tick.
    pub(crate) fn tick_raiders(&mut self) {
        let now = self.tick();
        let raids = &self.hours.raids;
        self.hours.raiders.matches.retain(|id, m| raids.is_running(RaidId(*id)) || raids.is_running(RaidId(m.raiding)));
        self.let_in_and_out(now);
        if now.is_multiple_of(TICKS_PER_SECOND) {
            self.mend_walls();
            self.hand_out();
        }
    }

    fn stands_on_land_of(&self, player: PlayerId, team: TeamId) -> bool {
        let pos = self.players.get(player).map(|p| p.pos);
        pos.is_some_and(|p| self.owner(self.map.site_at(p.x, p.z)) == Some(team))
    }

    fn let_in_and_out(&mut self, now: u64) {
        let inside: BTreeMap<PlayerId, (RaidId, TeamId)> =
            self.hours.raids.visitors().map(|(player, raid, team)| (player, (raid, team))).collect();
        for (id, m) in self.hours.raiders.matches.clone() {
            if !self.hours.raids.is_running(RaidId(id)) {
                continue;
            }
            let theirs = self.players.all().filter(|(_, p)| p.team == m.raiders && p.here);
            for player in theirs.map(|(player, _)| player).collect::<Vec<_>>() {
                let there = self.stands_on_land_of(player, m.raided);
                match (there, inside.contains_key(&player)) {
                    (true, false) => self.raider_comes(now, player, m, RaidId(id)),
                    (false, true) => self.raider_goes(now, player),
                    _ => {}
                }
            }
        }
    }

    /// Who may not come in, because they died in this raid or were here a moment ago, can walk
    /// around there and do nothing.
    fn raider_comes(&mut self, now: u64, player: PlayerId, m: Match, raid: RaidId) {
        let hours = &mut self.hours;
        if hours.raids.cross(&hours.rules, now, RaidId(m.raiding), player, m.raiders).is_err() {
            return;
        }
        if hours.raids.admit(now, raid, player).is_err() {
            hours.raids.home_again(&hours.rules, now, player, true);
        }
    }

    /// Refused for a while after a hit: then the raider is still a raider, also out there.
    fn raider_goes(&mut self, now: u64, player: PlayerId) {
        let hours = &mut self.hours;
        if hours.raids.leave(&hours.rules, now, player).is_ok() {
            hours.raids.home_again(&hours.rules, now, player, true);
            hours.raiders.sack_to_player(player);
        }
    }

    /// The raid is over for them, dead or alive, and the sack stays with those it came from.
    pub(crate) fn raider_is_out(&mut self, raid: RaidId, player: PlayerId, alive: bool) {
        let Some(m) = self.hours.raiders.matches.get(&raid.0).copied() else { return };
        let now = self.tick();
        self.hours.raiders.sack_to_team(m.raided, player);
        let hours = &mut self.hours;
        hours.raids.home_again(&hours.rules, now, player, alive);
        let Some(team) = self.players.get(player).map(|p| p.team) else { return };
        let _ = self.animals.dismount(player, &*self.map, &(&*self.map, &self.building));
        self.players.put(player, self.map.start(team));
        self.stand_free(player);
    }

    pub(crate) fn raider_is_gone(&mut self, player: PlayerId) {
        let now = self.tick();
        if let Some(pos) = self.players.get(player).map(|p| p.pos) {
            let dropped = self.hours.raids.disconnected(now, player, pos);
            self.carry_out(dropped.into_iter().collect());
        }
    }

    pub(crate) fn raider_is_back(&mut self, player: PlayerId) {
        self.hours.raids.connected(player);
    }

    /// Whether a blow of one player may take life from another: only between raiders and the
    /// team they raid.
    pub fn may_hurt(&self, from: PlayerId, to: PlayerId) -> bool {
        let raids = |raider, other| {
            let raided = self.hours.raids.visitors().find(|(player, ..)| *player == raider).map(|(_, _, team)| team);
            raided.is_some() && raided == self.players.get(other).map(|p| p.team)
        };
        raids(from, to) || raids(to, from)
    }

    /// What was brought or came back goes into the bags of those it belongs to, as it fits.
    fn hand_out(&mut self) {
        let brought = self.hours.raiders.brought.keys().copied();
        let mut to: Vec<(PlayerId, Option<TeamId>)> = brought.map(|player| (player, None)).collect();
        for team in self.hours.raiders.returned.keys().filter(|team| !self.hours.raids.is_raided(**team)) {
            let members = self.players.all().filter(|(_, p)| p.here && p.team == *team);
            to.extend(members.filter(|(id, _)| self.stands_on_land_of(*id, *team)).map(|(id, _)| (id, Some(*team))));
        }
        for (player, team) in to {
            let Some(p) = self.players.get(player).filter(|p| p.here) else { continue };
            let raiders = &mut self.hours.raiders;
            let goods = match team {
                Some(team) => raiders.returned.get(&team),
                None => raiders.brought.get(&player),
            };
            let (mut bag, mut left, mut got) = (p.bag.clone(), Goods::new(), Vec::new());
            for (item, n) in goods.into_iter().flatten() {
                let fits = as_much_as_fits(&self.content, &mut bag, *item, *n);
                if fits > 0 {
                    got.push(Stack { item: *item, amount: fits });
                }
                if *n > fits.into() {
                    left.insert(*item, n - u64::from(fits));
                }
            }
            let who = Who { id: player, team: p.team, pos: p.pos };
            match (team, left.is_empty()) {
                (Some(team), true) => drop(raiders.returned.remove(&team)),
                (Some(team), false) => drop(raiders.returned.insert(team, left)),
                (None, true) => drop(raiders.brought.remove(&player)),
                (None, false) => drop(raiders.brought.insert(player, left)),
            }
            if !got.is_empty() {
                self.set_bag(who, bag);
                self.got(who, &got);
            }
        }
    }
}

/// What raiders do there.
impl World {
    /// Whether this player is raiding the team that this belongs to.
    pub(crate) fn raids_at(&self, who: Who, entity: EntityId) -> bool {
        let owner = self.building.get(entity).map(|b| b.team);
        owner.is_some() && self.hours.raids.visitors().any(|(player, _, team)| player == who.id && Some(team) == owner)
    }

    fn within_reach(&self, who: Who, entity: EntityId) -> Result<(), Refusal> {
        let far = self.building.distance(&self.content, entity, who.pos).ok_or(Refusal::NoSuchThing {})?;
        (far <= HAND_REACH_MM).then_some(()).ok_or(Refusal::TooFar {})
    }

    /// One blow against a wall, floor, door or gate of the raided team.
    pub(crate) fn strike_wall(&mut self, who: Who, wall: EntityId) -> Result<(), Refusal> {
        let built = self.building.get(wall).ok_or(Refusal::NoSuchThing {})?;
        let owner = built.team;
        let Shape::Block { kind: BuildKind::Structure { id }, pos, .. } = built.shape else {
            return Err(Refusal::NotPossibleHere {});
        };
        self.within_reach(who, wall)?;
        if self.building.is_broken(wall) {
            return Err(Refusal::NotPossibleHere {});
        }
        let near = |pos| self.building.distance(&self.content, wall, pos).is_some_and(|far| far <= GUARD_MM);
        let guards = self.players.all().filter(|(_, p)| p.here && p.team == owner && near(p.pos)).count();
        let health = self.content.structure(id).ok_or(Refusal::NoSuchThing {})?.health;
        // Walls can't be fed yet, so nobody pays for a hungry one.
        let state = WallNow { health, fed: true, guards: guards.min(255) as u8 };
        let now = self.tick();
        let hours = &mut self.hours;
        let blow = hours.raids.strike_wall(&hours.rules, now, who.id, wall, owner, state)?;
        if blow.first {
            self.tell_team(owner, Event::WallAttacked { structure: wall });
        }
        if blow.breaks {
            self.hours.raiders.broken.insert(wall);
            self.building.set_broken(wall, true);
            self.tell_team(owner, Event::WallBroken { structure: wall });
            self.events.push((Audience::Place { pos }, Event::WallBroken { structure: wall }));
        }
        Ok(())
    }

    /// Broken walls stand again once the raid is over: raids cost goods, never a rebuilt base.
    fn mend_walls(&mut self) {
        for wall in self.hours.raiders.broken.clone() {
            let shape = self.building.get(wall).map(|b| (b.team, b.shape.clone()));
            let Some((team, Shape::Block { pos, .. })) = shape else {
                self.hours.raiders.broken.remove(&wall);
                continue;
            };
            let people = self.bodies().map(|(_, p)| body(p.pos));
            let bodies: Vec<_> = people.chain(self.animals.in_the_way(team)).collect();
            if self.hours.raids.is_broken(wall) || !self.building.may_stand_again(wall, &bodies) {
                continue;
            }
            self.hours.raiders.broken.remove(&wall);
            self.building.set_broken(wall, false);
            self.events.push((Audience::Place { pos }, Event::WallStands { structure: wall }));
        }
    }

    /// Goods from a machine or store of the raided team.
    pub(crate) fn fill_sack(&mut self, who: Who, entity: EntityId, stack: Stack) -> Result<(), Refusal> {
        self.within_reach(who, entity)?;
        let built = self.building.get(entity).ok_or(Refusal::NoSuchThing {})?;
        let (owner, site) = (built.team, built.site);
        let item = self.content.item(stack.item).ok_or(Refusal::NoSuchThing {})?;
        if item.form != Form::Solid {
            return Err(Refusal::NotPossibleHere {});
        }
        // A key part is worth more than any sack, and has its own rules.
        if self.content.machines.iter().flat_map(|m| &m.tiers).any(|t| t.key_part == Some(stack.item)) {
            return Err(Refusal::NotPossibleHere {});
        }
        let change = SiteChange::Take { entity, item: stack.item, amount: stack.amount };
        self.factory.check(&self.content, site, &change)?;
        let value = u64::from(item.value).saturating_mul(stack.amount.into());
        let now = self.tick();
        let hours = &mut self.hours;
        hours.raids.fill_sack(&hours.rules, now, who.id, owner, value, true)?;
        let room = hours.raids.room_in_sack(&hours.rules, who.id);
        let sack = hours.raiders.sacks.entry(who.id).or_default();
        add(sack, Goods::from([(stack.item, stack.amount.into())]));
        self.change(site, change);
        self.tell(who.id, Event::InSack { item: stack.item, amount: stack.amount, room });
        Ok(())
    }

    /// Everything that belongs to raids and is in no bag or store.
    pub(crate) fn loot(&self) -> impl Iterator<Item = (ItemId, u64)> + '_ {
        self.hours.raiders.goods()
    }

    /// After loading: the building doesn't remember what is broken.
    pub(crate) fn break_again(&mut self) {
        for wall in self.hours.raiders.broken.clone() {
            self.building.set_broken(wall, true);
        }
    }

    /// Whether what a save says about raiders fits the rest of it.
    pub(crate) fn raiders_fit(&self) -> bool {
        let raiders = &self.hours.raiders;
        let players = raiders.sacks.keys().chain(raiders.brought.keys());
        let teams =
            raiders.returned.keys().copied().chain(raiders.matches.values().flat_map(|m| [m.raiders, m.raided]));
        let structure = |wall: &EntityId| {
            let built = self.building.get(*wall).map(|b| &b.shape);
            matches!(built, Some(Shape::Block { kind: BuildKind::Structure { .. }, .. }))
        };
        raiders.sound()
            && raiders.goods().all(|(item, _)| self.content.item(item).is_some())
            && players.into_iter().all(|p| self.players.get(*p).is_some())
            && raiders.sacks.keys().all(|p| self.hours.raids.visitors().any(|(v, ..)| v == *p))
            && teams.into_iter().all(|t| self.progress.team(t).is_some())
            && raiders.broken.iter().all(structure)
    }
}
