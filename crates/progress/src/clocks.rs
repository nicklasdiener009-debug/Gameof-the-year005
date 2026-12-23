//! The stopped guild clocks. A team mends one with goods. Then it helps that team within
//! its reach, with one bonus of the team's choice, and the team keeps one of a few drawings.

use crate::team::{keep, missing, Counts};
use crate::{Done, Progress};
use ff_api::{Refusal, TeamId};
use ff_base::{Bad, Pos, Reader, Wire};
use ff_content::{Amounts, ClockId, Content, How, UnlockId};
use std::collections::BTreeSet;

/// What a running clock helps with. The strength is a percentage.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Bonus {
    /// Extractors bring up more.
    DeepStrike,
    /// Machines need less force.
    LightHour,
    /// Carts and barges travel faster.
    RoadHour,
    /// Walls use up less.
    LongWatch,
}

impl Bonus {
    pub const ALL: [Self; 4] = [Self::DeepStrike, Self::LightHour, Self::RoadHour, Self::LongWatch];
}

impl Wire for Bonus {
    fn put(&self, out: &mut Vec<u8>) {
        out.push(match self {
            Self::DeepStrike => 1,
            Self::LightHour => 2,
            Self::RoadHour => 3,
            Self::LongWatch => 4,
        });
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let n = usize::from(r.byte()?);
        n.checked_sub(1).and_then(|i| Self::ALL.get(i)).copied().ok_or(Bad::Value)
    }
}

/// A clock that runs again.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Mended {
    pub team: TeamId,
    /// None until the team has chosen. The first choice is free.
    pub bonus: Option<Bonus>,
}

/// A found unlock that gives only recipes. Plans for machines come from expeditions.
pub(crate) fn is_drawing(content: &Content, unlock: UnlockId) -> bool {
    content.unlock(unlock).is_some_and(|u| {
        u.how == How::Found && u.machines.is_empty() && u.transports.is_empty() && u.structures.is_empty()
    })
}

/// Three drawings, or fewer when fewer are left. Always the same for the same clock and
/// team, so leaving and coming back gives no new choice.
pub(crate) fn draw(content: &Content, clock: ClockId, may_get: impl Fn(UnlockId) -> bool) -> Vec<UnlockId> {
    let ids = (0..content.unlocks.len()).map(|i| UnlockId(i as u16));
    let open: Vec<UnlockId> = ids.filter(|u| is_drawing(content, *u) && may_get(*u)).collect();
    let want = content.balance.get("alternate_choices_per_find").copied().unwrap_or(3).clamp(1, 10) as usize;
    let n = want.min(open.len());
    let mut picks: Vec<_> =
        (0..n).map(|k| open[(usize::from(clock.0) * 7 + k * open.len() / n) % open.len()]).collect();
    picks.sort_unstable();
    picks
}

/// A clock as its team sees it.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct ClockLook {
    pub clock: ClockId,
    pub mended: bool,
    /// 1 to 4 as in `Bonus::ALL`, 0 for none.
    pub bonus: u8,
    pub missing: Amounts,
    pub drawings: Vec<UnlockId>,
}

impl Progress {
    /// The clocks this team has brought goods to or mended.
    pub fn clock_looks(&self, content: &Content, team: TeamId) -> Vec<ClockLook> {
        let Some(t) = self.teams.get(&team) else { return vec![] };
        let mine = self.clocks.iter().filter(|(_, m)| m.team == team).map(|(c, _)| *c);
        let ids: BTreeSet<ClockId> = mine.chain(t.clock_paid.keys().copied()).collect();
        ids.into_iter()
            .filter_map(|clock| {
                let goods = &content.clock(clock)?.goods;
                let mended = self.clocks.get(&clock).filter(|m| m.team == team);
                let paid = t.clock_paid.get(&clock);
                // Bonus goods are only kept track of as long as they are brought.
                let missing = match mended {
                    None => missing(goods.iter().copied(), paid),
                    Some(m) if m.bonus.is_some() && paid.is_some() => {
                        missing(new_bonus_price(content, goods).into_iter(), paid)
                    }
                    Some(_) => vec![],
                };
                let bonus = mended.and_then(|m| m.bonus);
                let bonus = bonus.and_then(|b| Bonus::ALL.iter().position(|a| *a == b)).map_or(0, |i| i as u8 + 1);
                let drawings = self.drawings(team, clock).to_vec();
                Some(ClockLook { clock, mended: mended.is_some(), bonus, missing, drawings })
            })
            .collect()
    }

    /// Who mended this clock, and what it helps with.
    pub fn clock(&self, clock: ClockId) -> Option<Mended> {
        self.clocks.get(&clock).copied()
    }

    /// What this clock still needs from this team: to run again, or for another bonus.
    pub(crate) fn clock_wants(
        &self,
        content: &Content,
        team: TeamId,
        clock: ClockId,
        bonus: Option<Bonus>,
    ) -> Result<Amounts, Refusal> {
        let goods = &content.clock(clock).ok_or(Refusal::NoSuchThing {})?.goods;
        let paid = self.known(team)?.clock_paid.get(&clock);
        match (self.clocks.get(&clock), bonus) {
            (None, None) => Ok(missing(goods.iter().copied(), paid)),
            (Some(m), Some(b)) if m.team == team && m.bonus.is_none_or(|old| old != b) => {
                let price = if m.bonus.is_none() { vec![] } else { new_bonus_price(content, goods) };
                Ok(missing(price.into_iter(), paid))
            }
            _ => Err(Refusal::NotPossibleHere {}),
        }
    }

