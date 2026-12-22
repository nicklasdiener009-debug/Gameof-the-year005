//! A first expedition, as a stand-in inside the home world: one round at a time on a ground
//! away from the homes. No lobby and no ledger yet, so goods stay in the player's own bag and
//! the round's questions are answered at once. The rules are those of `ff-expeditions`.

use crate::commands::{Who, HAND_REACH_MM};
use crate::World;
use ff_api::{PlayerId, Refusal, Stack, TripId};
use ff_base::{Bad, Pos, Reader, Wire};
use ff_content::{Content, ItemId};
use ff_expeditions::{Arrival, Bags, Goods, Outcome, Round, Rules, Size};
use ff_players::Players;

#[derive(Clone)]
pub(crate) struct Away {
    pub(crate) rules: Rules,
    pub(crate) round: Option<Round>,
    /// How many trips there have been: each has its own number.
    trips: u32,
}

struct Carried<'a>(&'a Players, &'a Content);

impl Bags for Carried<'_> {
    fn all(&self, player: PlayerId) -> Goods {
        let mut all = Goods::new();
        if let Some(p) = self.0.get(player) {
            for s in p.bag.slots().iter().flatten() {
                *all.entry(s.item).or_default() += s.amount;
            }
        }
        all
    }

    fn has_room(&self, player: PlayerId, item: ItemId, amount: u32) -> bool {
        let Some(p) = self.0.get(player) else { return false };
        p.bag.clone().add(self.1, &[Stack { item, amount }]).is_ok()
    }
}

impl Away {
    pub(crate) fn new(content: &Content) -> Result<Self, String> {
        let rules = Rules::read(content).map_err(|id| format!("balance: {id} is missing or makes no sense"))?;
        Ok(Self { rules, round: None, trips: 0 })
    }

    /// Nothing to remember: no section in the save.
    pub(crate) fn is_empty(&self) -> bool {
        self.round.is_none() && self.trips == 0
    }

    pub(crate) fn write(&self, out: &mut Vec<u8>) {
        self.trips.put(out);
        self.round.is_some().put(out);
        if let Some(round) = &self.round {
            round.write(out);
        }
    }

    pub(crate) fn read(mut self, r: &mut Reader) -> Result<Self, Bad> {
        self.trips = Wire::get(r)?;
        self.round = bool::get(r)?.then(|| Round::read(r)).transpose()?;
        Ok(self)
    }
}

impl World {
    /// Is this player on the expedition ground?
    pub fn is_away(&self, player: PlayerId) -> bool {
        self.away.round.as_ref().is_some_and(|r| r.pocket(player).is_some())
    }

    /// Where a party comes in, and where it gets out.
    pub fn expedition_places(&self) -> (Pos, Pos) {
        let mm = |name, else_| (self.number(name, else_) * 1000) as i32;
        let (x, z) = (mm("expedition_ground_x_m", 0), mm("expedition_ground_z_m", 200));
        let exit = z.saturating_add(mm("expedition_exit_north_m", 30));
        let on_ground = |x, z| self.map.land().on_ground(x, z);
        (on_ground(x, z), on_ground(x, exit))
    }

    /// Sets out from the own start with everything in the bag.
    pub(crate) fn set_out(&mut self, who: Who) -> Result<(), Refusal> {
        let reach = self.number("expedition_set_out_reach_m", 32) * 1000;
        if !who.pos.within(self.map.start(who.team), reach) {
            return Err(Refusal::TooFar {});
        }
        let raiding = self.hours.raids.visitors().any(|(p, ..)| p == who.id);
        let riding = self.animals.all().any(|(_, m)| m.rider == Some(who.id));
        if raiding || riding || self.hours.raids.is_raided(who.team) {
            return Err(Refusal::Busy {});
        }
        let now = self.tick();
        let goods = Carried(&self.players, &self.content).all(who.id);
        let trip = TripId { home: 0, epoch: self.epoch, counter: self.away.trips };
        let arrival = [Arrival { trip, player: who.id, goods }];
        let mut round = match self.away.round.take() {
            Some(round) => round,
            None => Round::new(&self.away.rules, now, Size::Squad {}),
        };
        let mut came = round.arrive(&self.away.rules, now, &arrival);
        // Nobody is inside any more: the next round begins.
        if came.is_err() && self.players.all().all(|(id, _)| round.pocket(id).is_none()) {
            self.rot(&round);
            round = Round::new(&self.away.rules, now, Size::Squad {});
            came = round.arrive(&self.away.rules, now, &arrival);
        }
        self.away.round = Some(round);
        came?;
        self.away.trips += 1;
        self.players.stop_crafting(who.id);
        self.players.stop_mining(who.id);
        let (entry, _) = self.expedition_places();
        self.players.carry_to(who.id, entry);
        self.stand_free(who.id);
        Ok(())
    }

    /// What still lies on the ground when a round is given up is gone for good.
    fn rot(&mut self, round: &Round) {
        for (_, pile) in round.piles() {
            self.count(|b| &mut b.used, &[(pile.item, pile.amount)]);
        }
    }

