//! Maker's marks: the sign of a team on what it makes.

use crate::World;
use ff_api::{crest_of, Refusal, TeamId, CRESTS};

/// The teams of this many numbers keep their own mark free for themselves, played or not.
const TEAMS_KEPT: u16 = 5;

impl World {
    /// The maker's mark of a team, 1 to `CRESTS`.
    pub fn crest(&self, team: TeamId) -> u8 {
        crest_of(self.crests.get(&team).copied(), team)
    }

    /// The marks that teams have chosen, in the order of the teams.
    pub fn chosen_crests(&self) -> impl Iterator<Item = (TeamId, u8)> + '_ {
        self.crests.iter().map(|(&team, &crest)| (team, crest))
    }

    pub(crate) fn set_crest(&mut self, team: TeamId, crest: u8) -> Result<(), Refusal> {
        if !(1..=CRESTS).contains(&crest) {
            return Err(Refusal::Invalid {});
        }
        let kept = (0..TEAMS_KEPT).map(TeamId);
        let others = kept.chain(self.players.all().map(|(_, p)| p.team)).chain(self.crests.keys().copied());
        if others.into_iter().any(|other| other != team && self.crest(other) == crest) {
            return Err(Refusal::NotYours {});
        }
        self.crests.insert(team, crest);
        Ok(())
    }
}
