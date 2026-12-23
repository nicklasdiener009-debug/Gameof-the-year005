//! Gear made in the factory. Armour, and weapons that strike harder than the free plain ones, are goods until a player
//! puts one on. From then on it is that player's own piece: it carries the mark of their team, wears out, and goes to
//! whoever strikes its wearer down.
//!
//! What a player is shown to fight with and wear (`Fights::gear`) never has more than their pieces give.
//!
//! On an expedition nobody has pieces: the goods are only carried, and what lies in the pocket can be worn. So they
//! come home or are lost like all other goods.

use crate::commands::Who;
use crate::guards::is_guard;
use crate::World;
use ff_api::{PlayerId, Refusal, TeamId};
use ff_base::wire_struct;
use ff_combat::{armour_item, fine_item, Gear, MAKES, PIECE, WEAPONS};
use ff_content::{Content, ItemId};
use ff_players::Bag;

/// So many pieces of one kind a player can own; a fourth stays with whoever wore it.
pub(crate) const MOST_OF_A_KIND: usize = 3;

wire_struct! {
    /// One piece that a player owns.
    #[derive(Copy)]
    pub struct Piece {
        /// The goods it was made from.
        pub item: ItemId,
        /// Whose maker's mark it carries: the team of whoever first put it on.
        pub maker: TeamId,
        /// The blows it can still take or give.
        pub left: u16,
    }
}

/// The goods of every kind of piece there is in this content.
pub(crate) fn kinds(content: &Content) -> impl Iterator<Item = ItemId> + '_ {
    let armour = (0..3).flat_map(|part| (1..MAKES.len() as u8).filter_map(move |make| armour_item(part, make)));
    let weapons = (0..WEAPONS.len() as u8).filter_map(fine_item);
    armour.chain(weapons).filter_map(|name| content.find_item(name))
}

/// What a choice comes to: what is really worn, and what making the missing pieces costs.
struct Fitted {
    gear: Gear,
    bag: Bag,
    new: Vec<Piece>,
}

impl World {
    /// The pieces a player owns.
    pub fn pieces(&self, player: PlayerId) -> &[Piece] {
        self.fights.pieces.get(&player).map_or(&[], Vec::as_slice)
    }

    /// Whoever is in a fight, lies on the ground or raids can't change: nobody puts on plate in front of a blade. What
    /// is chosen and not owned yet is made of goods from the bag.
    pub(crate) fn equip(&mut self, who: Who, bytes: [u8; 4]) -> Result<(), Refusal> {
        let mut gear = Gear::from_bytes(bytes).ok_or(Refusal::NotPossibleHere {})?;
        if self.fights.place(who.id).is_some() || self.fights.has_fallen(who.id) {
            return Err(Refusal::Busy {});
        }
        // a rider is in no fight, and could get down again next to a blade
        let rides = self.animals.all().any(|(_, m)| m.rider == Some(who.id));
        if rides || self.hours.raids.visitors().any(|(player, ..)| player == who.id) {
            return Err(Refusal::NotPossibleHere {});
        }
        // whether it is a fine one is not a wish
        gear.fine = false;
        // A raider from another world chooses among the plain weapons: a piece made here would
        // be lost on the way home.
        let fitted = self.fitted(who.id, gear, !self.is_guest(who.id))?;
        for piece in fitted.new {
            self.count(|b| &mut b.used, &[(piece.item, 1)]);
            self.fights.pieces.entry(who.id).or_default().push(piece);
        }
        self.set_bag(who, fitted.bag);
        self.set_gear(who.id, fitted.gear);
        Ok(())
    }

