//! Game in the wild: where it lives, what scares it, and what an arrow in it brings.

use crate::commands::{Who, HAND_REACH_MM};
use crate::{Parcel, World};
use ff_animals::way::Land;
use ff_animals::wild::{mix, Seen, Shot, Wild, WildRules};
use ff_api::{Event, Ground, PlayerId, Stack};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_content::Content;
use ff_terrain::Map;

/// The game looks around this often, in steps.
const LOOK_EVERY: u64 = 6;
/// Two of three animals live around a place where teams start, not nearer than this.
const NEAR_MM: i64 = 40_000;
const FAR_MM: i64 = 160_000;
/// The others live anywhere this far around the first start.
const ANYWHERE_MM: i64 = 1_000_000;

/// The game of a new or a loaded world. The homes follow from the seed and the land.
pub(crate) fn wild(content: &Content, map: &Map, seed: u64) -> Wild {
    let rules = WildRules::new(content);
    let starts = u64::from(map.starts().max(1));
    let homes = (0..u64::from(rules.animals)).map(|i| home(map, seed, i, starts)).collect();
    Wild::new(rules, seed, homes)
}

/// A dry, gentle place. If the land offers none, a start: somebody will chase it away.
fn home(map: &Map, seed: u64, i: u64, starts: u64) -> (i32, i32) {
    let team = ff_api::TeamId((i % starts) as u16);
    let near = i % 3 != 2;
    let centre = map.start(if near { team } else { ff_api::TeamId(0) });
    let reach = if near { FAR_MM } else { ANYWHERE_MM };
    for n in 0..64u64 {
        let r = mix(seed ^ 0x57A6, i + 1, n);
        let span = 2 * reach as u64 + 1;
        let (dx, dz) = (((r % span) as i64) - reach, (((r >> 32) % span) as i64) - reach);
        if dx.abs() < NEAR_MM && dz.abs() < NEAR_MM {
            continue;
        }
        let (x, z) = ((i64::from(centre.x) + dx) as i32, (i64::from(centre.z) + dz) as i32);
        if fit(map, x, z) {
            return (x, z);
        }
    }
    (centre.x, centre.z)
}

/// Land an animal walks on.
fn fit(map: &Map, x: i32, z: i32) -> bool {
    map.inside(x, z) && map.land().water(x, z).is_none() && map.land().slope(x, z) < 600
}

impl World {
    pub fn wild(&self) -> &Wild {
        &self.wild
    }

