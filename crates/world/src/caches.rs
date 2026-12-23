//! Chests at the places of the big map: ruins, caves, villages and so on (spots of the kind
//! "cache" in the map). Whoever walks up to a full one gets what it holds, and it fills
//! again after a while. It takes no command.

use crate::World;
use ff_api::{Event, PlayerId, Stack};
use ff_base::{Pos, Rng, STEPS_PER_SECOND};
use std::collections::BTreeMap;

/// How near to a chest one has to come, over the ground and in height.
const REACH_MM: u64 = 1600;
const HIGHER_MM: i32 = 1500;

/// The emptied chests, by where they are, with the step at which each is full again.
pub(crate) type Emptied = BTreeMap<(i32, i32, i32), u64>;

impl World {
    /// Whether the chest at this spot is waiting to be filled again.
    pub fn cache_is_empty(&self, at: Pos) -> bool {
        self.emptied.get(&(at.x, at.y, at.z)).is_some_and(|full| *full > self.step)
    }

    /// Once a second.
    pub(crate) fn open_caches(&mut self) {
        if !self.step.is_multiple_of(STEPS_PER_SECOND) {
            return;
        }
        let step = self.step;
        self.emptied.retain(|_, full| *full > step);
        let map = std::sync::Arc::clone(&self.map);
        let spots = &map.blocks().spots;
        if !spots.iter().any(|s| s.kind == "cache") {
            return;
        }
        // Raiders from elsewhere take nothing with them that their own world doesn't know of.
        let there: Vec<(PlayerId, Pos)> = self
            .players
            .all()
            .filter(|(id, p)| p.here && !p.put_away && !self.fights.has_fallen(*id))
            .filter(|(id, _)| !self.hours.raids.visitors().any(|(visitor, ..)| visitor == *id))
            .map(|(id, p)| (id, p.pos))
            .collect();
        for (player, pos) in there {
            for spot in spots.iter().filter(|s| s.kind == "cache") {
                let at = spot.pos;
                let near = Pos::new(at.x, pos.y, at.z).within(pos, REACH_MM) && (pos.y - at.y).abs() <= HIGHER_MM;
                if near && !self.cache_is_empty(at) {
                    self.open_cache(player, at, &spot.place, spot.tier);
                }
            }
        }
    }

    /// The chest stays full when the bag has no room for all of it.
    fn open_cache(&mut self, player: PlayerId, at: Pos, place: &str, tier: u8) {
        let content = std::sync::Arc::clone(&self.content);
        let kind = place.rsplit_once('_').map_or(place, |(kind, _)| kind);
        let goods = content.cache_goods(kind);
        if goods.is_empty() {
            return;
        }
        let refill = u64::from(content.cache_refill_minutes()) * 60 * STEPS_PER_SECOND;
        // Another lot after every filling.
        let mut rng = Rng::new(self.seed, &format!("cache {} {} {} {}", at.x, at.y, at.z, self.step / refill));
        let (item, amount) = goods[rng.below(goods.len() as u64) as usize];
        let amount = amount.saturating_mul(u32::from(tier) + 1) / 2;
        let Some(bag) = self.players.bag_mut(player) else { return };
        if bag.add(&content, &[Stack { item, amount }]).is_err() {
            return;
        }
        self.emptied.insert((at.x, at.y, at.z), self.step + refill);
        self.count(|b| &mut b.gathered, &[(item, amount)]);
        self.tell(player, Event::GotItems { item, amount });
    }
}
