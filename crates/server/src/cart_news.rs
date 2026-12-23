//! What is new about horse carts and their routes in a tick, worked out once for everybody.
//! A cart costs next to nothing here until it leaves, arrives, trades or waits.

use crate::game::Game;
use ff_animals::carts::{Cart, Carts, Wait};
use ff_api::{EntityId, RouteStop, TeamId};
use ff_base::{Pos, TICKS_PER_SECOND};
use ff_content::TransportKind;
use ff_protocol::{CartSeen, CartTrip};
use ff_world::World;
use std::collections::BTreeMap;

/// Strangers learn this much of a cart's way, twice.
const GLIMPSE_TICKS: u64 = 3 * TICKS_PER_SECOND;
/// Where a cart is on its way is worked out for strangers only so often. Carts take turns.
const PLACE_EVERY_TICKS: u64 = 8;

struct Known {
    cart: Cart,
    /// As its own team sees it.
    seen: CartSeen,
}

#[derive(Default)]
pub struct CartNews {
    fresh: bool,
    carts: BTreeMap<EntityId, Known>,
    routes: BTreeMap<EntityId, (TeamId, Vec<RouteStop>)>,
    changed: Vec<EntityId>,
    gone: Vec<(EntityId, TeamId)>,
    changed_routes: Vec<EntityId>,
    gone_routes: Vec<(EntityId, TeamId)>,
    /// Those whose turn it is, and all that changed.
    places: Vec<(EntityId, TeamId, Pos)>,
}

/// The way of a cart as strangers see it: only the next few seconds. Players see a moment
/// ago, so it begins before now.
pub fn glimpse(carts: &Carts, entity: EntityId, cart: &Cart, team: TeamId, tick: u64) -> CartSeen {
    let begin = (tick - tick % GLIMPSE_TICKS).saturating_sub(GLIMPSE_TICKS);
    let way = carts.way(cart, begin, begin + 3 * GLIMPSE_TICKS);
    CartSeen { entity, kind: cart.kind, team, way, waits: false, trip: None }
}

fn whole(world: &World, entity: EntityId, cart: &Cart, team: TeamId) -> CartSeen {
    let carts = world.carts();
    let luggage = cart.luggage.items().chain(cart.liquid).collect();
    let why = match carts.why(cart) {
        None => 0,
        Some(Wait::Goods | Wait::Room) if !world.yard_works(cart) => 5,
        Some(Wait::Goods) => 1,
        Some(Wait::Room) => 2,
        // Only trains keep out of each other's way.
        Some(Wait::Train) if world.content().transport(cart.kind).is_some_and(|t| t.kind == TransportKind::Rail) => 4,
        Some(Wait::Way | Wait::Train) => 3,
    };
    let trip = CartTrip { route: cart.route, stop: cart.stop, why, luggage };
    let (way, waits) = (carts.way(cart, 0, u64::MAX), carts.waits(cart));
    CartSeen { entity, kind: cart.kind, team, way, waits, trip: Some(trip) }
}

