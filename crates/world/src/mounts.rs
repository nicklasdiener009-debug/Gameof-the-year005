//! Horses, skiffs and hand carts, and riding along on carts: getting on, loading and riding.
//! As in `commands.rs`, everything is checked before anything changes.

use crate::commands::{Who, BUILD_REACH_MM, HAND_REACH_MM};
use crate::{stacks, World};
use ff_animals::way::{free_near, Land, Ways};
use ff_animals::{Luggage, Mount, Outcome, Reins, BOARD_MM, DECK_MM, SEAT_MM};
use ff_api::{Audience, Box3, EntityId, Event, PlayerId, Refusal, Solids, Stack};
use ff_base::Pos;
use ff_content::{Amounts, TransportId};
use std::collections::BTreeMap;
use std::sync::Arc;

/// Around a yard, free ground to get off on is found within this.
const OFF_MM: i32 = 30_000;

/// Solids with room for a whole player below them: those who find ways duck lower.
struct Headroom<S>(S);

impl<S: Solids> Solids for Headroom<S> {
    fn solids(&self, area: &Box3, each: &mut dyn FnMut(&Box3)) {
        self.0.solids(area, &mut |b| {
            let low = Pos { y: b.low.y.saturating_sub(500), ..b.low };
            each(&Box3 { low, ..*b });
        });
    }
}

impl World {
    pub(crate) fn place_mount(&mut self, who: Who, kind: TransportId, pos: Pos, turn: u8) -> Result<(), Refusal> {
        let content = Arc::clone(&self.content);
        let cost = &content.transport(kind).ok_or(Refusal::NoSuchThing {})?.build_cost;
        if turn > 3 {
            return Err(Refusal::Invalid {});
        }
        if ff_animals::body(pos).distance(who.pos) > BUILD_REACH_MM {
            return Err(Refusal::TooFar {});
        }
        if !self.progress.team(who.team).is_some_and(|t| t.may_build_transport(kind)) {
            return Err(Refusal::NotUnlocked {});
        }
        let limits = self.animals.limits(&content, kind);
        let pos = ff_animals::put_down(&content, &limits, kind, pos, &*self.map).ok_or(Refusal::NotPossibleHere {})?;
        self.animals.check_add(&content, kind, who.team, pos, &*self.map, &(&*self.map, &self.building))?;
        if !ff_animals::free_way(who.pos, pos, &(&*self.map, &self.building)) {
            return Err(Refusal::Blocked {}); // not over a wall
        }
        let (entity, next) = self.new_entity()?;
        let bag = self.bag_with(who, |bag| bag.take(cost))?;

        self.set_bag(who, bag);
        self.count(|b| &mut b.spent, cost);
        self.next_entity = next;
        self.animals.add(&content, entity, kind, who.team, pos, u16::from(turn) << 14);
        self.mark_vehicle(who.id, entity);
        let site = self.map.site_at(pos.x, pos.z);
        self.events.push((Audience::Place { pos }, Event::Placed { entity, site, by: who.id }));
        Ok(())
    }

    /// Everything in it and the full cost must fit into the bag.
    pub(crate) fn remove_mount(&mut self, who: Who, entity: EntityId) -> Result<(), Refusal> {
        let (cost, mut back) = self.mount_back(who, entity)?;
        back.extend(stacks(&cost));
        let bag = self.bag_with(who, |bag| bag.add(&self.content, &back))?;

        self.set_bag(who, bag);
        self.count(|b| &mut b.refunded, &cost);
        self.give_mount_back(who, entity);
        self.got(who, &back);
        Ok(())
    }

    /// What was paid for it and what is in it, if this player may give it back.
    pub(crate) fn mount_back(&self, who: Who, entity: EntityId) -> Result<(Amounts, Vec<Stack>), Refusal> {
        let mount = self.animals.check_remove(&self.content, entity, who.team)?;
        if ff_animals::body(mount.pos).distance(who.pos) > BUILD_REACH_MM {
            return Err(Refusal::TooFar {});
        }
        let cost = self.content.transport(mount.kind).map_or(Amounts::new(), |t| t.build_cost.clone());
        Ok((cost, inside(mount).collect()))
    }

