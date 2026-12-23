//! Trade contracts: at each bell one order for each team, filled at its Market Hall.

use crate::commands::Who;
use crate::World;
use ff_api::{EntityId, Event, Refusal, Stack, TeamId};
use ff_base::{Bad, Reader, Wire};
use ff_content::{How, ItemId, MachineId, RecipeId, UnlockId};
use ff_economy::orders::{Candidate, Order, Passed, Refused, Seat, Terms};
use std::collections::{BTreeMap, BTreeSet};

const POSTED: u8 = 1;
const TAKEN: u8 = 2;
const FILLED: u8 = 3;
const MISSED: u8 = 4;

/// A good the wharf lists, with its price of this bell.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Listed {
    pub item: ItemId,
    pub index: u32,
    pub last_load: u32,
    /// Normal output of one team in a bell.
    pub quota: u64,
}

/// The order as its team sees it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OrderView {
    pub order: Order,
    pub coins: u64,
    pub drawing: bool,
    pub half_ends: u64,
    pub second: bool,
    pub accept_ends: u64,
}

#[derive(Clone, Default)]
pub(crate) struct Contracts {
    pub(crate) seats: BTreeMap<TeamId, Seat>,
    /// From the market, set anew after loading. Not part of the state.
    listed: Vec<Listed>,
    bell_ticks: u64,
}

impl Contracts {
    pub(crate) fn write(&self, out: &mut Vec<u8>) {
        (self.seats.len() as u32).put(out);
        for (team, seat) in &self.seats {
            team.put(out);
            seat.write(out);
        }
    }

    pub(crate) fn read(&mut self, r: &mut Reader) -> Result<(), Bad> {
        for _ in 0..u32::get(r)? {
            let team = TeamId::get(r)?;
            if self.seats.keys().next_back().is_some_and(|&last| last >= team) {
                return Err(Bad::Value);
            }
            self.seats.insert(team, Seat::read(r)?);
        }
        Ok(())
    }
}

fn refusal(why: Refused) -> Refusal {
    match why {
        Refused::NoOrder | Refused::NotAccepted => Refusal::NotPossibleHere {},
        Refused::TooLate | Refused::AlreadyAccepted => Refusal::Busy {},
        Refused::TooMany => Refusal::Invalid {},
        Refused::NotFresh => Refusal::NotEnoughItems {},
    }
}

impl World {
    /// The goods the wharf lists and how long a bell is. Orders are only posted
    /// while there are goods.
    pub fn list_goods(&mut self, bell_ticks: u64, listed: Vec<Listed>) {
        self.contracts.bell_ticks = bell_ticks;
        self.contracts.listed = listed;
    }

    /// The order of this team, if the wharf has one for it.
    pub fn order(&self, team: TeamId) -> Option<&Order> {
        self.contracts.seats.get(&team)?.order.as_ref()
    }

    pub fn order_view(&self, team: TeamId) -> Option<OrderView> {
        let seat = self.contracts.seats.get(&team)?;
        let order = seat.order.clone()?;
        let terms = Terms::load(&self.content)?;
        let bell = self.contracts.bell_ticks.max(4);
        Some(OrderView {
            coins: u64::try_from(order.gross() / 100).unwrap_or(u64::MAX),
            drawing: (seat.wins + 1).is_multiple_of(terms.plans_every.max(1)),
            half_ends: (self.tick() / (bell / 2) + 1) * (bell / 2),
            second: self.second_half(),
            accept_ends: order.bell * bell + bell / 4,
            order,
        })
    }

    fn second_half(&self) -> bool {
        let bell = self.contracts.bell_ticks.max(2);
        self.tick() % bell >= bell / 2
    }

    /// The family of a good is the machine that makes it.
    fn family(&self, item: ItemId) -> Option<MachineId> {
        let makes = self.content.recipes.iter().find(|r| r.outputs.iter().any(|(i, _)| *i == item))?;
        makes.machines.first().copied()
    }

    /// Whether the team knows how to get this item from what lies in the ground.
    fn can_make(&self, team: TeamId, item: ItemId, seen: &mut BTreeSet<ItemId>) -> bool {
        if self.content.resources.iter().any(|r| r.item == item) {
            return true;
        }
        if !seen.insert(item) {
            return false;
        }
        let Some(known) = self.progress.team(team) else { return false };
        let recipes = self.content.recipes.iter().enumerate();
        let found = recipes
            .filter(|(i, r)| known.may_make(RecipeId(*i as u16)) && r.outputs.iter().any(|(o, _)| *o == item))
            .any(|(_, r)| r.inputs.iter().all(|(input, _)| self.can_make(team, *input, seen)));
        seen.remove(&item);
        found
    }

    fn candidates(&self, team: TeamId) -> Vec<Candidate> {
        let one = |l: &Listed| {
            let value = self.content.item(l.item)?.value;
            let family = self.family(l.item)?.0;
            self.can_make(team, l.item, &mut BTreeSet::new()).then_some(Candidate {
                item: l.item,
                family,
                index: l.index,
                last_load: l.last_load,
                quota: l.quota,
                value,
            })
        };
        self.contracts.listed.iter().filter_map(one).collect()
    }

