//! The clockwork guards of an expedition map. One stands at every guard spot until it is struck down. A guard that sees
//! somebody draws its sword and goes after them, strikes when it is near enough, holds against many of their strikes,
//! and walks back once they are gone.
//!
//! A guard fights like anybody else: it is one of the fighters, under a player number that no player ever has, so a
//! sword, a guard and a wound work against it as they do between players.
//!
//! On the land of the factories one kind of guard stands too: a sparring guard, to practise with. It only answers whoever
//! has drawn a sword near it, takes no life and loses none, and goes back to its spot when the sword is put away.

use crate::fights::{Body, Wish};
use crate::World;
use ff_api::{Axis, Box3, Ground, PlayerId, Solids};
use ff_base::{cos, isqrt, sin, wire_struct, Pos, STEPS_PER_SECOND};
use ff_terrain::Map;
use std::collections::BTreeMap;

/// Player numbers from here on are guards: this plus the number of the guard spot.
pub(crate) const GUARDS: u32 = 1 << 31;
/// Guards are one team, so their blades don't touch each other.
const TEAM: i64 = 100_000;
/// Nobody is seen from further above or below than this.
const UP_MM: u32 = 3000;
/// A guard stops this close to whom it is after, and strikes from this close.
const CLOSE_MM: u64 = 1400;
const STRIKE_MM: u64 = 2500;
/// How far the hand goes from the middle to hold against a strike, and how high the middle is.
const HOLD_OUT: i64 = 40_000;
const HOLD_MIDDLE: i64 = 30_000;
/// Where the hand goes for a strike from one side and from the other.
const HAND: [(i32, i32); 2] = [(-70_000, 30_000), (70_000, 30_000)];

wire_struct! {

    pub struct Guard {
        /// The middle between the feet.
        pub pos: Pos,
        pub turn: u16,
        pub home: Pos,
        /// Whom it is after.
        pub after: Option<PlayerId>,
    }
}

pub(crate) type Guards = BTreeMap<PlayerId, Guard>;

pub(crate) fn is_guard(id: PlayerId) -> bool {
    id.0 >= GUARDS
}

/// How far apart on the ground.
fn flat(a: Pos, b: Pos) -> u64 {
    let (x, z) = (u128::from(a.x.abs_diff(b.x)), u128::from(a.z.abs_diff(b.z)));
    isqrt(x * x + z * z)
}

/// The hand that holds against a strike from this side, an angle of a fight in thousandths of a degree. The guard has to
/// hold the mirrored side of the fight, and the world's hand is the mirror of the fight's: so it is the same angle here.
fn against(side: i64) -> (i32, i32) {
    let turn = (side.rem_euclid(360_000) * 65_536 / 360_000) as u16;
    let out = |part: i32| (i64::from(part) * HOLD_OUT / i64::from(cos(0))) as i32;
    (out(sin(turn)), HOLD_MIDDLE as i32 + out(cos(turn)))
}

/// The turn that looks from one place to another.
fn towards(from: Pos, to: Pos) -> u16 {
    let (x, z) = (i64::from(to.x) - i64::from(from.x), i64::from(to.z) - i64::from(from.z));
    let along = |turn: &u16| i64::from(sin(*turn)) * x + i64::from(cos(*turn)) * z;
    (0..=u8::MAX).map(|n| u16::from(n) << 8).max_by_key(along).unwrap_or(0)
}

fn at(home: Pos) -> Guard {
    Guard { pos: home, turn: 0, home, after: None }
}

/// The guards of an expedition map as they stand in the beginning.
pub(crate) fn posted(map: &Map) -> Guards {
    let spots = map.blocks().spots.iter().enumerate().filter(|(_, s)| s.kind == "guard");
    spots.map(|(n, s)| (PlayerId(GUARDS + n as u32), at(s.pos))).collect()
}