    /// Everything about it has been checked, and the goods are somewhere else already.
    pub(crate) fn give_mount_back(&mut self, who: Who, entity: EntityId) {
        let Some(pos) = self.animals.remove(entity).map(|m| m.pos) else { return };
        self.guilds.roomy.remove(&entity);
        let site = self.map.site_at(pos.x, pos.z);
        self.events.push((Audience::Place { pos }, Event::Removed { entity, site, by: who.id }));
    }

    /// Its luggage, for somebody who may open it and stands close enough.
    fn luggage(&self, who: Who, entity: EntityId) -> Result<Luggage, Refusal> {
        self.animals.may_open(entity, who.team)?;
        let mount = self.animals.get(entity).ok_or(Refusal::NoSuchThing {})?;
        if ff_animals::body(mount.pos).distance(who.pos) > HAND_REACH_MM {
            return Err(Refusal::TooFar {});
        }
        Ok(mount.luggage.clone())
    }

    pub(crate) fn unload(&mut self, who: Who, entity: EntityId, stack: Stack) -> Result<(), Refusal> {
        let mut luggage = self.luggage(who, entity)?;
        if stack.amount == 0 {
            return Err(Refusal::Invalid {});
        }
        luggage.take(&vec![(stack.item, stack.amount)])?;
        let bag = self.bag_with(who, |bag| bag.add(&self.content, &[stack]))?;

        self.set_bag(who, bag);
        self.animals.set_luggage(entity, luggage);
        self.got(who, &[stack]);
        Ok(())
    }

    pub(crate) fn load(&mut self, who: Who, entity: EntityId, stack: Stack) -> Result<(), Refusal> {
        let mut luggage = self.luggage(who, entity)?;
        if stack.amount == 0 {
            return Err(Refusal::Invalid {});
        }
        let items = vec![(stack.item, stack.amount)];
        luggage.put(&self.content, &items)?;
        let bag = self.bag_with(who, |bag| bag.take(&items))?;

        self.set_bag(who, bag);
        self.animals.set_luggage(entity, luggage);
        Ok(())
    }

    /// A seat on a cart, wagon or barge of the own team. Not where it trades with others: no
    /// caravan carries anybody through their gates.
    fn board(&mut self, who: Who, entity: EntityId) -> Result<(), Refusal> {
        let cart = self.carts.get(entity).ok_or(Refusal::NoSuchThing {})?;
        let route = self.carts.route(cart.route).ok_or(Refusal::NoSuchThing {})?;
        if route.team != who.team {
            return Err(Refusal::NotYours {});
        }
        if route.stops.iter().any(|s| !self.is_yard(s.yard, who.team)) {
            return Err(Refusal::NotPossibleHere {});
        }
        self.cart_near(who, cart, BOARD_MM)?;
        self.animals.board(who.id, entity)
    }

    /// Where a seat on this cart is now.
    fn seat(&self, entity: EntityId, seat: usize) -> Option<Pos> {
        let cart = self.carts.get(entity)?;
        let (at, way) = (self.cart_on_the_way(cart), self.carts.heads(cart, self.tick()));
        let long = i64::from(way.x.abs().max(way.z.abs())).max(1);
        let back = |v: i32| (i64::from(v) * i64::from(SEAT_MM) * seat as i64 / long) as i32;
        Some(at.plus(Pos::new(-back(way.x), DECK_MM, -back(way.z))))
    }

    /// Onto free ground beside the cart, or beside the yard that it stands in.
    fn get_off(&mut self, player: PlayerId) {
        let Some(pos) = self.players.get(player).map(|p| p.pos) else { return };
        if self.animals.leave(player).is_none() {
            return;
        }
        let solids = Headroom((&*self.map, &self.building));
        let land = Land { ground: &*self.map, solids: &solids };
        let (x, z) = free_near(land, (pos.x, pos.z), OFF_MM).unwrap_or((pos.x, pos.z));
        self.players.carry_to(player, self.map.land().on_ground(x, z));
        self.stand_free(player);
    }

