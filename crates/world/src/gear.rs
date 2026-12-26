//! Gear made in the factory. Armour, and weapons that strike harder than the free plain ones, are goods until a player
//! puts one on. From then on it is that player's own piece: it carries the mark of their team, wears out, and goes to
//! whoever strikes its wearer down.
//!
//! In a world where weapons are made (`Rules::weapons_are_made`) only bare hands are free. Everybody can put a weapon
//! together by hand from a head, a grip and a fitting of their choice (`forge`); one from the factory is of steel.
//!
//! What a player is shown to fight with and wear (`Fights::gear`) never has more than their pieces give.
//!
//! The pieces a player has on cross to other worlds with them (`carried.rs`). On an expedition nothing new is made
//! into a piece: what lies in the pocket can be worn, and comes home or is lost like all other goods.

use crate::commands::Who;
use crate::guards::is_guard;
use crate::World;
pub use ff_api::Piece;
use ff_api::{PlayerId, Refusal, OWN_MAKER};
use ff_combat::{
    armour_item, fine_item, forge_cost, full_wear, mend_cost, weapon_of, Gear, Parts, FISTS, MAKES, PIECE, WEAPONS,
};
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

/// The most worn one of those that are alike is in use.
fn in_use(pieces: &[Piece], item: ItemId, parts: u8) -> Option<usize> {
    let alike = |n: &usize| (pieces[*n].item, pieces[*n].parts) == (item, parts);
    (0..pieces.len()).filter(alike).min_by_key(|n| pieces[*n].left)
}

