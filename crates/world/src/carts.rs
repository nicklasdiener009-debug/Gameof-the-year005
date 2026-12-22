//! Horse carts on their rounds: setting up a route, putting carts on it, and what they
//! take from and bring to the factories. As in `commands.rs`, everything is checked
//! before anything changes.

use crate::commands::{Who, BUILD_REACH_MM};
use crate::{stacks, World};
use ff_animals::carts::{road_free, Route, Yards};
use ff_animals::Carts;
use ff_api::{Audience, BuildKind, EntityId, Event, Ground, Refusal, RouteStop, SiteChange, Stack, TeamId};
use ff_base::Pos;
use ff_building::Shape;
use ff_content::{Amounts, TransportId};
use std::sync::Arc;

/// The machine at which carts load and unload.
const YARD: &str = "cart_stop";
/// Around a yard nothing is in the way: carts find their place there.
const YARD_ROOM_MM: u64 = 3000;

impl World {
    pub(crate) fn is_yard(&self, entity: EntityId, team: TeamId) -> bool {
        let yard = self.content.find_machine(YARD);
        self.building.get(entity).is_some_and(|b| {
            let kind = matches!(b.shape, Shape::Block { kind: BuildKind::Machine { id }, .. } if Some(id) == yard);
            kind && b.team == team
        })
    }

    fn yard_place(&self, entity: EntityId) -> Option<Pos> {
        match self.building.get(entity)?.shape {
            Shape::Block { pos, .. } => Some(pos),
            Shape::Line { .. } => None,
        }
    }

    /// The nearest stop of this route, if the player can reach its yard.
    fn stop_near(&self, who: Who, stops: &[RouteStop]) -> Result<usize, Refusal> {
        let far = |s: &RouteStop| self.building.distance(&self.content, s.yard, who.pos).unwrap_or(u64::MAX);
        let nearest = stops.iter().enumerate().map(|(i, s)| (far(s), i)).min();
        nearest.filter(|(far, _)| *far <= BUILD_REACH_MM).map(|(_, i)| i).ok_or(Refusal::TooFar {})
    }

    fn way_free(&self, road: &[Pos], ends: [EntityId; 2]) -> bool {
        let far = |yard, p| self.building.distance(&self.content, yard, p).unwrap_or(u64::MAX);
        road_free(road, &*self.map, &self.building, &|p| ends.iter().any(|e| far(*e, p) <= YARD_ROOM_MM))
    }

    pub(crate) fn set_route(&mut self, who: Who, old: Option<EntityId>, stops: &[RouteStop]) -> Result<(), Refusal> {
        for stop in stops {
            let yard = self.building.get(stop.yard).ok_or(Refusal::NoSuchThing {})?;
            if yard.team != who.team {
                return Err(Refusal::NotYours {});
            }
            if !self.is_yard(stop.yard, who.team) {
                return Err(Refusal::NotPossibleHere {});
            }
            if stop.only.is_some_and(|i| self.content.item(i).is_none()) {
                return Err(Refusal::NoSuchThing {});
            }
        }
        self.carts.check_route(old, who.team)?;
        // The points lie on the land, whatever height was sent.
        let mut stops = stops.to_vec();
        for p in stops.iter_mut().flat_map(|s| &mut s.via) {
            if !self.map.inside(p.x, p.z) {
                return Err(Refusal::Blocked {});
            }
            p.y = self.map.height(p.x, p.z);
        }
        let roads = Carts::roads(&stops, &|yard| self.yard_place(yard))?;
        self.stop_near(who, &stops)?;
        let ends = |i: usize| [stops[i].yard, stops[(i + 1) % stops.len()].yard];
        if !roads.iter().enumerate().all(|(i, road)| self.way_free(road, ends(i))) {
            return Err(Refusal::Blocked {});
        }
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

    /// Everything on it and the full cost must fit into the bag.
    pub(crate) fn remove_cart(&mut self, who: Who, id: EntityId) -> Result<(), Refusal> {
        let content = Arc::clone(&self.content);
        let cart = self.carts.check_remove(id, who.team)?;
        if !self.carts.place(cart, self.tick()).within(who.pos, BUILD_REACH_MM) {
            return Err(Refusal::TooFar {});
        }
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
        if !self.is_yard(yard, team) {
            return None;
        }
        let slots = self.content.machine(self.content.find_machine(YARD)?)?.slots;
        Some((slots, self.factory.view(&self.content, yard)?.inside))
    }
    fn take(&mut self, yard: EntityId, s: Stack) -> bool {
        self.trade(SiteChange::Take { entity: yard, item: s.item, amount: s.amount }, yard)
    }
    fn put(&mut self, yard: EntityId, s: Stack) -> bool {
        self.trade(SiteChange::Put { entity: yard, item: s.item, amount: s.amount }, yard)
    }
    fn road_free(&self, road: &[Pos], ends: [EntityId; 2]) -> bool {
        self.way_free(road, ends)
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
