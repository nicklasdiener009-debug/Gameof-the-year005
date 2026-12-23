//! What a team has earned outside its factories and its machines feel: the bonus of a guild clock nearby, and the
//! faster high tiers after going out on raids. The factory gets it as a change like any other, so copies of a site
//! stay equal to it.

use crate::World;
use ff_api::{BuildKind, EntityId, SiteChange, TeamId};
use ff_base::Pos;
use ff_building::Shape;
use ff_content::{ClockId, MachineKind};
use ff_factory::Aid;
use ff_progress::Bonus;
use std::collections::{BTreeMap, BTreeSet};

/// Not part of a save. Without it every machine is looked at once, which changes nothing that was right.
#[derive(Clone, Default)]
pub(crate) struct Aided {
    /// What each team had when all its machines were last looked at.
    teams: BTreeMap<TeamId, Earned>,
    /// Machines that are new or changed their tier since.
    fresh: BTreeSet<EntityId>,
}

#[derive(Clone, PartialEq, Eq)]
struct Earned {
    clocks: Vec<(ClockId, Bonus)>,
    raid_pct: u64,
}

/// The tier as players and the raid rules count it: a plain machine is tier 1.
pub(crate) fn tier_shown(tier: u8) -> u8 {
    tier.saturating_add(1)
}

impl Aided {
    pub(crate) fn note(&mut self, change: &SiteChange) {
        match change {
            SiteChange::AddMachine { entity, .. }
            | SiteChange::Upgrade { entity }
            | SiteChange::KeyPart { entity, .. }
            | SiteChange::Refit { entity, .. } => {
                self.fresh.insert(*entity);
            }
            _ => {}
        }
    }
}

impl World {
    /// How much the clocks of this team help here, in percent.
    pub(crate) fn clock_help(&self, team: TeamId, bonus: Bonus, at: Pos) -> u16 {
        self.progress.help(&self.content, team, bonus, at)
    }

    /// Once every second.
    pub(crate) fn aid_machines(&mut self) {
        let fresh = std::mem::take(&mut self.aided.fresh);
        let teams: Vec<TeamId> = self.progress.teams().collect();
        let mut look_at = BTreeSet::new();
        for team in teams {
            let now = Earned { clocks: self.progress.bonuses(team).collect(), raid_pct: self.raid_pct(team, u8::MAX) };
            if self.aided.teams.get(&team) != Some(&now) {
                self.aided.teams.insert(team, now);
                look_at.extend(self.building.all().filter(|(_, b)| b.team == team).map(|(id, _)| id));
            }
        }
        look_at.extend(fresh);
        for entity in look_at {
            let Some(site) = self.building.get(entity).map(|b| b.site) else { continue };
            let Some((had, gets)) = self.factory.aid(entity).zip(self.earned_by(entity)) else { continue };
            if had != gets {
                self.change(site, SiteChange::Aid { entity, speed: gets.speed, force: gets.force });
            }
        }
    }

    /// By how much a raid its team went out on makes a machine of this tier faster.
    fn raid_pct(&self, team: TeamId, tier: u8) -> u64 {
        self.hours.raids.speed_pct(&self.hours.rules, team, tier).saturating_sub(100)
    }

    fn earned_by(&self, entity: EntityId) -> Option<Aid> {
        let built = self.building.get(entity)?;
        let Shape::Block { kind: BuildKind::Machine { id }, pos, .. } = built.shape else { return None };
        let view = self.factory.view(&self.content, entity)?;
        let brings_up = self.content.machine(id)?.kind == MachineKind::Extractor;
        let strike = if brings_up { self.clock_help(built.team, Bonus::DeepStrike, pos).into() } else { 0 };
        let speed = strike + self.raid_pct(built.team, tier_shown(view.tier));
        let force = self.clock_help(built.team, Bonus::LightHour, pos).into();
        let most = |pct: u64| pct.min(Aid::MOST.into()) as u8;
        Some(Aid { speed: most(speed), force: most(force) })
    }
}
