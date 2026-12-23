//! What no bag could hold lies on the ground, and only its team hears of it.

#[path = "common/clocked.rs"]
mod clocked;
mod common;

use common::*;
use ff_api::{EntityId, Marked, PlayerCommand, Refusal};

/// What the player knows to lie around, and whether that is what really does.
fn known(s: &Stage, who: usize) -> Vec<EntityId> {
    let parcels = s.players[who].client.parcels();
    for (id, parcel) in parcels {
        let real = &s.server().game().world.parcels()[id];
        assert_eq!(parcel.pos, real.pos);
        assert!(parcel.items.iter().copied().eq(real.items.iter().map(|(&i, &n)| (i, n))));
    }
    parcels.keys().copied().collect()
}

#[test]
fn a_team_hears_of_its_parcel_until_it_is_empty() {
    let mut s = Stage::clocked("parcels");
    let (ada, bob, eve) = (s.join("Ada", 0), s.join("Bob", 0), s.join("Eve", 1));
    let at = s.players[ada].client.me().pos;
    let chest = build_paid(&mut s, bob, "chest", at.x, at.z + 4500);
    // Ada's bag is full to the last slot.
    while s.players[ada].client.slots().iter().any(Option::is_none) {
        let had = s.players[ada].has("nail");
        let more = s.players[ada].conjuring("nail");
        s.act(ada, more);
        s.until(10, "nails", |s| s.players[ada].has("nail") > had);
    }
    assert!(known(&s, ada).is_empty());
    s.act(ada, PlayerCommand::RemoveMany { entities: Marked::new(&[chest]).unwrap() });
    s.until(10, "the parcel", |s| [ada, bob].iter().all(|p| s.players[*p].client.parcels().len() == 1));
    let id = known(&s, ada)[0];
    assert_eq!(known(&s, bob), [id]);
    assert!(known(&s, eve).is_empty());

    let (item, n) = s.players[bob].client.parcels()[&id].items[0];
    let take = |amount| PlayerCommand::Take { entity: id, item, amount };
    assert!(s.players[bob].client.can(&take(1)).is_ok());
    assert_eq!(s.players[bob].client.can(&take(n + 1)), Err(Refusal::NotEnoughItems {}));
    s.act(bob, take(1));
    let left = |s: &Stage, who: usize| {
        let parcel = s.players[who].client.parcels().get(&id);
        parcel.and_then(|p| p.items.iter().find(|i| i.0 == item)).map_or(0, |i| i.1)
    };
    s.until(10, "less in it", |s| left(s, ada) == n - 1 && left(s, bob) == n - 1);

    // Bob's game is started anew.
    s.players.remove(bob);
    let eve = eve - 1;
    let bob = s.join("Bob", 0);
    s.until(10, "the parcel again", |s| !s.players[bob].client.parcels().is_empty());
    assert_eq!(known(&s, bob), [id]);

    let items = s.players[bob].client.parcels()[&id].items.clone();
    for (item, amount) in items {
        s.act(bob, PlayerCommand::Take { entity: id, item, amount });
    }
    s.until(10, "nothing left", |s| [ada, bob].iter().all(|p| s.players[*p].client.parcels().is_empty()));
    assert!(s.server().game().world.parcels().is_empty());
    assert!(known(&s, eve).is_empty());
}
