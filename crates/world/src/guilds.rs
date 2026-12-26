//! Which guild each player has joined, and what follows from it in the world: the craft that
//! machines carry, and the carts of carters. See docs/decisions/depth.md.

use crate::commands::Who;
use crate::World;
use ff_api::{Audience, BuildKind, EntityId, Event, Guild, PlayerCommand, PlayerId, Refusal, SiteChange};
use ff_base::{Bad, Reader, Wire};
use ff_building::Shape;
use ff_content::GuildRules;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

/// The stage from which a player can join, counted from 1. For a content that lacks the number.
const FROM_STAGE: u64 = 2;

#[derive(Clone, Default, PartialEq, Eq, Debug)]
pub(crate) struct Guilds {
    pub joined: BTreeMap<PlayerId, Guild>,
    /// Carts and horses that a carter built: they have more room.
    pub roomy: BTreeSet<EntityId>,
}

impl Guilds {
    pub fn is_empty(&self) -> bool {
        self.joined.is_empty() && self.roomy.is_empty()
    }
    pub fn write(&self, out: &mut Vec<u8>) {
        self.joined.put(out);
        self.roomy.put(out);
    }
    pub fn read(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self { joined: Wire::get(r)?, roomy: Wire::get(r)? })
    }
}

impl World {
    /// The guild of a player.
    pub fn guild_of(&self, player: PlayerId) -> Option<Guild> {
        self.guilds.joined.get(&player).copied()
    }

    /// The stage from which players can join a guild, counted from 1.
    pub fn guilds_from_stage(&self) -> u64 {
        self.number("guild_from_stage", FROM_STAGE)
    }

    fn rules_of(&self, player: PlayerId) -> Option<&GuildRules> {
        self.content.guild(self.guild_of(player)?)
    }

    /// The gap between goods on a belt that this player lays.
    pub(crate) fn belt_gap(&self, player: PlayerId, gap: u32) -> u32 {
        self.rules_of(player).map_or(gap, |g| g.belt_gap(gap))
    }

    /// The first guild is free. Changing over takes the price of the new one out of the bag.
    pub(crate) fn choose_guild(&mut self, who: Who, guild: Guild) -> Result<(), Refusal> {
        let content = Arc::clone(&self.content);
        let rules = content.guild(guild).ok_or(Refusal::NotPossibleHere {})?;
        let stage = self.progress.team(who.team).and_then(|t| content.stage(t.stage()));
        if stage.is_none_or(|s| u64::from(s.order) < self.guilds_from_stage()) {
            return Err(Refusal::NotUnlocked {});
        }
        let before = self.guild_of(who.id);
        if before == Some(guild) {
            return Err(Refusal::Invalid {});
        }
        let price = if before.is_some() { rules.change_cost.clone() } else { vec![] };
        let bag = self.bag_with(who, |bag| bag.take(&price))?;

        self.set_bag(who, bag);
        self.count(|b| &mut b.delivered, &price);
        self.guilds.joined.insert(who.id, guild);
        self.events.push((Audience::Team { team: who.team }, Event::GuildChosen { player: who.id, guild }));
        Ok(())
    }

    /// After a command that was carried out: a machine that a player has built or tuned takes
    /// on their craft, if it is one of its machines. Otherwise it keeps what it carries.
    pub(crate) fn mark_craft(&mut self, player: PlayerId, command: &PlayerCommand, built: EntityId) {
        let entity = match *command {
            PlayerCommand::Place { kind: BuildKind::Machine { .. }, .. } => built,
            // Whoever strikes the last blow has built it.
            PlayerCommand::Raise { outline } => outline,
            PlayerCommand::SetRecipe { entity, .. }
            | PlayerCommand::SetSpeed { entity, .. }
            | PlayerCommand::Upgrade { entity } => entity,
            PlayerCommand::PlacePart { machine, .. } | PlayerCommand::SetPart { machine, .. } => machine,
            _ => return,
        };
        let Some(guild) = self.guild_of(player) else { return };
        let Some(standing) = self.building.get(entity) else { return };
        let Shape::Block { kind: BuildKind::Machine { id }, .. } = standing.shape else { return };
        let site = standing.site;
        let ours = self.content.guild(guild).is_some_and(|g| g.has_machine(id));
        if ours && self.factory.craft(entity) != Some(guild) {
            self.change(site, SiteChange::Craft { entity, guild: Some(guild) });
        }
    }

    /// A cart or horse that has just been built: a carter's has more room.
    pub(crate) fn mark_vehicle(&mut self, player: PlayerId, id: EntityId) {
        if self.rules_of(player).is_some_and(|g| g.carry_pct > 100) {
            self.guilds.roomy.insert(id);
            self.widen(id);
        }
    }

    /// Gives a carter's vehicle its room, by today's numbers.
    fn widen(&mut self, id: EntityId) -> bool {
        let Some(rules) = self.content.guild(Guild::Carters {}) else { return false };
        let slots = |kind| self.content.transport(kind).map_or(0, |t| t.slots);
        if let Some(kind) = self.animals.get(id).map(|m| m.kind) {
            self.animals.widen(id, rules.room(slots(kind)));
        } else if let Some(kind) = self.carts.get(id).map(|c| c.kind) {
            self.carts.widen(id, rules.room(slots(kind)));
        } else {
            return false;
        }
        true
    }

    /// After loading: every guild member has a player, and every roomy vehicle stands.
    pub(crate) fn guilds_fit(&mut self) -> bool {
        let known = self.guilds.joined.keys().all(|p| self.players.get(*p).is_some());
        let roomy: Vec<EntityId> = self.guilds.roomy.iter().copied().collect();
        known && roomy.into_iter().all(|id| self.widen(id))
    }
}