    /// After each tick of the factories: counts machine output and passes time.
    pub(crate) fn tick_orders(&mut self) {
        if self.contracts.listed.is_empty() || self.contracts.bell_ticks < 2 {
            return;
        }
        let Some(terms) = Terms::load(&self.content) else { return };
        for (site, (team, _)) in &self.sites.held {
            let Some(seat) = self.contracts.seats.get_mut(team) else { continue };
            for (_, recipe, runs) in self.factory.finished(*site) {
                let Some(r) = self.content.recipe(recipe) else { continue };
                for &(item, n) in &r.outputs {
                    let family = r.machines.first().map(|m| m.0);
                    seat.made(&terms, item, family, u64::from(n) * u64::from(runs));
                }
            }
        }
        // Once a second is soon enough for the bell.
        if !self.tick().is_multiple_of(ff_base::TICKS_PER_SECOND) {
            return;
        }
        let half = self.tick() / (self.contracts.bell_ticks / 2);
        let second = self.second_half();
        let teams: Vec<TeamId> = self.progress.teams().collect();
        for team in teams {
            let Some(known) = self.progress.team(team) else { continue };
            let stage = self.content.stage(known.stage()).map_or(1, |s| s.order);
            let pct = u32::from(known.delivery_pct());
            let mut seat = self.contracts.seats.remove(&team).unwrap_or_default();
            if let Some(order) = &mut seat.order {
                order.grow(&terms, pct, second);
            }
            let passed = seat.advance(half, |seat, bell| seat.post(&terms, bell, stage, pct, &self.candidates(team)));
            self.contracts.seats.insert(team, seat);
            for what in passed {
                let (item, news) = match what {
                    Passed::Posted(item) => (item, POSTED),
                    Passed::Missed(item) => (item, MISSED),
                };
                self.tell_team(team, Event::OrderNews { item, news });
            }
        }
    }

    pub(crate) fn accept_order(&mut self, who: Who, market: EntityId, item: ItemId) -> Result<(), Refusal> {
        self.at_market(who, market)?;
        let bell = self.contracts.bell_ticks.max(4);
        // A quarter of the bell to decide.
        let early = self.tick() % bell < bell / 4;
        let seat = self.contracts.seats.get_mut(&who.team).ok_or(Refusal::NotPossibleHere {})?;
        if seat.order.as_ref().is_none_or(|o| o.item != item) {
            return Err(Refusal::NotPossibleHere {});
        }
        seat.accept(early).map_err(refusal)?;
        self.tell_team(who.team, Event::OrderNews { item, news: TAKEN });
        Ok(())
    }

    /// The reward of the `wins`th filled order: every few times a drawing the team
    /// doesn't have, else a machine part of its stage.
    fn reward(&self, team: TeamId, terms: &Terms, wins: u32) -> (Option<UnlockId>, Option<ItemId>) {
        let Some(known) = self.progress.team(team) else { return (None, None) };
        if wins.is_multiple_of(terms.plans_every.max(1)) {
            let drawing = (0..self.content.unlocks.len()).map(|i| UnlockId(i as u16)).find(|&u| {
                self.content.unlock(u).is_some_and(|d| {
                    d.how == How::Found
                        && known.reached(&self.content, d.stage)
                        && !known.unlocked().contains(&u)
                        && d.needs.iter().all(|n| known.unlocked().contains(n))
                })
            });
            if drawing.is_some() {
                return (drawing, None);
            }
        }
        let parts: Vec<ItemId> = self
            .content
            .parts
            .iter()
            .map(|p| p.item)
            .filter(|&i| self.content.item(i).is_some_and(|i| known.reached(&self.content, i.stage)))
            .collect();
        let at = (wins.max(1) - 1) as usize;
        (None, (!parts.is_empty()).then(|| parts[at % parts.len()]))
    }

    pub(crate) fn deliver_order(&mut self, who: Who, market: EntityId, stack: Stack) -> Result<(), Refusal> {
        self.at_market(who, market)?;
        let terms = Terms::load(&self.content).ok_or(Refusal::NotPossibleHere {})?;
        let bell = self.contracts.bell_ticks.max(2);
        let second = self.second_half();
        let now = self.tick() / bell;
        // Everything is tried on copies first, so that a refusal changes nothing.
        let mut seat = self.contracts.seats.get(&who.team).ok_or(Refusal::NotPossibleHere {})?.clone();
        if seat.order.as_ref().is_none_or(|o| o.item != stack.item || o.bell != now) {
            return Err(Refusal::NotPossibleHere {});
        }
        let items = vec![(stack.item, stack.amount)];
        let mut bag = self.bag_with(who, |bag| bag.take(&items))?;
        let filled = seat.deliver(now, stack.amount.into(), second).map_err(refusal)?;
        let reward = filled.map(|f| self.reward(who.team, &terms, f.wins));
        if let Some((_, Some(part))) = reward {
            bag.add(&self.content, &[Stack { item: part, amount: 1 }])?;
        }
        if let Some(f) = filled {
            let coins = u64::try_from(f.gross / 100).map_err(|_| Refusal::Invalid {})?;
            self.progress.pay(who.team, coins)?;
        }

        self.contracts.seats.insert(who.team, seat);
        self.set_bag(who, bag);
        self.count(|b| &mut b.sold, &items);
        if let Some((drawing, part)) = reward {
            self.tell_team(who.team, Event::OrderNews { item: stack.item, news: FILLED });
            if let Some(unlock) = drawing {
                // Chosen among those the team may get.
                if self.progress.find(&self.content, who.team, unlock).is_ok() {
                    self.tell_team(who.team, Event::Unlocked { unlock });
                }
            }
            if let Some(item) = part {
                self.count(|b| &mut b.bought, &[(item, 1)]);
                self.got(who, &[Stack { item, amount: 1 }]);
            }
        }
        Ok(())
    }
}
