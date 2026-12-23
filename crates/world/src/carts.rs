//! Horse carts on their rounds: setting up a route, putting carts on it, and what they
//! take from and bring to the factories. As in `commands.rs`, everything is checked
//! before anything changes.

use crate::commands::{Who, BUILD_REACH_MM, HAND_REACH_MM};
use crate::{stacks, World};
use ff_animals::carts::{plan, road_free, yard_kind, Built, Cart, Phase, Route, Yards, MOST_STOPS};
use ff_api::{Audience, BuildKind, EntityId, Event, Refusal, RouteStop, SiteChange, Stack, TeamId};
use ff_base::Pos;
use ff_building::Shape;
use ff_content::{Amounts, MachineId, TransportId, TransportKind};
use std::sync::Arc;

/// The buildings as one team sees them.
struct Of<'a>(&'a World, TeamId);

impl Built for Of<'_> {
    fn yard(&self, entity: EntityId) -> Result<Pos, Refusal> {
        let built = self.0.building.get(entity).ok_or(Refusal::NoSuchThing {})?;
        if built.team != self.1 {
            return Err(Refusal::NotYours {});
        }
        match built.shape {
            Shape::Block { kind: BuildKind::Machine { id }, pos, .. } if yard_kind(&self.0.content, id).is_some() => {
                Ok(pos)
            }
            _ => Err(Refusal::NotPossibleHere {}),
        }
    }
    fn distance(&self, entity: EntityId, from: Pos) -> u64 {
        self.0.building.distance(&self.0.content, entity, from).unwrap_or(u64::MAX)
    }
    fn way(&self, entity: EntityId) -> TransportKind {
        self.0.yard_way(entity).unwrap_or(TransportKind::Cart)
    }
    fn water(&self, x: i32, z: i32) -> Option<i32> {
        self.0.map.land().water(x, z)
    }
}

impl World {
    fn yard_machine(&self, entity: EntityId) -> Option<MachineId> {
        match self.building.get(entity)?.shape {
            Shape::Block { kind: BuildKind::Machine { id }, .. } => Some(id),
            _ => None,
        }
    }

    /// Which vehicles load at this building.
    fn yard_way(&self, entity: EntityId) -> Option<TransportKind> {
        yard_kind(&self.content, self.yard_machine(entity)?)
    }

    pub(crate) fn is_yard(&self, entity: EntityId, team: TeamId) -> bool {
        Of(self, team).yard(entity).is_ok()
    }

    /// The nearest stop of this route, if the player can reach its yard.
    fn stop_near(&self, who: Who, stops: &[RouteStop]) -> Result<usize, Refusal> {
        let far = |s: &RouteStop| self.building.distance(&self.content, s.yard, who.pos).unwrap_or(u64::MAX);
        let nearest = stops.iter().take(MOST_STOPS).enumerate().map(|(i, s)| (far(s), i)).min();
        nearest.filter(|(far, _)| *far <= BUILD_REACH_MM).map(|(_, i)| i).ok_or(Refusal::TooFar {})
    }

    pub(crate) fn set_route(&mut self, who: Who, old: Option<EntityId>, stops: &[RouteStop]) -> Result<(), Refusal> {
        if stops.iter().any(|s| s.only.is_some_and(|i| self.content.item(i).is_none())) {
            return Err(Refusal::NoSuchThing {});
        }
        self.carts.check_route(old, who.team)?;
        stops.iter().take(MOST_STOPS).try_for_each(|s| Of(self, who.team).yard(s.yard).map(|_| ()))?;
        self.stop_near(who, stops)?;
        // What others have built is left out: the answer would tell where they are, however
        // far away. A cart finds out when it leaves.
        let own = self.building.of(who.team);
        let (stops, roads) = plan(stops, &Of(self, who.team), &*self.map, &(&*self.map, &own))?;
        let id = match old {
            Some(id) => id,
            None => {
                let (id, next) = self.new_entity()?;
                self.next_entity = next;
                id
            }
        };
        self.carts.set_route(id, Route { team: who.team, stops, roads });
        self.events.push((Audience::Team { team: who.team }, Event::RouteSet { route: id, by: who.id }));
        Ok(())
    }

    pub(crate) fn remove_route(&mut self, who: Who, id: EntityId) -> Result<(), Refusal> {
        self.carts.check_remove_route(id, who.team)?;
        self.carts.remove_route(id);
        self.events.push((Audience::Team { team: who.team }, Event::RouteGone { route: id, by: who.id }));
        Ok(())
    }