    /// The game that may be within `reach` of one of the places, where it is at a step.
    pub fn game_near<'a>(&'a self, step: u64, places: &'a [(i32, i32)], reach: u64) -> Vec<Seen> {
        let solids = (&*self.map, &self.building);
        self.wild.near(Land { ground: &*self.map, solids: &solids }, step, places, reach).collect()
    }

    /// One animal at a step, unless it is gone for now.
    pub fn game(&self, id: u16, step: u64) -> Option<Seen> {
        let solids = (&*self.map, &self.building);
        self.wild.look(Land { ground: &*self.map, solids: &solids }, id, step)
    }

    /// Who comes too near sends the game running.
    pub(crate) fn tick_wild(&mut self) {
        if !self.step.is_multiple_of(LOOK_EVERY) {
            return;
        }
        if self.step.is_multiple_of(STEPS_PER_SECOND) {
            self.wild.tidy(self.step);
        }
        let rules = self.wild.rules();
        let (still, walk, run) = (rules.wary_still_mm, rules.wary_walk_mm, rules.wary_run_mm);
        let riders: Vec<PlayerId> = self.animals.all().filter_map(|(_, m)| m.rider).collect();
        let people: Vec<(Pos, u64)> = self
            .bodies()
            .map(|(id, p)| {
                let moves = p.here && (p.input.right != 0 || p.input.forward != 0);
                // Somebody with a bow or a blade in the hand creeps.
                let wary = match () {
                    () if riders.contains(&id) => run,
                    () if self.fights.is_armed(id) => still.midpoint(walk),
                    () if moves && p.input.sprint => run,
                    () if moves => walk,
                    () => still,
                };
                (p.pos, wary)
            })
            .collect();
        if people.is_empty() {
            return;
        }
        let step = self.step;
        let places: Vec<(i32, i32)> = people.iter().map(|(p, _)| (p.x, p.z)).collect();
        let farthest = people.iter().map(|(_, wary)| *wary).max().unwrap_or(0);
        let scared: Vec<(u16, (i32, i32))> = self
            .game_near(step, &places, farthest)
            .into_iter()
            .filter(|a| !a.fleeing)
            .filter_map(|a| {
                let near = |(p, wary): &&(Pos, u64)| Pos::new(p.x, 0, p.z).within(Pos::new(a.x, 0, a.z), *wary);
                people.iter().find(near).map(|(p, _)| (a.id, (p.x, p.z)))
            })
            .collect();
        let solids = (&*self.map, &self.building);
        let land = Land { ground: &*self.map, solids: &solids };
        for (id, from) in scared {
            let map = &self.map;
            self.wild.scare(land, id, step, from, |x, z| fit(map, x, z));
        }
    }

    fn tracking(&self, player: PlayerId) -> bool {
        let Some(drink) = self.folk(player).and_then(|f| f.drink) else { return false };
        self.fare_left(Some(drink)) > 0 && self.content.find_item("trail_tea") == Some(drink.0)
    }

    /// The last set of prints near the hunter. Sample the previous interval so
    /// that a fleeing animal leaves a trail without giving away its next position.
    pub fn tracks(&self, player: PlayerId) -> Option<(&'static str, Pos)> {
        if self.round().is_some() || !self.tracking(player) {
            return None;
        }
        let interval = self.number("track_interval_seconds", 0);
        let second = self.step / STEPS_PER_SECOND;
        if interval == 0 || !(second + u64::from(player.0)).is_multiple_of(interval) {
            return None;
        }
        let at = self.players.get(player)?.pos;
        let here = Pos::new(at.x, 0, at.z);
        let range = self.number("track_range_mm", 0);
        let when = self.step.saturating_sub(interval * STEPS_PER_SECOND);
        let foot = |a: &Seen| Pos::new(a.x, 0, a.z);
        let sign = self
            .game_near(when, &[(at.x, at.z)], range)
            .into_iter()
            .filter(|a| foot(a).within(here, range) && self.game(a.id, self.step).is_some())
            .min_by_key(|a| (foot(a).distance2(here), a.id))?;
        let kind = ff_animals::wild::KINDS[usize::from(sign.kind)];
        Some((kind, Pos::new(sign.x, self.map.height(sign.x, sign.z), sign.z)))
    }

    /// An arrow of `by` is in an animal.
    pub(crate) fn hit_game(&mut self, id: u16, by: PlayerId) {
        let Some(player) = self.players.get(by) else { return };
        let who = Who { id: by, team: player.team, pos: player.pos };
        let step = self.step;
        let solids = (&*self.map, &self.building);
        let land = Land { ground: &*self.map, solids: &solids };
        match self.wild.hit(land, id, step) {
            None => {}
            Some(Shot::Hit) => {
                let map = &self.map;
                self.wild.scare(land, id, step, (who.pos.x, who.pos.z), |x, z| fit(map, x, z));
            }
            Some(Shot::Killed { meat, hide }) => {
                let meat = if self.tracking(by) {
                    (u64::from(meat) * self.number("track_meat_pct", 100) / 100).min(u64::from(u32::MAX)) as u32
                } else {
                    meat
                };
                let found = |name, amount| Some(Stack { item: self.content.find_item(name)?, amount });
                let got: Vec<Stack> = [found("raw_meat", meat), found("hide", hide)]
                    .into_iter()
                    .flatten()
                    .filter(|s| s.amount > 0)
                    .collect();
                self.bring_home(who, got);
            }
        }
    }

    /// What a hunter gets goes into the bag; what has no room there waits at their feet.
    fn bring_home(&mut self, who: Who, got: Vec<Stack>) {
        let mut kept = vec![];
        let mut left = vec![];
        for stack in got {
            match self.bag_with(who, |bag| bag.add(&self.content, &[stack])) {
                Ok(bag) => {
                    self.set_bag(who, bag);
                    kept.push(stack);
                }
                Err(_) => left.push(stack),
            }
        }
        let mut waits = vec![];
        if !left.is_empty() {
            // One heap for one spot, or a full bag would soon use up the team's parcels.
            let near = self.parcels.iter().find(|(_, p)| p.team == who.team && p.pos.within(who.pos, HAND_REACH_MM));
            let heap = match near.map(|(id, _)| *id) {
                Some(id) => Some(id),
                // With no room for one more parcel either, the rest stays in the wild.
                None => self.room_for_parcel(who.team).ok().map(|(id, next)| {
                    self.next_entity = next;
                    self.parcels.insert(id, Parcel { team: who.team, pos: who.pos, items: Default::default() });
                    id
                }),
            };
            if let Some(parcel) = heap.and_then(|id| self.parcels.get_mut(&id)) {
                for s in left {
                    *parcel.items.entry(s.item).or_default() += s.amount;
                    waits.push(s);
                }
            }
        }
        for s in &kept {
            self.tell(who.id, Event::GotItems { item: s.item, amount: s.amount });
        }
        for s in kept.iter().chain(&waits) {
            self.count(|b| &mut b.gathered, &[(s.item, s.amount)]);
        }
    }
}
