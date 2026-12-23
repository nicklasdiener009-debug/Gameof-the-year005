//! Static walls and spot positions belong to the pack. Only remaining loot is mutable.
use crate::{commands::HAND_REACH_MM, World};
use ff_api::{Box3, EntityId, Event, PlayerId, Refusal, Solids, Stack};
use ff_base::Pos;
use ff_terrain::Spot;
use std::collections::BTreeMap;

pub(crate) type Chests = BTreeMap<EntityId, Stack>;

impl World {
    pub(crate) fn stock_chests(&self) -> Result<Chests, Refusal> {
        let mut chests = Chests::new();
        let spots = &self.map.blocks().spots;
        if !spots.iter().any(|s| s.kind == "chest") {
            return Ok(chests);
        }
        // This slice visits the abbey at the starting stage. Cycle through each
        // tier's choices in pack order, keeping the resolved stacks in the save.
        let stage = self.content.stages.iter().min_by_key(|s| s.order).ok_or(Refusal::Invalid {})?;
        let tiers = self.content.expedition_loot(&stage.id).ok_or(Refusal::Invalid {})?;
        let mut next = BTreeMap::new();
        for (index, spot) in spots.iter().enumerate().filter(|(_, s)| s.kind == "chest") {
            let choices = tiers.get(&spot.tier).ok_or(Refusal::Invalid {})?;
            let n = next.entry(spot.tier).or_insert(0);
            let (item, amount) = choices[*n % choices.len()];
            *n += 1;
            chests.insert(EntityId(index as u32 + 1), Stack { item, amount });
        }
        Ok(chests)
    }

    pub fn chests(&self) -> impl Iterator<Item = (EntityId, &Spot, Stack)> {
        self.expedition
            .iter()
            .flat_map(|e| &e.chests)
            .map(|(id, stack)| (*id, &self.map.blocks().spots[id.0 as usize - 1], *stack))
    }

    pub fn guard_spots(&self) -> impl Iterator<Item = &Spot> {
        self.map.blocks().spots.iter().filter(|s| self.expedition.is_some() && s.kind == "guard")
    }

    pub(crate) fn take_chest(
        &mut self,
        player: PlayerId,
        pos: Pos,
        entity: EntityId,
        stack: Stack,
    ) -> Result<(), Refusal> {
        let e = self.expedition.as_mut().ok_or(Refusal::NotPossibleHere {})?;
        let goods = e.chests.get(&entity).ok_or(Refusal::NoSuchThing {})?;
        if goods.item != stack.item || stack.amount == 0 || stack.amount > goods.amount {
            return Err(Refusal::NotEnoughItems {});
        }
        let at = self.map.blocks().spots[entity.0 as usize - 1].pos;
        self.reaches(pos, at)?;
        self.players.bag_mut(player).expect("present").add(&self.content, &[stack])?;
        let e = self.expedition.as_mut().ok_or(Refusal::NotPossibleHere {})?;
        let goods = e.chests.get_mut(&entity).ok_or(Refusal::NoSuchThing {})?;
        goods.amount -= stack.amount;
        if goods.amount == 0 {
            e.chests.remove(&entity);
        }
        self.tell(player, Event::GotItems { item: stack.item, amount: stack.amount });
        Ok(())
    }

    /// Can a hand get from where somebody stands to a thing there?
    pub(crate) fn reaches(&self, pos: Pos, at: Pos) -> Result<(), Refusal> {
        if at.distance(pos) > HAND_REACH_MM {
            return Err(Refusal::TooFar {});
        }
        // Keep the whole reach clear of walls, including those between adjacent rooms.
        let reach = Box3 {
            low: Pos::new(pos.x.min(at.x), pos.y.min(at.y) + 1, pos.z.min(at.z)),
            high: Pos::new(
                pos.x.max(at.x) + 1,
                pos.y.max(at.y) + ff_players::body(pos).high.y - pos.y,
                pos.z.max(at.z) + 1,
            ),
        };
        let mut blocked = false;
        self.map.solids(&reach, &mut |b| blocked |= reach.overlaps(b));
        if blocked {
            return Err(Refusal::Blocked {});
        }
        Ok(())
    }
}
