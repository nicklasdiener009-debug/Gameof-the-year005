//! Horses and hand carts: getting them, loading them, riding them. As in `commands.rs`,
//! everything is checked before anything changes.

use crate::commands::{Who, BUILD_REACH_MM, HAND_REACH_MM};
use crate::{stacks, World};
use ff_animals::{Luggage, Mount, Outcome, Reins};
use ff_api::{Audience, EntityId, Event, PlayerId, Refusal, Stack};
use ff_base::Pos;
use ff_content::{Amounts, TransportId};
use std::collections::BTreeMap;
use std::sync::Arc;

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

    pub(crate) fn mount(&mut self, who: Who, entity: EntityId) -> Result<(), Refusal> {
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
        let pos = self.animals.dismount(who.id, &*self.map, &(&*self.map, &self.building))?;
        self.players.carry_to(who.id, pos);
        Ok(())
    }

    /// One step of all horses and hand carts. Gives who is on one, and where.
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
        self.animals.all().filter_map(|(_, m)| Some((m.rider?, m.pos))).collect()
    }
}

fn inside(mount: &Mount) -> impl Iterator<Item = Stack> + '_ {
    mount.luggage.items().map(|(item, amount)| Stack { item, amount })
}
