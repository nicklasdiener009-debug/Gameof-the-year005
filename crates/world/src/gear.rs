//! Gear made in the factory. Armour, and weapons that strike harder than the free plain ones, are goods until a player
//! puts one on. From then on it is that player's own piece: it carries the mark of their team, wears out, and goes to
//! whoever strikes its wearer down.
//!
//! What a player is shown to fight with and wear (`Fights::gear`) never has more than their pieces give.
//!
//! The pieces a player has on cross to other worlds with them (`carried.rs`). On an expedition nothing new is made
//! into a piece: what lies in the pocket can be worn, and comes home or is lost like all other goods.

use crate::beasts::is_beast;
use crate::commands::Who;
use crate::guards::is_guard;
use crate::strays::is_stray;
use crate::World;
pub use ff_api::Piece;
use ff_api::{PlayerId, Refusal, OWN_MAKER};
use ff_combat::{armour_item, fine_item, full_wear, mend_cost, Gear, MAKES, PIECE, WEAPONS};
use ff_content::{Content, ItemId};
use ff_players::Bag;

/// So many pieces of one kind a player can own; a fourth stays with whoever wore it.
pub(crate) const MOST_OF_A_KIND: usize = 3;

/// The goods of every kind of piece there is in this content.
pub(crate) fn kinds(content: &Content) -> impl Iterator<Item = ItemId> + '_ {
    let armour = (0..3).flat_map(|part| (1..MAKES.len() as u8).filter_map(move |make| armour_item(part, make)));
    let weapons = (0..WEAPONS.len() as u8).filter_map(fine_item);
    armour.chain(weapons).filter_map(|name| content.find_item(name))
}

