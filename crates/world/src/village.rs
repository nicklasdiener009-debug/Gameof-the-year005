//! What the villages make for a small team, so that few players need not plan every line. The team
//! names a good and a chest of its own; from then on the villages bring it there, while somebody of
//! the team is in the world. How many goods, how fast and how much at a time are numbers of the
//! content: a team of four gets none.

use crate::commands::{Who, HAND_REACH_MM};
use crate::World;
use ff_api::{BuildKind, EntityId, Refusal, SiteChange, TeamId};
use ff_base::{wire_struct, TICKS_PER_SECOND};
use ff_building::Shape;
use ff_content::{ItemId, RecipeId, StageId};
use std::collections::BTreeMap;

/// Ticks from one load to the next.
const LOAD_TICKS: u64 = 10 * TICKS_PER_SECOND;

wire_struct! {
    /// One good the villages make for a team.
    #[derive(Copy)]
    pub struct VillageGood {
        pub item: ItemId,
        /// The chest it is brought to. It may be gone by now; then nothing comes.
        pub store: EntityId,
        /// Something of it was brought already.
        pub begun: bool,
    }
}

wire_struct! {
    #[derive(Default)]
    pub struct Villages {
        /// In the order in which they were asked for. When a team grows, the first ones go on.
        pub goods: Vec<VillageGood>,
        /// The ticks at which villages that were sent home can make something else.
        pub rest: Vec<u64>,
    }
}

/// The villages as their team sees them.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct VillageView {
    pub goods: Vec<VillageGood>,
    /// So many goods they make for the team now.
    pub most: u32,
    /// Milestones and great deliveries until there is one more; 0 when there never is.
    pub next_in: u32,
    pub rest: Vec<u64>,
}

pub(crate) type AllVillages = BTreeMap<TeamId, Villages>;

impl World {
    fn team_size(&self, team: TeamId) -> usize {
        // As for the great delivery, everybody who ever joined counts, here or not.
        self.players.all().filter(|(_, p)| p.team == team).count()
    }

    /// How many goods the villages make for a team now, and after how many more steps there is
    /// one more; 0 when there never is.
    fn village_most(&self, team: TeamId) -> (u32, u32) {
        let Some(progress) = self.progress.team(team) else { return (0, 0) };
        let (members, steps) = (self.team_size(team), progress.steps_done(&self.content));
        let start = self.number(&format!("village_goods_start_{members}"), 0).min(1000);
        let pct = self.number(&format!("village_goods_pct_{members}"), 0).min(1000);
        let more = steps * pct / 100;
        // The first step with which it is one more.
        let next = (pct > 0).then(|| ((more + 1) * 100).div_ceil(pct) - steps);
        let next = next.filter(|n| *n <= progress.steps_left(&self.content)).unwrap_or(0);
        ((start + more) as u32, next as u32)
    }

    pub fn village_view(&self, team: TeamId) -> VillageView {
        let (most, next_in) = self.village_most(team);
        let own = self.villages.get(&team).cloned().unwrap_or_default();
        VillageView { goods: own.goods, most, next_in, rest: own.rest }
    }

    fn is_open_store(&self, entity: EntityId) -> bool {
        let Some(Shape::Block { kind: BuildKind::Machine { id }, .. }) = self.building.get(entity).map(|b| &b.shape)
        else {
            return false;
        };
        self.content.machine(*id).is_some_and(|m| m.is_open_store())
    }

    /// Has a good brought to a chest from now on, or none any more. A good that the villages make
    /// already moves to this chest.
    pub(crate) fn ask_village(&mut self, who: Who, store: EntityId, item: Option<ItemId>) -> Result<(), Refusal> {
        self.own(who, store, HAND_REACH_MM)?;
        if !self.is_open_store(store) {
            return Err(Refusal::NotPossibleHere {});
        }
        let now = self.tick();
        let mut own = self.villages.get(&who.team).cloned().unwrap_or_default();
        own.rest.retain(|until| *until > now);
        let here = own.goods.iter().position(|g| g.store == store);
        match item {
            None => {
                let gone = own.goods.remove(here.ok_or(Refusal::NoSuchThing {})?);
                if gone.begun {
                    let minutes = self.number("village_rest_minutes", 20);
                    own.rest.push(now + minutes * 60 * TICKS_PER_SECOND);
                }
            }
            Some(item) => {
                if here.is_some() {
                    return Err(Refusal::Busy {});
                }
                if let Some(old) = own.goods.iter_mut().find(|g| g.item == item) {
                    old.store = store;
                } else {
                    self.may_ask(who.team, item)?;
                    let most = self.village_most(who.team).0 as usize;
                    if own.goods.len() + own.rest.len() >= most {
                        return Err(Refusal::NoRoom {});
                    }
                    own.goods.push(VillageGood { item, store, begun: false });
                }
            }
        }
        if own == Villages::default() {
            self.villages.remove(&who.team);
        } else {
            self.villages.insert(who.team, own);
        }
        Ok(())
    }

