//! Stages, unlocks, deliveries, market.
//!
//! Every team has its own progress. The world runs commands: it asks here what is still
//! wanted, takes that from a bag or a belt, and hands it over. Each operation is done as a
//! whole or changes nothing.

mod market;
mod team;

pub use market::{Offer, TICKS_PER_DAY};
pub use team::TeamProgress;

use ff_api::{Refusal, TeamId};
use ff_base::{Bad, Reader, Wire};
use ff_content::{Amounts, Content, How, ItemId, StageId, UnlockId};
use std::collections::BTreeMap;

/// What a team brings goods for.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Goal {
    Unlock(UnlockId),
    /// The big delivery that ends the stage the team is in.
    Stage,
}

/// Something a team reached.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Done {
    Unlocked(UnlockId),
    /// The team is now in this stage.
    StageReached(StageId),
    /// The last delivery is made.
    Finished,
}

/// What the numbers in a save made with other content are now. At place `n` stands the new
/// number of the old `n`, or nothing when it is gone.
#[derive(Clone, PartialEq, Eq, Debug, Default)]
pub struct Renumber {
    pub items: Vec<Option<ItemId>>,
    pub unlocks: Vec<Option<UnlockId>>,
    pub stages: Vec<Option<StageId>>,
}

#[derive(Clone, PartialEq, Eq, Debug, Default)]
pub struct Progress {
    teams: BTreeMap<TeamId, TeamProgress>,
}

impl Progress {
    pub fn new() -> Self {
        Self::default()
    }

    /// A new team, in the first stage and with everything that is there from the start.
    /// `delivery_pct`: see `set_delivery_pct`.
    pub fn add_team(&mut self, content: &Content, team: TeamId, delivery_pct: u16) -> Result<(), Refusal> {
        if self.teams.contains_key(&team) || !team::PCT.contains(&delivery_pct) {
            return Err(Refusal::Invalid {});
        }
        self.teams.insert(team, TeamProgress::new(content, delivery_pct).ok_or(Refusal::Invalid {})?);
        Ok(())
    }

    pub fn team(&self, team: TeamId) -> Option<&TeamProgress> {
        self.teams.get(&team)
    }

    fn known(&self, team: TeamId) -> Result<&TeamProgress, Refusal> {
        self.teams.get(&team).ok_or(Refusal::NoSuchThing {})
    }

    fn change(&mut self, team: TeamId) -> Result<&mut TeamProgress, Refusal> {
        self.teams.get_mut(&team).ok_or(Refusal::NoSuchThing {})
    }

    /// How much of each product the big deliveries ask of this team, in percent. For small
    /// teams. More counts at once, less from the next stage on: otherwise goods that are
    /// delivered already would be lost, and a team could send members away just before it
    /// delivers.
    pub fn set_delivery_pct(&mut self, team: TeamId, pct: u16) -> Result<(), Refusal> {
        if !team::PCT.contains(&pct) {
            return Err(Refusal::Invalid {});
        }
        let team = self.change(team)?;
        team.next_pct = pct;
        team.delivery_pct = team.delivery_pct.max(pct);
        Ok(())
    }

    /// What is still missing, in the order of the content. It can be empty when
    /// the content asks less than it did. Then an empty `give` reaches the goal.
    pub fn wants(&self, content: &Content, team: TeamId, goal: Goal) -> Result<Amounts, Refusal> {
        self.known(team)?.wants(content, goal)
    }

    /// Hands goods over, all or nothing. Refused when it is more than what is wanted, so
    /// nothing is ever lost. The goal is reached with the last missing piece.
    pub fn give(
        &mut self,
        content: &Content,
        team: TeamId,
        goal: Goal,
        items: &Amounts,
    ) -> Result<Option<Done>, Refusal> {
        self.change(team)?.give(content, goal, items)
    }

    /// A plan found on an expedition. It costs nothing more. Call this before the plan is
    /// used up: it refuses a plan the team has already or can't use yet.
    pub fn find(&mut self, content: &Content, team: TeamId, unlock: UnlockId) -> Result<Done, Refusal> {
        let how = content.unlock(unlock).ok_or(Refusal::NoSuchThing {})?.how;
        let team = self.change(team)?;
        if how != How::Found {
            return Err(Refusal::NotPossibleHere {});
        }
        team.may_get(content, unlock)?;
        team.grant(content, unlock);
        Ok(Done::Unlocked(unlock))
    }

    /// What the market sells to this team at this moment.
    pub fn offers(&self, content: &Content, team: TeamId, now: u64) -> Result<Vec<Offer>, Refusal> {
        Ok(self.known(team)?.offers(content, now))
    }

    /// Sells goods that left a bag or a belt. Returns the coins the team got for them.
    /// The caller checks that the team has a Market Hall within reach.
    pub fn sell(&mut self, content: &Content, team: TeamId, items: &Amounts) -> Result<u64, Refusal> {
        self.change(team)?.sell(content, items)
    }

    /// Buys from the market. Returns the coins paid. The caller hands the goods over, and
    /// checks before that there is room for them.
    pub fn buy(
        &mut self,
        content: &Content,
        team: TeamId,
        now: u64,
        item: ItemId,
        amount: u32,
    ) -> Result<u64, Refusal> {
        self.change(team)?.buy(content, now, item, amount)
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        (self.teams.len() as u32).put(out);
        for (id, team) in &self.teams {
            id.put(out);
            team.write(out);
        }
    }

    /// Reads what `write` made, at world time `now`. When it was written with other content
    /// (another `Content::hash`), `old` must say what its numbers are now.
    ///
    /// A team keeps what it reached, also when the content has changed. Goods brought for
    /// something that asks less now are paid out in coins. Bytes from a damaged file never
    /// cause a panic, but noticing the damage is the work of the save file's checksums.
    pub fn read(content: &Content, now: u64, r: &mut Reader, old: Option<&Renumber>) -> Result<Self, Bad> {
        let mut teams = BTreeMap::new();
        for _ in 0..u32::get(r)? {
            let id = TeamId::get(r)?;
            let mut team = TeamProgress::read(r)?;
            if let Some(old) = old {
                team.renumber(old)?;
            }
            team.settle(content, now)?;
            if teams.insert(id, team).is_some() {
                return Err(Bad::Value);
            }
        }
        Ok(Self { teams })
    }
}

#[cfg(test)]
mod tests;