    /// A step or a drawn sword: no longer on the way out.
    pub(crate) fn stay(&mut self, player: PlayerId) {
        if let Some(round) = &mut self.away.round {
            round.stop_leaving(player);
        }
    }

    pub(crate) fn want_out(&mut self, who: Who) -> Result<(), Refusal> {
        let (_, exit) = self.expedition_places();
        let now = self.tick();
        if !self.is_away(who.id) {
            return Err(Refusal::NotInGame {});
        }
        if !who.pos.within(exit, HAND_REACH_MM) {
            return Err(Refusal::TooFar {});
        }
        let round = self.away.round.as_mut().ok_or(Refusal::NotInGame {})?;
        round.start_leaving(&self.away.rules, now, who.id)
    }

    /// Takes up every pile within reach that fits into the bag.
    pub(crate) fn pick_up_piles(&mut self, who: Who) -> Result<(), Refusal> {
        let (now, epoch) = (self.tick(), self.epoch);
        let near = |(id, pile): (_, &ff_expeditions::Pile)| who.pos.within(pile.pos, HAND_REACH_MM).then_some(id);
        let round = self.away.round.as_ref().ok_or(Refusal::NotInGame {})?;
        let near: Vec<_> = round.piles().filter_map(near).collect();
        if near.is_empty() {
            return Err(Refusal::NoSuchThing {});
        }
        let mut refused = Ok(());
        let mut taken = false;
        for pile in near {
            let Some(round) = self.away.round.as_mut() else { break };
            let got = round.take(now, epoch, who.id, pile, &Carried(&self.players, &self.content));
            let got = match got {
                Ok(None) => {
                    let number = round.to_ask().map(|a| a.number);
                    number.and_then(|n| round.answer(now, n, true, &Carried(&self.players, &self.content)))
                }
                Ok(got) => got,
                Err(e) => {
                    refused = Err(e);
                    None
                }
            };
            if let Some(Outcome::Got { player, item, amount }) = got {
                taken = true;
                self.put_in_bag(player, item, amount);
            }
        }
        if taken {
            Ok(())
        } else {
            refused
        }
    }

    fn put_in_bag(&mut self, player: PlayerId, item: ItemId, amount: u32) {
        let goods = [Stack { item, amount }];
        // Room was asked for before; what still does not fit is counted as gone.
        let content = &self.content;
        if self.players.bag_mut(player).is_none_or(|bag| bag.add(content, &goods).is_err()) {
            goods.iter().for_each(|s| self.count(|b| &mut b.used, &[(s.item, s.amount)]));
        }
    }

    /// Items on the ground of the expedition.
    pub(crate) fn lying_away(&self) -> impl Iterator<Item = (ItemId, u64)> + '_ {
        self.away.round.iter().flat_map(|r| r.piles()).map(|(_, p)| (p.item, p.amount.into()))
    }

    pub(crate) fn step_away(&mut self) {
        let now = self.tick();
        let Some(round) = &mut self.away.round else { return };
        let players = &self.players;
        let at = |p| players.get(p).map_or_else(Pos::default, |p| p.pos);
        let out = round.tick(&self.away.rules, now, &Carried(players, &self.content), &at);
        for outcome in out {
            self.come_home(outcome);
        }
        self.settle_away();
        if self.away.round.as_ref().is_some_and(|r| r.is_done(now)) {
            if let Some(round) = self.away.round.take() {
                self.rot(&round);
            }
        }
    }

    /// No ledger yet: every trip that ended is settled at once.
    fn settle_away(&mut self) {
        if let Some(round) = &mut self.away.round {
            let ended: Vec<TripId> = round.to_settle().map(|(trip, _)| trip).collect();
            ended.into_iter().for_each(|trip| round.settled(trip));
        }
    }

    /// Out alive with the bag, or lost: then the bag lies out there and only the pocket
    /// comes home.
    fn come_home(&mut self, outcome: Outcome) {
        let (player, lost) = match outcome {
            Outcome::GotOut { player, .. } => (player, false),
            Outcome::Lost { player, .. } => (player, true),
            Outcome::Got { player, item, amount } => return self.put_in_bag(player, item, amount),
        };
        if lost {
            let all = Carried(&self.players, &self.content).all(player);
            if let Some(bag) = self.players.bag_mut(player) {
                let all: Vec<(ItemId, u32)> = all.into_iter().collect();
                bag.take(&all).expect("it is what the bag holds");
            }
        }
        // whoever has no life left lies here and gets up at home like anywhere else
        if self.fights.has_fallen(player) {
            return;
        }
        self.out_of_fight(player);
        let Some(team) = self.players.get(player).map(|p| p.team) else { return };
        self.players.carry_to(player, self.map.start(team));
        self.stand_free(player);
    }

    /// Somebody on the expedition has no life left.
    pub(crate) fn fell_away(&mut self, player: PlayerId) {
        let Some(pos) = self.players.get(player).map(|p| p.pos) else { return };
        let Some(round) = &mut self.away.round else { return };
        if let Some(outcome) = round.died(player, pos, &Carried(&self.players, &self.content)) {
            self.come_home(outcome);
            self.settle_away();
        }
    }
}