    pub(crate) fn call_horse(&mut self, who: Who) -> Result<(), Refusal> {
        if self.animals.carries(who.id) {
            return Err(Refusal::Busy {});
        }
        let reach = self.number("horse_call_mm", ff_animals::CALL_MM);
        let solids = (&*self.map, &self.building);
        let land = Land { ground: &*self.map, solids: &solids };
        let to = (who.pos.x, who.pos.z);
        // Where no way around is found it goes straight on, as far as it gets.
        let way = |from: Pos| Ways::default().find(land, (from.x, from.z), to).unwrap_or_else(|| vec![to]);
        self.animals.call(&self.content, who.team, who.pos, reach, &way).map(|_| ())
    }

    pub(crate) fn mount(&mut self, who: Who, entity: EntityId) -> Result<(), Refusal> {
        if self.carts.get(entity).is_some() {
            return self.board(who, entity);
        }
        let here = |p: PlayerId| self.players.get(p).is_some_and(|p| p.here);
        let before = self.animals.mount(
            entity,
            (who.id, who.team, who.pos),
            &here,
            &*self.map,
            &(&*self.map, &self.building),
        )?;
        if let Some((player, pos)) = before {
            self.players.carry_to(player, pos);
        }
        if let Some(mount) = self.animals.get(entity) {
            self.players.carry_to(who.id, mount.pos);
        }
        self.hours.raids.stop_pulling(who.id); // that takes both hands
        Ok(())
    }

    pub(crate) fn dismount(&mut self, who: Who) -> Result<(), Refusal> {
        if self.animals.aboard().any(|(player, ..)| player == who.id) {
            self.get_off(who.id);
            return Ok(());
        }
        let pos = self.animals.dismount(who.id, &*self.map, &(&*self.map, &self.building))?;
        self.players.carry_to(who.id, pos);
        Ok(())
    }

    /// One step of all horses, skiffs and hand carts. Gives who is on one, and where; also those
    /// who ride along on a cart.
    pub(crate) fn ride(&mut self) -> BTreeMap<PlayerId, Pos> {
        let pcts: BTreeMap<PlayerId, u32> = self.folk.keys().map(|p| (*p, self.knack(*p).ride_pct)).collect();
        let reins = |player: PlayerId| {
            let i = self.players.get(player).filter(|p| p.here)?.input;
            let pct = pcts.get(&player).copied().unwrap_or(100);
            Some(Reins { right: i.right, forward: i.forward, turn: i.turn, sprint: i.sprint, pct })
        };
        let outcomes = self.animals.step(&self.content, self.step, &reins, &*self.map, &(&*self.map, &self.building));
        for outcome in outcomes {
            let (entity, event) = match outcome {
                Outcome::Down { entity, rider } => {
                    if let Some((player, pos)) = rider {
                        self.players.carry_to(player, pos);
                    }
                    (entity, Event::HorseDown { entity, thrown: rider.map(|(player, _)| player) })
                }
                Outcome::Up { entity } => (entity, Event::HorseUp { entity }),
            };
            if let Some(mount) = self.animals.get(entity) {
                self.events.push((Audience::Place { pos: mount.pos }, event));
            }
        }
        let mut carried: BTreeMap<_, _> = self.animals.all().filter_map(|(_, m)| Some((m.rider?, m.pos))).collect();
        let aboard: Vec<_> = self.animals.aboard().collect();
        for (player, cart, seat) in aboard {
            // Whoever is gone gets off, and so does everybody when the cart is given back.
            match self.seat(cart, seat).filter(|_| self.players.get(player).is_some_and(|p| p.here)) {
                Some(pos) => _ = carried.insert(player, pos),
                None => self.get_off(player),
            }
        }
        carried
    }
}

fn inside(mount: &Mount) -> impl Iterator<Item = Stack> + '_ {
    mount.luggage.items().map(|(item, amount)| Stack { item, amount })
}
