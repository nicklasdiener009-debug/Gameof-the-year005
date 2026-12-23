//! Matches teams of different worlds for raid hours (docs/plan/INTERFACES.md, section 9).
//!
//! [`Book`] holds the rules and takes the time of day with every request, in seconds since
//! 1970. It keeps everything in memory: after a restart the raids of the coming hour may be
//! missing, and nothing else is lost.
//!
//! Worlds send their bound teams when sign-up closes. The lobby decides once, shortly before
//! the full hour, when all of them had time to arrive. Matched teams form rings: each raids
//! the next one, so with three or more nobody is raided by the team they raid.

pub mod service;

use ff_api::TripId;
use ff_protocol::{Entrant, LobbyAnswer, LobbyNo, LobbyRequest, Matched, LONGEST_ADDRESS, MOST_TEAMS};
use std::collections::{BTreeMap, BTreeSet};

const HOUR: u64 = 3600;
/// So long before the full hour the lobby decides.
const DECIDES_BEFORE: u64 = 120;
/// So long after the full hour an hour is forgotten: its raids are long over, and a server
/// that restarted meanwhile could still ask.
const KEPT_AFTER: u64 = HOUR + 300;
/// As the ledger takes it.
const LONGEST_NAME_BYTES: usize = 100;
/// The same two teams don't meet again within a week.
const APART_HOURS: u32 = 7 * 24;

/// A world and one of its teams.
type Who = (u64, u32);

/// One step of the search, the tightest first: how far apart the stages may be, whether the
/// strength has to be similar, and the largest gap of the raiders' line.
const STEPS: [(u32, bool, u32); 5] = [(0, true, 40), (0, true, 70), (0, false, 70), (1, false, 70), (1, false, 120)];

struct World {
    content: [u8; 32],
    address: String,
    teams: Vec<Entrant>,
}

#[derive(Default)]
struct Hour {
    worlds: BTreeMap<u64, World>,
    /// By the world that is asked: what it is told. `None` until the lobby has decided.
    matched: Option<BTreeMap<u64, Vec<Matched>>>,
    /// Which worlds confirmed which raid.
    confirmed: BTreeMap<u64, BTreeSet<u64>>,
}

/// Who crosses with a trip, as the home world said.
#[derive(Clone)]
pub struct Crossing {
    pub raid: u64,
    pub name: String,
    pub ticket: [u8; 32],
}

#[derive(Default)]
pub struct Book {
    /// By trip. Kept as long as the hour of its raid.
    crossings: BTreeMap<TripId, Crossing>,
    hours: BTreeMap<u32, Hour>,
    /// The hour in which two teams last met.
    met: BTreeMap<(Who, Who), u32>,
}

/// Similar: the weaker one has at least two thirds of the stronger one.
fn similar(a: u32, b: u32) -> bool {
    u64::from(a.min(b)) * 3 >= u64::from(a.max(b)) * 2
}

impl Book {
    /// `world` is who asks, known from the key of the connection.
    pub fn ask(&mut self, now: u64, world: u64, request: LobbyRequest) -> LobbyAnswer {
        self.forget(now);
        let request = match request {
            LobbyRequest::Cross { trip, raid, name, ticket } => return self.cross(world, trip, raid, name, ticket),
            // `service` answers these, with the ledger.
            LobbyRequest::Visitors {} | LobbyRequest::Ledger { .. } => {
                return LobbyAnswer::No { why: LobbyNo::Invalid {} }
            }
            other => other,
        };
        let hour = match &request {
            LobbyRequest::Teams { hour, .. }
            | LobbyRequest::Matches { hour }
            | LobbyRequest::Confirm { hour, .. }
            | LobbyRequest::Ready { hour } => *hour,
            _ => return LobbyAnswer::No { why: LobbyNo::Invalid {} },
        };
        let starts = u64::from(hour) * HOUR;
        // The next full hour, and the one that has just begun.
        if starts > now + HOUR || now > starts + KEPT_AFTER {
            return LobbyAnswer::No { why: LobbyNo::Invalid {} };
        }
        if now + DECIDES_BEFORE >= starts {
            self.decide(hour);
        }
        match request {
            LobbyRequest::Teams { content, address, teams, .. } => {
                if teams.len() > MOST_TEAMS || address.len() > LONGEST_ADDRESS {
                    return LobbyAnswer::No { why: LobbyNo::Invalid {} };
                }
                let h = self.hours.entry(hour).or_default();
                if h.matched.is_some() {
                    return LobbyAnswer::No { why: LobbyNo::TooLate {} };
                }
                h.worlds.insert(world, World { content, address, teams });
                LobbyAnswer::Noted {}
            }
            LobbyRequest::Matches { .. } => match self.hours.get(&hour).and_then(|h| h.matched.as_ref()) {
                Some(m) => LobbyAnswer::Matches { matches: m.get(&world).cloned().unwrap_or_default() },
                None => LobbyAnswer::Waiting {},
            },
            LobbyRequest::Confirm { raids, .. } => {
                let Some(h) = self.hours.get_mut(&hour) else { return LobbyAnswer::Noted {} };
                let mine = h.matched.as_ref().and_then(|m| m.get(&world));
                for m in mine.into_iter().flatten().filter(|m| raids.contains(&m.raid)) {
                    h.confirmed.entry(m.raid).or_default().insert(world);
                }
                LobbyAnswer::Noted {}
            }
            LobbyRequest::Ready { .. } => {
                if now < starts {
                    return LobbyAnswer::Waiting {};
                }
                let Some(h) = self.hours.get(&hour) else { return LobbyAnswer::Matches { matches: Vec::new() } };
                let both = |m: &&Matched| h.confirmed.get(&m.raid).is_some_and(|c| c.len() == 2);
                let mine = h.matched.as_ref().and_then(|m| m.get(&world));
                LobbyAnswer::Matches { matches: mine.into_iter().flatten().filter(both).cloned().collect() }
            }
            _ => LobbyAnswer::No { why: LobbyNo::Invalid {} },
        }
    }