    /// Only what the team could make itself.
    fn may_ask(&self, team: TeamId, item: ItemId) -> Result<(), Refusal> {
        let recipe = self.content.village_recipe(item).ok_or(Refusal::NotPossibleHere {})?;
        let id: RecipeId = self.content.find_recipe(&recipe.id).ok_or(Refusal::NoSuchThing {})?;
        let known = self.progress.team(team).ok_or(Refusal::NotUnlocked {})?;
        known.may_make(id).then_some(()).ok_or(Refusal::NotUnlocked {})
    }

    /// Every few seconds a load of each good arrives.
    pub(crate) fn tick_villages(&mut self) {
        let now = self.tick();
        if self.villages.is_empty() || !now.is_multiple_of(LOAD_TICKS) {
            return;
        }
        let teams: Vec<TeamId> = self.villages.keys().copied().collect();
        for team in teams.into_iter().filter(|t| self.is_online(*t)).collect::<Vec<_>>() {
            let Some(stage) = self.progress.team(team).map(|t| t.stage()) else { continue };
            let most = self.village_most(team).0 as usize;
            let goods = self.villages[&team].goods.clone();
            for (n, good) in goods.into_iter().enumerate().take(most) {
                if self.bring(team, stage, now, good) {
                    if let Some(own) = self.villages.get_mut(&team) {
                        own.goods[n].begun = true;
                    }
                }
            }
        }
    }

    fn bring(&mut self, team: TeamId, stage: StageId, now: u64, good: VillageGood) -> bool {
        let Some(site) = self.building.get(good.store).filter(|b| b.team == team).map(|b| b.site) else { return false };
        let Some((pieces, ticks)) = self.content.village_rate(good.item, stage) else { return false };
        // By the clock, so that no part of a piece is lost and nothing has to be kept.
        let until = |tick: u64| u128::from(tick) * u128::from(pieces) / u128::from(ticks);
        let due = until(now) - until(now - LOAD_TICKS);
        let stack = self.content.item(good.item).map_or(0, |i| i.stack);
        let full = u128::from(stack) * u128::from(self.number("village_stacks", 4));
        let there = self
            .factory
            .view(&self.content, good.store)
            .map_or(u128::MAX, |v| v.inside.iter().filter(|s| s.item == good.item).map(|s| u128::from(s.amount)).sum());
        let room = self.factory.room(&self.content, good.store, good.item).unwrap_or(0);
        let amount = due.min(full.saturating_sub(there)).min(room.into()) as u32;
        let change = SiteChange::Put { entity: good.store, item: good.item, amount };
        if amount == 0 || self.factory.check(&self.content, site, &change).is_err() {
            return false;
        }
        self.change(site, change);
        self.count(|b| &mut b.bought, &[(good.item, amount)]);
        true
    }

    /// Goods that a newer content no longer has the villages make are left out of a save.
    pub(crate) fn forget_old_village_goods(&mut self) {
        let content = std::sync::Arc::clone(&self.content);
        for own in self.villages.values_mut() {
            own.goods.retain(|g| content.village_recipe(g.item).is_some());
        }
        self.villages.retain(|_, own| *own != Villages::default());
    }

    pub(crate) fn villages_fit(&self) -> bool {
        self.villages.iter().all(|(team, own)| {
            let twice = |n: usize, g: &VillageGood| {
                own.goods[..n].iter().any(|other| other.item == g.item || other.store == g.store)
            };
            let goods = own.goods.iter().enumerate();
            self.progress.team(*team).is_some()
                && goods.clone().all(|(n, g)| !twice(n, g) && g.store.0 < self.next_entity)
        })
    }
}