    /// With `make`, what is missing is made from the bag, and armour that can't be had refuses the whole wish. Without,
    /// it is left off.
    fn fitted(&self, id: PlayerId, mut gear: Gear, make: bool) -> Result<Fitted, Refusal> {
        let player = self.players.get(id).ok_or(Refusal::NotInGame {})?;
        let (mut bag, mut new) = (player.bag.clone(), vec![]);
        let away = self.expedition.is_some();
        let team = player.team;
        let mut have = |item: ItemId| {
            if away {
                return bag.count(item) > 0;
            }
            if self.pieces(id).iter().any(|p| p.item == item) {
                return true;
            }
            if !make || bag.take(&vec![(item, 1)]).is_err() {
                return false;
            }
            let fine = self.content.item(item).is_some_and(|i| i.id.starts_with("fine_"));
            let wear = if fine { ("gear_wear_weapon", 60) } else { ("gear_wear_armour", 30) };
            let left = self.number(wear.0, wear.1).clamp(1, u16::MAX.into()) as u16;
            new.push(Piece { item, maker: team, left });
            true
        };
        for part in 0..3 {
            // content from before there was such a good asks for none
            let item = armour_item(part, gear.armour[part]).and_then(|name| self.content.find_item(name));
            if item.is_some_and(|item| !have(item)) {
                if make {
                    return Err(Refusal::NotEnoughItems {});
                }
                gear.armour[part] = 0;
            }
        }
        let fine = fine_item(gear.weapon).and_then(|name| self.content.find_item(name));
        gear.fine = fine.is_some_and(&mut have);
        Ok(Fitted { gear, bag, new })
    }

    /// Takes off what is no longer there.
    pub(crate) fn take_off_missing(&mut self, id: PlayerId) {
        let gear = self.fights.gear(id);
        if let Ok(fitted) = self.fitted(id, gear, false) {
            self.set_gear(id, fitted.gear);
        }
    }

    fn set_gear(&mut self, id: PlayerId, gear: Gear) {
        if gear == Gear::default() {
            self.fights.gear.remove(&id);
        } else {
            self.fights.gear.insert(id, gear);
        }
        if let Some((g, i)) = self.fights.place(id) {
            self.fights.groups[g].fight.arm(i, gear);
        }
    }

    /// A blow or arrow of `by` has taken life from `who` on this part. The armour there and the fine weapon of `by` are
    /// a blow older. `weapon` is what struck, if it can wear out.
    pub(crate) fn worn(&mut self, by: PlayerId, who: PlayerId, part: usize, weapon: Option<u8>) {
        let worn = self.fights.gear(who);
        let piece = PIECE.get(part).and_then(|&p| armour_item(p, worn.armour[p]));
        self.wear(who, piece);
        let held = self.fights.gear(by);
        self.wear(by, weapon.filter(|w| held.fine && *w == held.weapon).and_then(fine_item));
    }

    fn wear(&mut self, id: PlayerId, item: Option<&str>) {
        let Some(item) = item.and_then(|name| self.content.find_item(name)) else { return };
        let Some(pieces) = self.fights.pieces.get_mut(&id) else { return };
        // the most worn one is in use
        let Some(n) = (0..pieces.len()).filter(|n| pieces[*n].item == item).min_by_key(|n| pieces[*n].left) else {
            return;
        };
        pieces[n].left -= 1;
        if pieces[n].left == 0 {
            pieces.remove(n);
            if pieces.is_empty() {
                self.fights.pieces.remove(&id);
            }
            self.take_off_missing(id);
        }
    }

    /// Whoever strikes somebody down takes the pieces they had on.
    pub(crate) fn looted(&mut self, by: PlayerId, who: PlayerId) {
        // a guard owns nothing, and what a guest wears on would be lost on the way home
        if by == who || is_guard(by) || self.is_guest(by) {
            return;
        }
        let gear = self.fights.gear(who);
        let armour = (0..3).filter_map(|part| armour_item(part, gear.armour[part]));
        let weapon = if gear.fine { fine_item(gear.weapon) } else { None };
        let on: Vec<ItemId> = armour.chain(weapon).filter_map(|name| self.content.find_item(name)).collect();
        for item in on {
            if self.pieces(by).iter().filter(|p| p.item == item).count() >= MOST_OF_A_KIND {
                continue;
            }
            let Some(pieces) = self.fights.pieces.get_mut(&who) else { break };
            let Some(n) = (0..pieces.len()).filter(|n| pieces[*n].item == item).min_by_key(|n| pieces[*n].left) else {
                continue;
            };
            let piece = pieces.remove(n);
            if pieces.is_empty() {
                self.fights.pieces.remove(&who);
            }
            self.fights.pieces.entry(by).or_default().push(piece);
        }
        self.take_off_missing(who);
    }
}