/// The most worn one of a kind is in use.
fn in_use(pieces: &[Piece], item: ItemId) -> Option<usize> {
    (0..pieces.len()).filter(|n| pieces[*n].item == item).min_by_key(|n| pieces[*n].left)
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
        self.may_change_gear(who.id)?;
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

    /// Makes the piece of this kind that is in use whole again. It costs a share of what the goods are made of, in
    /// proportion to what is worn off, and no less than one of each.
    pub(crate) fn mend(&mut self, who: Who, item: ItemId) -> Result<(), Refusal> {
        self.may_change_gear(who.id)?;
        // out on an expedition there is no workshop
        if self.expedition.is_some() {
            return Err(Refusal::NotPossibleHere {});
        }
        let n = in_use(self.pieces(who.id), item).ok_or(Refusal::NoSuchThing {})?;
        let cost = mend_cost(&self.content, item, self.pieces(who.id)[n].left).ok_or(Refusal::NotPossibleHere {})?;
        let mut bag = self.players.get(who.id).ok_or(Refusal::NotInGame {})?.bag.clone();
        bag.take(&cost)?;
        self.count(|b| &mut b.used, &cost);
        let full = full_wear(&self.content, item);
        if let Some(pieces) = self.fights.pieces.get_mut(&who.id) {
            pieces[n].left = full;
        }
        self.set_bag(who, bag);
        Ok(())
    }

    /// Whoever is in a fight, lies on the ground, rides or raids can't change.
    fn may_change_gear(&self, id: PlayerId) -> Result<(), Refusal> {
        if self.fights.place(id).is_some() || self.fights.has_fallen(id) {
            return Err(Refusal::Busy {});
        }
        // a rider is in no fight, and could get down again next to a blade
        let rides = self.animals.carries(id);
        if rides || self.hours.raids.visitors().any(|(player, ..)| player == id) {
            return Err(Refusal::NotPossibleHere {});
        }
        Ok(())
    }

    /// The pieces a player has on: those they take to another world. The maker is told as [`OWN_MAKER`] when it is
    /// their own team.
    pub fn worn_pieces(&self, player: PlayerId) -> Vec<Piece> {
        let gear = self.fights.gear(player);
        let armour = (0..3).filter_map(|part| armour_item(part, gear.armour[part]));
        let weapon = if gear.fine { fine_item(gear.weapon) } else { None };
        let on = armour.chain(weapon).filter_map(|name| self.content.find_item(name));
        let pieces = self.pieces(player);
        self.marked_own(player, on.filter_map(|item| in_use(pieces, item).map(|n| pieces[n])))
    }

    fn marked_own(&self, player: PlayerId, pieces: impl Iterator<Item = Piece>) -> Vec<Piece> {
        let team = self.players.get(player).map(|p| p.team);
        pieces.map(|p| if Some(p.maker) == team { Piece { maker: OWN_MAKER, ..p } } else { p }).collect()
    }

    /// Takes every piece of a player out of this world, to go home with them.
    pub(crate) fn pack_pieces(&mut self, player: PlayerId) -> Vec<Piece> {
        let pieces = self.fights.pieces.remove(&player).unwrap_or_default();
        self.marked_own(player, pieces.into_iter())
    }

    /// Takes away one piece for each of `took`, as far as they are there.
    pub(crate) fn drop_pieces(&mut self, player: PlayerId, took: &[Piece]) {
        let Some(team) = self.players.get(player).map(|p| p.team) else { return };
        let Some(pieces) = self.fights.pieces.get_mut(&player) else { return };
        for t in took {
            let maker = if t.maker == OWN_MAKER { team } else { t.maker };
            if let Some(n) = pieces.iter().position(|p| *p == Piece { maker, ..*t }) {
                pieces.remove(n);
            }
        }
        if pieces.is_empty() {
            self.fights.pieces.remove(&player);
        }
    }

    /// Gives a player pieces that have crossed from another world. Of one kind the best three stay. The kinds in `on`
    /// they have on at once, as far as they are there.
    pub(crate) fn unpack_pieces(&mut self, player: PlayerId, new: &[Piece], on: &[Piece]) {
        let Some(team) = self.players.get(player).map(|p| p.team) else { return };
        let kinds: Vec<ItemId> = kinds(&self.content).collect();
        for &p in new.iter().filter(|p| kinds.contains(&p.item) && p.left > 0) {
            let maker = if p.maker == OWN_MAKER { team } else { p.maker };
            let left = p.left.min(full_wear(&self.content, p.item));
            let pieces = self.fights.pieces.entry(player).or_default();
            pieces.push(Piece { maker, left, ..p });
            let same = || pieces.iter().enumerate().filter(|(_, q)| q.item == p.item);
            if same().count() > MOST_OF_A_KIND {
                let worst = same().min_by_key(|(_, q)| q.left).map(|(n, _)| n).expect("counted");
                pieces.remove(worst);
            }
        }
        if !on.is_empty() {
            let mut gear = self.fights.gear(player);
            let has = |name: Option<&str>| {
                let item = name.and_then(|n| self.content.find_item(n));
                on.iter().any(|p| Some(p.item) == item)
            };
            for part in 0..3 {
                if let Some(make) = (1..MAKES.len() as u8).find(|&m| has(armour_item(part, m))) {
                    gear.armour[part] = make;
                }
            }
            if let Some(weapon) = (0..WEAPONS.len() as u8).find(|&w| has(fine_item(w))) {
                (gear.weapon, gear.fine) = (weapon, true);
            }
            self.set_gear(player, gear);
        }
        self.take_off_missing(player);
    }

    /// With `make`, what is missing is made from the bag, and armour that can't be had refuses the whole wish. Without,
    /// it is left off.
    fn fitted(&self, id: PlayerId, mut gear: Gear, make: bool) -> Result<Fitted, Refusal> {
        let player = self.players.get(id).ok_or(Refusal::NotInGame {})?;
        let (mut bag, mut new) = (player.bag.clone(), vec![]);
        let away = self.expedition.is_some();
        let team = player.team;
        let mut have = |item: ItemId| {
            if self.pieces(id).iter().any(|p| p.item == item) {
                return true;
            }
            if away {
                return bag.count(item) > 0;
            }
            if !make || bag.take(&vec![(item, 1)]).is_err() {
                return false;
            }
            new.push(Piece { item, maker: team, left: full_wear(&self.content, item) });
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
        let Some(n) = in_use(pieces, item) else { return };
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
        if is_stray(who) {
            return self.stray_leaves(by);
        }
        // A guard owns nothing, nor does a beast. What a visitor from another world took would be nobody's once they are home.
        if by == who || is_guard(by) || is_beast(by) || self.is_guest(by) {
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
            let Some(n) = in_use(pieces, item) else { continue };
            let piece = pieces.remove(n);
            if pieces.is_empty() {
                self.fights.pieces.remove(&who);
            }
            self.fights.pieces.entry(by).or_default().push(piece);
        }
        self.take_off_missing(who);
    }
}