/// Brings `known` up to date with a list in the order of ids. Gives the ids that are new or
/// changed, and what is gone. `renew` gets the old one and says whether anything is new to see.
fn compare<'a, K, T: 'a>(
    known: &mut BTreeMap<EntityId, K>,
    now: impl Iterator<Item = (EntityId, &'a T)>,
    mut renew: impl FnMut(EntityId, &'a T, Option<&mut K>) -> (bool, Option<K>),
) -> (Vec<EntityId>, Vec<(EntityId, K)>) {
    let (mut changed, mut gone, mut new) = (vec![], vec![], vec![]);
    let mut old = known.iter_mut().peekable();
    for (id, one) in now {
        while let Some((id, _)) = old.next_if(|(before, _)| **before < id) {
            gone.push(*id);
        }
        let (differs, first) = renew(id, one, old.next_if(|(before, _)| **before == id).map(|(_, k)| k));
        if differs {
            changed.push(id);
        }
        new.extend(first.map(|k| (id, k)));
    }
    gone.extend(old.map(|(id, _)| *id));
    let gone = gone.into_iter().filter_map(|id| Some((id, known.remove(&id)?))).collect();
    known.extend(new);
    (changed, gone)
}

impl CartNews {
    /// The next tick begins.
    pub fn forget(&mut self) {
        self.fresh = false;
    }

    /// Works out what is new since the last time, once a tick.
    pub fn look(&mut self, game: &Game, tick: u64) -> &Self {
        if std::mem::replace(&mut self.fresh, true) {
            return self;
        }
        let carts = game.world.carts();
        let (changed, gone) = compare(&mut self.routes, carts.routes(), |_, route, old| match old {
            Some(old) if old.1 == route.stops => (false, None),
            Some(old) => {
                old.1.clone_from(&route.stops);
                (true, None)
            }
            None => (true, Some((route.team, route.stops.clone()))),
        });
        self.changed_routes = changed;
        self.gone_routes = gone.into_iter().map(|(id, (team, _))| (id, team)).collect();

        let team = |cart: &Cart| carts.route(cart.route).map_or(TeamId(u16::MAX), |r| r.team);
        let (changed, gone) = compare(&mut self.carts, carts.all(), |id, cart, old| match old {
            Some(old) if old.cart == *cart => (false, None),
            Some(old) => {
                let seen = whole(&game.world, id, cart, old.seen.team);
                let differs = old.seen != seen;
                *old = Known { cart: cart.clone(), seen };
                (differs, None)
            }
            None => (true, Some(Known { cart: cart.clone(), seen: whole(&game.world, id, cart, team(cart)) })),
        });
        self.changed = changed;
        self.gone = gone.into_iter().map(|(id, k)| (id, k.seen.team)).collect();

        self.places.clear();
        let mut changed = self.changed.iter().peekable();
        for (id, known) in &self.carts {
            let new = changed.next_if(|c| *c == id).is_some();
            if new || (tick + u64::from(id.0)).is_multiple_of(PLACE_EVERY_TICKS) {
                self.places.push((*id, known.seen.team, carts.place(&known.cart, tick, &**game.world.map())));
            }
        }
        self
    }

    /// A team's routes that are new or changed, or with `all` every one of them.
    pub fn routes(&self, team: TeamId, all: bool) -> impl Iterator<Item = (EntityId, &Vec<RouteStop>)> {
        let some = self.changed_routes.iter().filter(move |_| !all).filter_map(|id| Some((id, self.routes.get(id)?)));
        let every = self.routes.iter().filter(move |_| all);
        some.chain(every).filter(move |(_, r)| r.0 == team).map(|(id, r)| (*id, &r.1))
    }
    pub fn gone_routes(&self, team: TeamId) -> impl Iterator<Item = EntityId> + '_ {
        self.gone_routes.iter().filter(move |g| g.1 == team).map(|g| g.0)
    }
    /// The same for its carts.
    pub fn own(&self, team: TeamId, all: bool) -> impl Iterator<Item = &CartSeen> {
        let some = self.changed.iter().filter(move |_| !all).filter_map(|id| self.carts.get(id));
        let every = self.carts.values().filter(move |_| all);
        some.chain(every).map(|k| &k.seen).filter(move |s| s.team == team)
    }
    pub fn gone(&self) -> &[(EntityId, TeamId)] {
        &self.gone
    }
    /// Whether it is one of this team's carts, or was until this tick.
    pub fn is_own(&self, entity: EntityId, team: TeamId) -> bool {
        self.carts.get(&entity).is_some_and(|k| k.seen.team == team) || self.gone.contains(&(entity, team))
    }
    /// Carts of all others than this team that have to be looked at in this tick.
    pub fn strangers(&self, team: TeamId) -> impl Iterator<Item = &(EntityId, TeamId, Pos)> {
        self.places.iter().filter(move |p| p.1 != team)
    }
}
