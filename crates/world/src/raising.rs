//! Raising machines and houses by hand. Placing one only sets out its outline, which costs nothing and stands in
//! nobody's way. Everybody of the team can then fit the goods it is made of, and with a few blows of the hammer it stands.
//! A Raising Crane near by sets up at once what the team has standing already, if the goods for it are in the bag.
//!
//! An outline is nothing built: it holds goods like a parcel. All rules of placing are asked twice, when it is set out
//! and with the last blow, so whatever changed in between is seen. Numbers: `raise_*` in the balance data.

use crate::commands::{Going, Who, BUILD_REACH_MM, HAND_REACH_MM};
use crate::{LoadError, World};
use ff_api::{Audience, BuildKind, EntityId, Event, QuarterTurn, RaiseSign, Refusal, Stack, TeamId};
use ff_base::{wire_struct, Pos};
use ff_building::{is_raised, outline_space, still_missing, Shape};
use ff_content::{Amounts, ItemId};
use std::collections::BTreeMap;

/// The structure that copies what stands.
const CRANE: &str = "raising_crane";

wire_struct! {
    /// Something that is being raised.
    pub struct Outline {
        pub team: TeamId,
        pub kind: BuildKind,
        /// The middle of its floor.
        pub pos: Pos,
        pub turn: QuarterTurn,
        /// The goods that have been fitted, never 0 of something.
        pub fitted: BTreeMap<ItemId, u32>,
        /// Blows since everything is fitted.
        pub blows: u8,
    }
}

impl World {
    /// What is being raised, by the id that it keeps when it stands.
    pub fn outlines(&self) -> &BTreeMap<EntityId, Outline> {
        &self.outlines
    }

    /// Whether placing this only sets out an outline: what a crane can't copy, or what can't be paid yet.
    pub(crate) fn is_raised(&self, who: Who, kind: &BuildKind, pos: Pos, cost: &Amounts) -> bool {
        if self.number("raise_by_hand", 0) == 0 || !is_raised(&self.content, kind) {
            return false;
        }
        let paid = self.players.get(who.id).is_some_and(|p| cost.iter().all(|(item, n)| p.bag.count(*item) >= *n));
        !(paid && self.has_crane_for(who.team, kind, pos))
    }

    fn has_crane_for(&self, team: TeamId, wanted: &BuildKind, at: Pos) -> bool {
        let reach = self.number("raise_crane_metres", 60) * 1000;
        let is_crane = |kind: &BuildKind| match kind {
            BuildKind::Structure { id } => self.content.structure(*id).is_some_and(|s| s.id == CRANE),
            _ => false,
        };
        let (mut stands, mut near) = (false, false);
        for (entity, built) in self.building.all().filter(|(_, b)| b.team == team) {
            let Shape::Block { kind, pos, .. } = &built.shape else { continue };
            stands |= kind == wanted;
            near |= is_crane(kind) && pos.within(at, reach) && !self.building.is_broken(entity);
            if stands && near {
                return true;
            }
        }
        false
    }

    pub(crate) fn set_out(&mut self, who: Who, kind: &BuildKind, pos: Pos, turn: u8) -> Result<(), Refusal> {
        let space = outline_space(&self.content, kind, pos, turn).ok_or(Refusal::NoSuchThing {})?;
        let own = || self.outlines.values().filter(|o| o.team == who.team);
        if own().count() as u64 >= self.number("raise_most", 100) {
            return Err(Refusal::NoRoom {});
        }
        let same = |o: &Outline| {
            outline_space(&self.content, &o.kind, o.pos, o.turn.get()).is_some_and(|s| s.overlaps(&space))
        };
        if own().any(same) {
            return Err(Refusal::Blocked {});
        }
        let (entity, next) = self.new_entity()?;
        self.next_entity = next;
        let turn = QuarterTurn::new(turn);
        let new = Outline { team: who.team, kind: kind.clone(), pos, turn, fitted: BTreeMap::new(), blows: 0 };
        self.outlines.insert(entity, new);
        self.tell_raised(who.team, entity, pos, RaiseSign::SetOut {});
        Ok(())
    }