    pub(crate) fn clock_reached(
        &mut self,
        content: &Content,
        team: TeamId,
        clock: ClockId,
        bonus: Option<Bonus>,
    ) -> Result<Done, Refusal> {
        self.clocks.insert(clock, Mended { team, bonus });
        for (id, t) in &mut self.teams {
            // What other teams brought for it is paid out: they can't mend it any more.
            let paid = t.clock_paid.remove(&clock).unwrap_or_default();
            if *id != team {
                t.pay_out(content, &paid);
            }
        }
        if bonus.is_some() {
            return Ok(Done::BonusSet(clock));
        }
        self.change(team)?.gift(content, clock);
        Ok(Done::Mended(clock))
    }

    /// The drawings this team may choose from at this clock. Empty when it has chosen, or
    /// while there is none it doesn't have.
    pub fn drawings(&self, team: TeamId, clock: ClockId) -> &[UnlockId] {
        self.teams.get(&team).and_then(|t| t.gifts.get(&clock)).map_or(&[], Vec::as_slice)
    }

    /// The team keeps one of them.
    pub fn keep_drawing(
        &mut self,
        content: &Content,
        team: TeamId,
        clock: ClockId,
        unlock: UnlockId,
    ) -> Result<Done, Refusal> {
        if !self.drawings(team, clock).contains(&unlock) {
            return Err(Refusal::NotPossibleHere {});
        }
        let team = self.change(team)?;
        team.may_get(content, unlock)?;
        team.gifts.remove(&clock);
        team.grant(content, unlock);
        Ok(Done::Unlocked(unlock))
    }

    /// The bonuses this team has chosen.
    pub fn bonuses(&self, team: TeamId) -> impl Iterator<Item = (ClockId, Bonus)> + '_ {
        self.clocks.iter().filter(move |(_, m)| m.team == team).filter_map(|(id, m)| Some((*id, m.bonus?)))
    }

    /// How much the clocks of this team help here, in percent. Two clocks never add up:
    /// the stronger one counts. Height doesn't matter.
    pub fn help(&self, content: &Content, team: TeamId, bonus: Bonus, at: Pos) -> u16 {
        let mine = self.clocks.iter().filter(|(_, m)| m.team == team && m.bonus == Some(bonus));
        let near = mine.filter_map(|(id, _)| content.clock(*id)).filter(|c| {
            let ground = Pos::new(c.x, 0, c.z);
            ground.within(Pos::new(at.x, 0, at.z), c.reach_mm.into())
        });
        near.map(|c| c.strength_pct).max().unwrap_or(0)
    }

    /// Reads the clocks. Two that became one in new content: the first one stays, unless
    /// only the second has a bonus. The other one is paid out.
    pub(crate) fn read_clocks(&mut self, content: &Content, r: &mut Reader) -> Result<(), Bad> {
        for _ in 0..u32::get(r)? {
            let id = ClockId::get(r)?;
            let mut lost = Mended { team: Wire::get(r)?, bonus: Wire::get(r)? };
            let Some(kept) = self.clocks.get_mut(&id) else {
                self.clocks.insert(id, lost);
                continue;
            };
            if kept.bonus.is_none() && lost.bonus.is_some() {
                std::mem::swap(kept, &mut lost);
            }
            let goods = content.clock(id).ok_or(Bad::Value)?.goods.iter().copied().collect();
            self.teams.get_mut(&lost.team).ok_or(Bad::Value)?.pay_out(content, &goods);
        }
        self.settle_clocks(content)
    }

    /// Fits what was read to the content as it is now.
    fn settle_clocks(&mut self, content: &Content) -> Result<(), Bad> {
        for (id, m) in &self.clocks {
            if content.clock(*id).is_none() || !self.teams.contains_key(&m.team) {
                return Err(Bad::Value);
            }
        }
        for (id, team) in &mut self.teams {
            let mut back = Counts::new();
            for (clock, paid) in std::mem::take(&mut team.clock_paid) {
                let goods = &content.clock(clock).ok_or(Bad::Value)?.goods;
                let wanted: Counts = match self.clocks.get(&clock) {
                    None => goods.iter().copied().collect(),
                    Some(m) if m.team == *id && m.bonus.is_some() => {
                        new_bonus_price(content, goods).into_iter().collect()
                    }
                    Some(_) => Counts::new(),
                };
                let kept = keep(paid, &wanted, &mut back);
                if !kept.is_empty() {
                    team.clock_paid.insert(clock, kept);
                }
            }
            if back.keys().any(|i| content.item(*i).is_none()) {
                return Err(Bad::Value);
            }
            team.pay_out(content, &back);
            // Only a clock the team mended itself has drawings for it.
            team.gifts.retain(|c, _| self.clocks.get(c).is_some_and(|m| m.team == *id));
            team.renew_gifts(content);
        }
        Ok(())
    }
}

fn new_bonus_price(content: &Content, goods: &Amounts) -> Amounts {
    let pct = content.balance.get("clock_new_bonus_pct").copied().unwrap_or(10).clamp(0, 100) as u64;
    let part = |n: u32| (u64::from(n) * pct).div_ceil(100) as u32;
    goods.iter().map(|(i, n)| (*i, part(*n))).filter(|(_, n)| *n > 0).collect()
}
