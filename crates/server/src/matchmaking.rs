//! This world's side of the talk with the lobby: who is bound goes there once sign-up has
//! closed, and what comes back becomes commands for the world. No network and no clock of
//! its own, so it can be tried against the lobby's rules.

use ff_api::{RaidSide, ServerCommand};
use ff_protocol::{Entrant, LobbyAnswer, LobbyRequest, Matched};
use ff_world::Bound;
use std::collections::BTreeMap;

const HOUR: u64 = 3600;
/// Seconds between two questions.
const PAUSE: u64 = 5;
/// So long after the full hour a lobby that hasn't answered is given up: the world's teams
/// then raid each other. The world takes raids for a minute.
const GIVES_UP: u64 = 30;

#[derive(Clone, Copy, Default, PartialEq, Eq)]
enum At {
    #[default]
    Sending,
    Asking,
    Confirming,
    Waiting,
    Done,
}

#[derive(Default)]
pub struct Matchmaking {
    hour: u32,
    at: At,
    teams: Vec<Bound>,
    matches: Vec<Matched>,
    asked: u64,
}

impl Matchmaking {
    /// What to ask the lobby now, if anything. `bound` is [`ff_world::World::bound_for_raids`].
    pub fn ask(
        &mut self,
        now: u64,
        bound: Option<(u32, Vec<Bound>)>,
        content: [u8; 32],
        address: &str,
    ) -> Option<LobbyRequest> {
        if let Some((hour, teams)) = bound.filter(|(hour, teams)| *hour != self.hour && !teams.is_empty()) {
            *self = Self { hour, teams, ..Self::default() };
        }
        let hour = self.hour;
        if self.teams.is_empty() || self.at == At::Done || now < self.asked + PAUSE {
            return None;
        }
        self.asked = now;
        let starts = u64::from(hour) * HOUR;
        Some(match self.at {
            At::Sending => {
                let entrant = |t: &Bound| Entrant {
                    team: t.team,
                    stage: t.stage,
                    strength: t.active.into(),
                    online: t.online.into(),
                    may_be_raided: t.may_be_raided,
                    gaps_ms: BTreeMap::new(),
                };
                let teams = self.teams.iter().map(entrant).collect();
                LobbyRequest::Teams { hour, content, address: address.into(), teams }
            }
            At::Asking => LobbyRequest::Matches { hour },
            At::Confirming => LobbyRequest::Confirm { hour, raids: self.matches.iter().map(|m| m.raid).collect() },
            At::Waiting if now >= starts => LobbyRequest::Ready { hour },
            At::Waiting | At::Done => return None,
        })
    }

    /// Takes the answer to the last question. The commands are for when `due`, see
    /// [`Self::open`].
    pub fn answer(&mut self, answer: LobbyAnswer) {
        match (self.at, answer) {
            (At::Sending, LobbyAnswer::Noted {}) => self.at = At::Asking,
            // Too late to take part, or this world sent something the lobby refuses.
            (At::Sending, LobbyAnswer::No { .. }) => self.at = At::Asking,
            (At::Asking, LobbyAnswer::Matches { matches }) => {
                (self.at, self.matches) = (At::Confirming, matches);
            }
            (At::Confirming, LobbyAnswer::Noted {}) => self.at = At::Waiting,
            (At::Waiting, LobbyAnswer::Matches { matches }) => {
                (self.at, self.matches) = (At::Done, matches);
            }
            _ => return,
        }
        self.asked = 0;
    }

    /// The matches of the hour, as far as the lobby has told them.
    pub fn matches(&self) -> &[Matched] {
        &self.matches
    }

    /// Once the hour has begun and the world waits for an opponent: what to tell it. Empty
    /// while the lobby may still answer.
    pub fn open(&mut self, now: u64, hour: u32) -> Vec<ServerCommand> {
        let answered = self.hour == hour && self.at == At::Done;
        if !answered && now < u64::from(hour) * HOUR + GIVES_UP {
            return Vec::new();
        }
        let matches = if answered { std::mem::take(&mut self.matches) } else { Vec::new() };
        // Nobody from another world, or no lobby: then the teams here meet each other.
        if matches.is_empty() {
            return vec![ServerCommand::MatchHere { hour }];
        }
        let mut out: Vec<ServerCommand> = matches
            .iter()
            .map(|m| ServerCommand::RaidOpens {
                raid: m.raid,
                hour,
                team: m.team,
                side: if m.raiding { RaidSide::Raiding {} } else { RaidSide::Raided {} },
                raiders: m.raiders.try_into().unwrap_or(u8::MAX),
            })
            .collect();
        let alone = self.teams.iter().filter(|t| !matches.iter().any(|m| m.team == t.team));
        out.extend(alone.map(|t| ServerCommand::NoRaid { team: t.team, hour }));
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ff_api::TeamId;
    use ff_lobby::Book;

    const H: u32 = 500_000;
    const START: u64 = H as u64 * HOUR;

    fn bound(stage: u32) -> Vec<Bound> {
        vec![Bound { team: TeamId(1), stage, active: 3, online: 2, may_be_raided: true }]
    }

    /// Two worlds and the lobby, a second at a time.
    fn play(stages: [u32; 2], lobby_is_up: bool) -> [Vec<ServerCommand>; 2] {
        let mut lobby = Book::default();
        let mut worlds = [Matchmaking::default(), Matchmaking::default()];
        let mut out = [Vec::new(), Vec::new()];
        for now in START - 300..START + 40 {
            for (n, world) in worlds.iter_mut().enumerate() {
                let request = world.ask(now, Some((H, bound(stages[n]))), [1; 32], "there");
                if let Some(request) = request.filter(|_| lobby_is_up) {
                    world.answer(lobby.ask(now, n as u64 + 1, request));
                }
                if now >= START && out[n].is_empty() {
                    out[n] = world.open(now, H);
                }
            }
        }
        out
    }

    #[test]
    fn two_worlds_are_matched_and_both_open_the_raids() {
        let [a, b] = play([3, 3], true);
        assert_eq!((a.len(), b.len()), (2, 2), "{a:?} {b:?}");
        assert!(a.iter().all(|c| matches!(c, ServerCommand::RaidOpens { raiders: 2, .. })));
    }

    #[test]
    fn without_a_partner_or_a_lobby_the_teams_here_meet() {
        let here = vec![ServerCommand::MatchHere { hour: H }];
        assert_eq!(play([1, 5], true), [here.clone(), here.clone()]);
        assert_eq!(play([3, 3], false), [here.clone(), here]);
    }
}