    /// The next step at an outline: the next sort of goods goes in, as much of it as the bag has; or, with everything
    /// in, a blow of the hammer. With the last one it stands.
    pub(crate) fn raise_outline(&mut self, who: Who, entity: EntityId) -> Result<(), Refusal> {
        let outline = self.near_outline(who, entity, HAND_REACH_MM)?;
        let (pos, turn, kind) = (outline.pos, outline.turn.get(), outline.kind.clone());
        let missing = still_missing(&self.content, &kind, &outline.fitted);
        if !missing.is_empty() {
            // From signing up for a raid hour on, nothing may be put where raiders can't get at it.
            if self.raids().parts_locked(who.team) {
                return Err(Refusal::Busy {});
            }
            let bag = &self.players.get(who.id).ok_or(Refusal::NotInGame {})?.bag;
            let has = missing.iter().map(|(item, n)| (*item, bag.count(*item).min(*n))).find(|(_, n)| *n > 0);
            let (item, amount) = has.ok_or(Refusal::NotEnoughItems {})?;
            let bag = self.bag_with(who, |bag| bag.take(&vec![(item, amount)]))?;
            self.set_bag(who, bag);
            if let Some(outline) = self.outlines.get_mut(&entity) {
                *outline.fitted.entry(item).or_default() += amount;
            }
            self.tell_raised(who.team, entity, pos, RaiseSign::Fitted { item, amount });
            return Ok(());
        }
        let blows = outline.blows.saturating_add(1);
        let needed = match kind {
            BuildKind::Machine { .. } => self.number("raise_blows_machine", 3),
            _ => self.number("raise_blows_piece", 1),
        };
        if u64::from(blows) >= needed {
            return self.build_block(who, &kind, pos, turn, Some(entity));
        }
        if let Some(outline) = self.outlines.get_mut(&entity) {
            outline.blows = blows;
        }
        self.tell_raised(
            who.team,
            entity,
            pos,
            RaiseSign::Hammered { left: needed.saturating_sub(blows.into()) as u8 },
        );
        Ok(())
    }

    /// It is about to be built: what was fitted is in it now.
    pub(crate) fn outline_stands(&mut self, entity: EntityId) {
        let Some(outline) = self.outlines.remove(&entity) else { return };
        let fitted: Amounts = outline.fitted.into_iter().collect();
        self.count(|b| &mut b.spent, &fitted);
        self.tell_raised(outline.team, entity, outline.pos, RaiseSign::Stands {});
    }

    /// Whether this player may take the outline away, and what is in it. `None` if it is no outline.
    pub(crate) fn outline_goes(&self, who: Who, entity: EntityId, going: &mut Going) -> Option<Result<(), Refusal>> {
        self.outlines.contains_key(&entity).then(|| {
            self.near_outline(who, entity, BUILD_REACH_MM)?;
            going.outlines.insert(entity);
            Ok(())
        })
    }

    pub(crate) fn fitted_into(&self, going: &Going) -> Vec<Stack> {
        let outlines = going.outlines.iter().filter_map(|e| self.outlines.get(e));
        outlines.flat_map(|o| &o.fitted).map(|(&item, &amount)| Stack { item, amount }).collect()
    }

    fn near_outline(&self, who: Who, entity: EntityId, reach_mm: u64) -> Result<&Outline, Refusal> {
        let outline = self.outlines.get(&entity).ok_or(Refusal::NoSuchThing {})?;
        if outline.team != who.team {
            return Err(Refusal::NotYours {});
        }
        let space = outline_space(&self.content, &outline.kind, outline.pos, outline.turn.get());
        if space.ok_or(Refusal::NoSuchThing {})?.distance(who.pos) > reach_mm {
            return Err(Refusal::TooFar {});
        }
        Ok(outline)
    }

    fn tell_raised(&mut self, team: TeamId, entity: EntityId, pos: Pos, sign: RaiseSign) {
        self.events.push((Audience::Team { team }, Event::Raised { entity, pos, sign }));
    }

    /// What the outlines of a save expect of the rest of it.
    pub(crate) fn outlines_fit(&self) -> Result<(), LoadError> {
        for (id, o) in &self.outlines {
            let solid = |i: &ItemId| self.content.item(*i).is_some_and(|i| i.form == ff_content::Form::Solid);
            let taken = self.building.get(*id).is_some()
                || self.animals.get(*id).is_some()
                || self.carts.get(*id).is_some()
                || self.carts.route(*id).is_some()
                || self.parcels.contains_key(id);
            let good = is_raised(&self.content, &o.kind) && o.fitted.iter().all(|(item, n)| *n > 0 && solid(item));
            if !good || taken || id.0 >= self.next_entity || self.progress.team(o.team).is_none() {
                return Err(format!("outline {}: it doesn't fit to the rest", id.0));
            }
        }
        Ok(())
    }
}