    fn cross(&mut self, world: u64, trip: TripId, raid: u64, name: String, ticket: [u8; 32]) -> LobbyAnswer {
        // Only the home of a trip says who crosses with it.
        if trip.home != world || name.len() > LONGEST_NAME_BYTES {
            return LobbyAnswer::No { why: LobbyNo::Invalid {} };
        }
        self.crossings.insert(trip, Crossing { raid, name, ticket });
        LobbyAnswer::Noted {}
    }

    pub fn crossing(&self, trip: TripId) -> Option<&Crossing> {
        self.crossings.get(&trip)
    }

    fn forget(&mut self, now: u64) {
        self.hours.retain(|hour, _| now <= u64::from(*hour) * HOUR + KEPT_AFTER);
        self.crossings.retain(|_, c| now <= (c.raid >> 16) * HOUR + KEPT_AFTER);
        let this = u32::try_from(now / HOUR).unwrap_or(u32::MAX);
        self.met.retain(|_, hour| this.saturating_sub(*hour) < APART_HOURS);
    }

    fn decide(&mut self, hour: u32) {
        let h = self.hours.entry(hour).or_default();
        if h.matched.is_some() {
            return;
        }
        let mut waiting: Vec<(Who, &[u8; 32], &Entrant)> = h
            .worlds
            .iter()
            .flat_map(|(id, w)| w.teams.iter().map(move |t| ((*id, t.team.0.into()), &w.content, t)))
            .collect();
        let mut rings = Vec::new();
        for (apart, alike, gap) in STEPS {
            // Whether `a` may raid `b`.
            let fits = |a: &(Who, &[u8; 32], &Entrant), b: &(Who, &[u8; 32], &Entrant)| {
                let (mine, theirs) = (a.0, b.0);
                let pair = (mine.min(theirs), mine.max(theirs));
                mine.0 != theirs.0
                    && a.1 == b.1
                    && b.2.may_be_raided
                    && a.2.stage.abs_diff(b.2.stage) <= apart
                    && (!alike || similar(a.2.strength, b.2.strength))
                    && a.2.gaps_ms.get(&theirs.0).copied().unwrap_or(0) <= gap
                    && !self.met.get(&pair).is_some_and(|last| hour.saturating_sub(*last) < APART_HOURS)
            };
            // Another team each hour starts the ring.
            let mut order: Vec<usize> = (0..waiting.len()).collect();
            if !order.is_empty() {
                order.rotate_left(hour as usize % waiting.len());
            }
            let mut taken = BTreeSet::new();
            for start in order {
                if taken.contains(&start) {
                    continue;
                }
                let mut ring = vec![start];
                loop {
                    let last = ring[ring.len() - 1];
                    let next = (0..waiting.len())
                        .map(|i| (start + 1 + i) % waiting.len())
                        .find(|i| !taken.contains(i) && !ring.contains(i) && fits(&waiting[last], &waiting[*i]));
                    let Some(next) = next else { break };
                    ring.push(next);
                }
                // The ring has to close. Teams at its end that can't close it drop out.
                while ring.len() > 1 && !fits(&waiting[ring[ring.len() - 1]], &waiting[start]) {
                    ring.pop();
                }
                if ring.len() > 1 {
                    taken.extend(ring.iter().copied());
                    rings.push(ring.iter().map(|i| waiting[*i]).collect::<Vec<_>>());
                }
            }
            let mut index = 0;
            waiting.retain(|_| {
                index += 1;
                !taken.contains(&(index - 1))
            });
        }
        let mut matched: BTreeMap<u64, Vec<Matched>> = BTreeMap::new();
        // With the hour in it, an id never comes again, also after a restart. A world's own
        // raids have the highest bit.
        let mut number = u64::from(hour) << 16;
        for ring in rings {
            for (i, (raider, _, team)) in ring.iter().enumerate() {
                let (raided, _, other) = &ring[(i + 1) % ring.len()];
                number += 1;
                let raid = number;
                self.met.insert(((*raider).min(*raided), (*raider).max(*raided)), hour);
                for (me, them, mine, raiding) in [(raider, raided, team, true), (raided, raider, other, false)] {
                    matched.entry(me.0).or_default().push(Matched {
                        raid,
                        team: mine.team,
                        raiding,
                        world: them.0,
                        address: h.worlds[&them.0].address.clone(),
                        raiders: team.online,
                        stage: mine.stage,
                    });
                }
            }
        }
        h.matched = Some(matched);
    }
}

#[cfg(test)]
mod tests;
