//! Maker's marks: the sign of a team on what it makes.

use crate::World;
use ff_api::{crest_of, Refusal, TeamId, CRESTS};
use std::collections::BTreeSet;

impl World {
    /// The maker's mark of a team, 1 to `CRESTS`.
    pub fn crest(&self, team: TeamId) -> u8 {
        crest_of(self.crests.get(&team).copied(), team)
    }

    /// The marks of all teams that have a player or have chosen one, in the order of the teams.
    pub fn crests(&self) -> impl Iterator<Item = (TeamId, u8)> + '_ {
        self.teams().into_iter().map(|team| (team, self.crest(team)))
    }

    fn teams(&self) -> BTreeSet<TeamId> {
        self.players.all().map(|(_, p)| p.team).chain(self.crests.keys().copied()).collect()
    }

    /// Has a team other than this one the mark?
    fn taken(&self, crest: u8, team: TeamId) -> bool {
        self.teams().into_iter().any(|other| other != team && self.crest(other) == crest)
    }

    pub(crate) fn set_crest(&mut self, team: TeamId, crest: u8) -> Result<(), Refusal> {
        if !(1..=CRESTS).contains(&crest) {
            return Err(Refusal::Invalid {});
        }
        if self.taken(crest, team) {
            return Err(Refusal::NotYours {});
        }
        self.crests.insert(team, crest);
        Ok(())
    }

    /// A team that comes when another one has the mark of its number gets a free one.
    pub(crate) fn settle_crest(&mut self, team: TeamId) {
        if self.taken(self.crest(team), team) {
            if let Some(free) = (1..=CRESTS).find(|&c| !self.taken(c, team)) {
                self.crests.insert(team, free);
            }
        }
    }
}