/// The sparring guards. They are counted by themselves: a world outlives its map, and spots are added to a map.
pub(crate) fn sparring(map: &Map) -> Guards {
    let spots = map.blocks().spots.iter().filter(|s| s.kind == "sparring");
    spots.enumerate().map(|(n, s)| (PlayerId(GUARDS + n as u32), at(s.pos))).collect()
}

impl World {
    /// Those of the expedition, or the sparring ones of the land with the factories.
    fn standing(&self) -> &Guards {
        self.expedition.as_ref().map_or(&self.sparring, |e| &e.guards)
    }

    fn standing_mut(&mut self) -> &mut Guards {
        self.expedition.as_mut().map_or(&mut self.sparring, |e| &mut e.guards)
    }

    /// The guards that still stand: where each is and where it looks.
    pub fn guards(&self) -> impl Iterator<Item = (PlayerId, Pos, u16)> + '_ {
        self.standing().iter().map(|(id, g)| (*id, g.pos, g.turn))
    }

    /// The sparring guards for a save, once one has moved.
    pub(crate) fn moved_sparring(&self) -> Option<&Guards> {
        Some(&self.sparring).filter(|s| **s != sparring(&self.map))
    }

    /// On a map that has changed a guard keeps its new home, and one that it no longer has is gone.
    pub(crate) fn read_sparring(&mut self, guards: Guards) -> bool {
        for (id, g) in guards {
            if !self.map.inside(g.pos.x, g.pos.z) {
                return false;
            }
            if let Some(s) = self.sparring.get_mut(&id) {
                *s = Guard { home: s.home, ..g };
            }
        }
        true
    }

    /// The body of a player or a guard, as a fight sees it.
    pub(crate) fn body_of(&self, id: PlayerId) -> Option<Body> {
        if is_guard(id) {
            let g = self.standing().get(&id)?;
            return Some(Body { pos: g.pos, turn: g.turn, team: TEAM });
        }
        self.players.get(id).map(|p| Body { pos: p.pos, turn: p.input.turn, team: i64::from(p.team.0) })
    }

    /// Where a fight has taken a guard.
    pub(crate) fn carry_guard(&mut self, id: PlayerId, pos: Pos, turn: u16) {
        if let Some(g) = self.standing_mut().get_mut(&id) {
            (g.pos, g.turn) = (pos, turn);
        }
    }

    /// Nothing solid between the eyes of the two.
    fn sees(&self, from: Pos, to: Pos) -> bool {
        let steps = (flat(from, to) / 400).max(1) as i64;
        let part = |a: i32, b: i32, n: i64| (i64::from(a) + (i64::from(b) - i64::from(a)) * n / steps) as i32;
        (1..steps).all(|n| {
            let at = Pos::new(part(from.x, to.x, n), part(from.y, to.y, n) + 1500, part(from.z, to.z, n));
            let eye = Box3 { low: at, high: Pos::new(at.x + 1, at.y + 1, at.z + 1) };
            let mut free = true;
            self.map.solids(&eye, &mut |b| free &= !eye.overlaps(b));
            free
        })
    }

    /// What every guard wants in this step, before the fights.
    pub(crate) fn guards_think(&mut self) {
        if self.standing().is_empty() {
            return;
        }
        let round = self.expedition.as_ref().map(|e| &e.round);
        let there = |id: PlayerId| round.is_none_or(|r| r.pocket(id).is_some());
        let inside: Vec<(PlayerId, Pos)> =
            self.players.all().filter(|(id, p)| !p.put_away && there(*id)).map(|(id, p)| (id, p.pos)).collect();
        // Who a guard may go after: anybody on an expedition, at home only who has drawn a sword and has no part in a raid.
        let spars = |id: PlayerId| {
            let raids = &self.hours.raids;
            self.fights.is_armed(id)
                && raids.visitors().all(|(visitor, ..)| visitor != id)
                && self.players.get(id).is_some_and(|p| !raids.is_raided(p.team))
        };
        let wanted: Vec<(PlayerId, Pos)> =
            inside.iter().copied().filter(|(id, _)| round.is_some() || spars(*id)).collect();
        let (notice, leash) = if round.is_some() {
            (self.number("expedition_guard_notice_mm", 14_000), self.number("expedition_guard_leash_mm", 40_000))
        } else {
            (self.number("sparring_guard_notice_mm", 7000), self.number("sparring_guard_leash_mm", 10_000))
        };
        let every = self.number("expedition_guard_strike_every_steps", 150).max(1);
        let hold = u64::try_from(self.fights.rules().strike.wind).unwrap_or(0) + 4;
        let blocks = self.number("expedition_guard_blocks_of_ten", 4);
        let look = self.step.is_multiple_of(STEPS_PER_SECOND / 4);
        let guards: Vec<PlayerId> = self.standing().keys().copied().collect();
        for id in guards {
            let Some(g) = self.standing().get(&id).cloned() else { continue };
            let near = |at: Pos| at.y.abs_diff(g.pos.y) <= UP_MM && flat(at, g.home) <= leash;
            let mut after = g.after.filter(|t| wanted.iter().any(|(p, at)| p == t && near(*at)));
            if after.is_none() && look {
                after = wanted
                    .iter()
                    .filter(|(_, at)| near(*at) && flat(g.pos, *at) <= notice && self.sees(g.pos, *at))
                    .min_by_key(|(p, at)| (flat(g.pos, *at), *p))
                    .map(|(p, _)| *p);
            }
            if let Some(g) = self.standing_mut().get_mut(&id) {
                g.after = after;
            }
            let target = after.and_then(|t| wanted.iter().find(|(p, _)| *p == t)).map(|(_, at)| *at);
            let armed = self.fights.is_armed(id);
            let goal = target.unwrap_or(g.home);
            if target.is_none() && flat(g.pos, g.home) <= 600 {
                if armed {
                    // Whatever it was about to do, it lets go of: a sword held back or up is not put away.
                    self.fights
                        .wish_for(id, Wish { seen: self.step + 1, turn: g.turn, pitch: 50_000, ..Wish::default() });
                    self.guard_rests(id);
                }
                continue;
            }
            // With nobody around to see it, it is simply back.
            if target.is_none() && inside.iter().all(|(_, at)| flat(*at, g.pos) > 2 * notice) {
                self.fights.send_off(id);
                self.carry_guard(id, g.home, g.turn);
                continue;
            }
            if !armed && (!look || self.draw_for(id).is_err()) {
                continue;
            }
            let away = flat(g.pos, goal);
            let turn = towards(g.pos, goal);
            // the number of this strike, and how far it has got
            let clock = self.step + u64::from(id.0 % 64) * 17;
            let strikes = target.is_some() && away <= STRIKE_MM && clock % every < hold;
            let (mut yaw, mut pitch) = HAND[(clock / every % 2) as usize];
            let mut buttons = if strikes { ff_combat::POWER } else { 0 };
            // Somebody is striking at it: in some stretches of two seconds it is watchful enough to hold against that.
            let free = self.fights.fighter(id).is_some_and(|f| f.phase == ff_combat::FREE);
            let watchful = (self.step / (2 * STEPS_PER_SECOND) + u64::from(id.0)) * 7 % 10 < blocks;
            let coming = after
                .filter(|_| free && watchful && away <= STRIKE_MM + 500)
                .and_then(|t| self.fights.fighter(t))
                .filter(|f| !f.bare && matches!(f.phase, ff_combat::WIND | ff_combat::SWING));
            if let Some(f) = coming {
                (yaw, pitch) = against(f.side);
                buttons = ff_combat::BRACE;
            }
            let walks = if target.is_some() { away > CLOSE_MM } else { away > 300 };
            let wish = Wish {
                seen: self.step + 1,
                yaw,
                pitch,
                turn,
                reach: 0,
                buttons,
                right: Axis::new(0),
                forward: Axis::new(if walks { 127 } else { 0 }),
            };
            self.fights.wish_for(id, wish);
        }
    }
}