    pub(crate) fn assign_cart(&mut self, who: Who, route: EntityId, kind: TransportId) -> Result<(), Refusal> {
        let content = Arc::clone(&self.content);
        let there = self.carts.check_add(&content, route, kind, who.team)?;
        let stop = self.stop_near(who, &there.stops)?;
        // A barge needs docks, a rail cart rail yards.
        let way = content.transport(kind).map(|t| t.kind);
        if there.stops.first().and_then(|s| self.yard_way(s.yard)) != way {
            return Err(Refusal::NotPossibleHere {});
        }
        if !self.progress.team(who.team).is_some_and(|t| t.may_build_transport(kind)) {
            return Err(Refusal::NotUnlocked {});
        }
        let none = Amounts::new();
        let cost = content.transport(kind).map_or(&none, |t| &t.build_cost);
        let (id, next) = self.new_entity()?;
        let bag = self.bag_with(who, |bag| bag.take(cost))?;

        self.set_bag(who, bag);
        self.count(|b| &mut b.spent, cost);
        self.next_entity = next;
        self.carts.add(&content, id, route, kind, stop as u8, self.tick());
        Ok(())
    }

    /// A cart at a stop stands in the middle of its yard, so there the yard counts.
    fn cart_near(&self, who: Who, cart: &Cart, reach: u64) -> Result<(), Refusal> {
        let route = self.carts.route(cart.route).filter(|_| matches!(cart.phase, Phase::Stop { .. }));
        let far = match route.and_then(|r| r.stops.get(usize::from(cart.stop))) {
            Some(stop) => Of(self, who.team).distance(stop.yard, who.pos),
            None => {
                let mut at = self.carts.place(cart, self.tick(), &*self.map);
                // A barge floats on the water, not on its bed.
                if self.content.transport(cart.kind).is_some_and(|t| t.kind == TransportKind::Boat) {
                    at.y = self.map.land().water(at.x, at.z).map_or(at.y, |w| at.y.max(w));
                }
                at.distance(who.pos)
            }
        };
        (far <= reach).then_some(()).ok_or(Refusal::TooFar {})
    }

    /// Everything on it and the full cost must fit into the bag.
    pub(crate) fn remove_cart(&mut self, who: Who, id: EntityId) -> Result<(), Refusal> {
        let content = Arc::clone(&self.content);
        let cart = self.carts.check_remove(id, who.team)?;
        self.cart_near(who, cart, BUILD_REACH_MM)?;
        let none = Amounts::new();
        let cost = content.transport(cart.kind).map_or(&none, |t| &t.build_cost);
        let load = cart.luggage.items().map(|(item, amount)| Stack { item, amount });
        let back: Vec<Stack> = load.chain(stacks(cost)).collect();
        let bag = self.bag_with(who, |bag| bag.add(&content, &back))?;

        self.set_bag(who, bag);
        self.count(|b| &mut b.refunded, cost);
        self.carts.remove(id);
        self.got(who, &back);
        Ok(())
    }

    /// Takes something off a cart by hand. So a load that no yard takes is never stuck.
    pub(crate) fn unload_cart(&mut self, who: Who, id: EntityId, stack: Stack) -> Result<(), Refusal> {
        if stack.amount == 0 {
            return Err(Refusal::Invalid {});
        }
        let cart = self.carts.check_remove(id, who.team)?;
        self.cart_near(who, cart, HAND_REACH_MM)?;
        let items = vec![(stack.item, stack.amount)];
        cart.luggage.clone().take(&items)?;
        let bag = self.bag_with(who, |bag| bag.add(&self.content, &[stack]))?;

        self.carts.unload(id, &items)?;
        self.set_bag(who, bag);
        self.got(who, &[stack]);
        Ok(())
    }

    /// Before each tick of the factories: what carts bring and take is a change like any
    /// other, so copies of a site stay equal to it.
    pub(crate) fn drive(&mut self) {
        let (content, now) = (Arc::clone(&self.content), self.tick());
        let mut carts = self.carts.take_out();
        carts.step(&content, now, self);
        self.carts = carts;
    }
}

impl Yards for World {
    fn look(&self, yard: EntityId, team: TeamId) -> Option<(u16, Vec<Stack>)> {
        // A station that needs force stands still without it, and so does what waits there.
        if !self.is_yard(yard, team) || !self.factory.powered(yard) {
            return None;
        }
        let slots = self.content.machine(self.yard_machine(yard)?)?.slots;
        Some((slots, self.factory.view(&self.content, yard)?.inside))
    }
    fn take(&mut self, yard: EntityId, s: Stack) -> bool {
        self.trade(SiteChange::Take { entity: yard, item: s.item, amount: s.amount }, yard)
    }
    fn put(&mut self, yard: EntityId, s: Stack) -> bool {
        self.trade(SiteChange::Put { entity: yard, item: s.item, amount: s.amount }, yard)
    }
    fn one_at_a_time(&self, yard: EntityId) -> bool {
        self.yard_way(yard) == Some(TransportKind::Rail)
    }
    fn road_free(&self, road: &[Pos], ends: [EntityId; 2]) -> bool {
        // The team doesn't matter for distances.
        road_free(road, ends, &Of(self, TeamId(0)), &*self.map, &(&*self.map, &self.building))
    }
}

impl World {
    fn trade(&mut self, change: SiteChange, yard: EntityId) -> bool {
        let Some(site) = self.building.get(yard).map(|b| b.site) else { return false };
        let possible = self.factory.check(&self.content, site, &change).is_ok();
        if possible {
            self.change(site, change);
        }
        possible
    }
}