/// Is this put together from parts that there are?
pub(crate) fn has_parts(content: &Content, p: &Piece) -> bool {
    Parts::from_packed(p.parts).is_some() && (p.parts == 0 || weapon_of(content, p.item).is_some())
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
        if !gear.fine {
            // whichever there is of this kind, the most worn first
            let item = fine_item(gear.weapon).and_then(|name| self.content.find_item(name));
            let own = self.pieces(who.id).iter().filter(|p| Some(p.item) == item).min_by_key(|p| p.left);
            gear.parts = own.and_then(|p| Parts::from_packed(p.parts)).unwrap_or_default();
        }
        // A raider from another world chooses among the plain weapons: a piece made here would
        // be lost on the way home.
        let fitted = self.fitted(who.id, gear, !self.is_guest(who.id))?;
        for piece in fitted.new {
            self.count(|b| &mut b.used, &[(piece.item, 1)]);
            self.fights.pieces.entry(who.id).or_default().push(piece);
            self.leave_the_best(who.id, piece.item, true);
        }
        self.set_bag(who, fitted.bag);
        self.set_gear(who.id, fitted.gear);
        Ok(())
    }

    /// Makes a weapon from goods in the bag, and it is in use at once.
    pub(crate) fn forge(&mut self, who: Who, weapon: u8, packed: u8) -> Result<(), Refusal> {
        self.may_change_gear(who.id)?;
        if self.expedition.is_some() || self.is_guest(who.id) {
            return Err(Refusal::NotPossibleHere {});
        }
        let parts = Parts::from_packed(packed).ok_or(Refusal::NotPossibleHere {})?;
        let item = fine_item(weapon).and_then(|name| self.content.find_item(name));
        let cost = forge_cost(&self.content, weapon, parts).ok_or(Refusal::NotPossibleHere {})?;
        let item = item.ok_or(Refusal::NotPossibleHere {})?;
        let player = self.players.get(who.id).ok_or(Refusal::NotInGame {})?;
        let (mut bag, maker) = (player.bag.clone(), player.team);
        bag.take(&cost)?;
        self.count(|b| &mut b.used, &cost);
        self.set_bag(who, bag);
        let left = full_wear(&self.content, item, parts);
        self.fights.pieces.entry(who.id).or_default().push(Piece { item, maker, left, parts: packed });
        self.leave_the_best(who.id, item, true);
        let gear = Gear { weapon, fine: true, parts, ..self.fights.gear(who.id) };
        self.set_gear(who.id, gear);
        Ok(())
    }

    /// Of one kind nobody keeps more than three: the most worn go, but not one that was `just_made`.
    fn leave_the_best(&mut self, id: PlayerId, item: ItemId, just_made: bool) {
        let Some(pieces) = self.fights.pieces.get_mut(&id) else { return };
        while pieces.iter().filter(|q| q.item == item).count() > MOST_OF_A_KIND {
            let old = pieces.len() - usize::from(just_made);
            let worst = (0..old).filter(|n| pieces[*n].item == item).min_by_key(|n| pieces[*n].left);
            let Some(worst) = worst else { return };
            pieces.remove(worst);
        }
    }

    /// Makes the piece of this kind that is in use whole again. It costs a share of what the goods are made of, in
    /// proportion to what is worn off, and no less than one of each.
    pub(crate) fn mend(&mut self, who: Who, item: ItemId) -> Result<(), Refusal> {
        self.may_change_gear(who.id)?;
        // out on an expedition there is no workshop
        if self.expedition.is_some() {
            return Err(Refusal::NotPossibleHere {});
        }
        let pieces = self.pieces(who.id);
        // the weapon in the hand, else the most worn of its kind
        let gear = self.fights.gear(who.id);
        let held = weapon_of(&self.content, item) == Some(gear.weapon) && gear.fine;
        let held = if held { in_use(pieces, item, gear.parts.packed()) } else { None };
        let worst = (0..pieces.len()).filter(|n| pieces[*n].item == item).min_by_key(|n| pieces[*n].left);
        let n = held.or(worst).ok_or(Refusal::NoSuchThing {})?;
        let parts = Parts::from_packed(pieces[n].parts).unwrap_or_default();
        let cost = mend_cost(&self.content, item, parts, pieces[n].left).ok_or(Refusal::NotPossibleHere {})?;
        let mut bag = self.players.get(who.id).ok_or(Refusal::NotInGame {})?.bag.clone();
        bag.take(&cost)?;
        self.count(|b| &mut b.used, &cost);
        let full = full_wear(&self.content, item, parts);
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
        let pieces = self.pieces(player);
        let on = self.has_on(player).into_iter();
        self.marked_own(player, on.filter_map(|(item, parts)| in_use(pieces, item, parts).map(|n| pieces[n])))
    }

    /// The kinds and parts of all that a player is shown with and that has to be a piece.
    fn has_on(&self, player: PlayerId) -> Vec<(ItemId, u8)> {
        let gear = self.fights.gear(player);
        let armour = (0..3).filter_map(|part| Some((armour_item(part, gear.armour[part])?, 0)));
        let weapon = if gear.fine { fine_item(gear.weapon).map(|w| (w, gear.parts.packed())) } else { None };
        armour.chain(weapon).filter_map(|(name, parts)| Some((self.content.find_item(name)?, parts))).collect()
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
        for &p in new {
            if !kinds.contains(&p.item) || p.left == 0 || !has_parts(&self.content, &p) {
                continue;
            }
            let maker = if p.maker == OWN_MAKER { team } else { p.maker };
            let parts = Parts::from_packed(p.parts).unwrap_or_default();
            let left = p.left.min(full_wear(&self.content, p.item, parts));
            self.fights.pieces.entry(player).or_default().push(Piece { maker, left, ..p });
            self.leave_the_best(player, p.item, false);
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
            let weapon =
                on.iter().find_map(|p| Some((weapon_of(&self.content, p.item)?, Parts::from_packed(p.parts)?)));
            if let Some((weapon, parts)) = weapon {
                (gear.weapon, gear.fine, gear.parts) = (weapon, true, parts);
            }
            self.set_gear(player, gear);
        }
        self.take_off_missing(player);
    }

    /// With `make`, what is missing is made from the bag, and armour that can't be had refuses the whole wish. Without,
    /// it is left off. The same holds for a weapon where weapons are made; elsewhere it is the plain one then.
    fn fitted(&self, id: PlayerId, mut gear: Gear, make: bool) -> Result<Fitted, Refusal> {
        let player = self.players.get(id).ok_or(Refusal::NotInGame {})?;
        let (mut bag, mut new) = (player.bag.clone(), vec![]);
        let away = self.expedition.is_some();
        let team = player.team;
        let mut have = |item: ItemId, parts: u8| {
            if in_use(self.pieces(id), item, parts).is_some() {
                return true;
            }
            // goods are always as the factory makes them
            if parts != 0 {
                return false;
            }
            if away {
                return bag.count(item) > 0;
            }
            if !make || bag.take(&vec![(item, 1)]).is_err() {
                return false;
            }
            new.push(Piece { item, maker: team, left: full_wear(&self.content, item, Parts::default()), parts: 0 });
            true
        };
        for part in 0..3 {
            // content from before there was such a good asks for none
            let item = armour_item(part, gear.armour[part]).and_then(|name| self.content.find_item(name));
            if item.is_some_and(|item| !have(item, 0)) {
                if make {
                    return Err(Refusal::NotEnoughItems {});
                }
                gear.armour[part] = 0;
            }
        }
        let made = fine_item(gear.weapon).and_then(|name| self.content.find_item(name));
        if gear.fine && !made.is_some_and(|item| have(item, gear.parts.packed())) {
            // when one is worn out or taken the next of its kind comes to hand
            let next = self.pieces(id).iter().filter(|p| Some(p.item) == made && !make).min_by_key(|p| p.left);
            gear.fine = next.is_some();
            gear.parts = next.and_then(|p| Parts::from_packed(p.parts)).unwrap_or_default();
        } else if !gear.fine {
            gear.fine = made.is_some_and(|item| have(item, gear.parts.packed()));
        }
        if !gear.fine {
            gear.parts = Parts::default();
            if self.fights.rules.weapons_are_made && gear.weapon != FISTS {
                if make {
                    return Err(Refusal::NotEnoughItems {});
                }
                gear.weapon = FISTS;
            }
        }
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
        if gear == self.fights.nothing_on(id) {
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
        self.wear(who, piece, 0);
        let held = self.fights.gear(by);
        self.wear(by, weapon.filter(|w| held.fine && *w == held.weapon).and_then(fine_item), held.parts.packed());
    }

    fn wear(&mut self, id: PlayerId, item: Option<&str>, parts: u8) {
        let Some(item) = item.and_then(|name| self.content.find_item(name)) else { return };
        let Some(pieces) = self.fights.pieces.get_mut(&id) else { return };
        let Some(n) = in_use(pieces, item, parts) else { return };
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
        // A guard owns nothing. What a visitor from another world took would be nobody's once they are home.
        if by == who || is_guard(by) || self.is_guest(by) {
            return;
        }
        for (item, parts) in self.has_on(who) {
            if self.pieces(by).iter().filter(|p| p.item == item).count() >= MOST_OF_A_KIND {
                continue;
            }
            let Some(pieces) = self.fights.pieces.get_mut(&who) else { break };
            let Some(n) = in_use(pieces, item, parts) else { continue };
            let piece = pieces.remove(n);
            if pieces.is_empty() {
                self.fights.pieces.remove(&who);
            }
            self.fights.pieces.entry(by).or_default().push(piece);
        }
        self.take_off_missing(who);
    }
}
