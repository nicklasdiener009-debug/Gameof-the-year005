//! Two players of a team crack a rock together, while a stranger only sees that something happened there.

#[path = "common/clocked.rs"]
mod clocked;
mod common;

use common::*;
use ff_api::{Event, PlayerCommand, VeinSign};
use ff_base::Pos;
use ff_client_core::Note;

fn heard(s: &Stage, who: usize) -> Vec<VeinSign> {
    let vein = |n: &Note| match n {
        Note::Event(Event::Vein { sign, .. }) => Some(*sign),
        _ => None,
    };
    s.players[who].notes.iter().filter_map(vein).collect()
}

fn walk_to(s: &mut Stage, who: usize, to: Pos) {
    let toward = |far: i32| if far.abs() < 1000 { 0 } else { 127 * far.signum() as i8 };
    for _ in 0..60 * 30 {
        let at = s.players[who].client.me().pos;
        let step = [toward(to.x - at.x), toward(to.z - at.z)];
        s.players[who].client.send(walk(step[0], step[1]));
        s.run(5);
        if step == [0, 0] {
            return;
        }
    }
    panic!("never got to {to:?}");
}

#[test]
fn one_builds_the_fire_and_the_other_throws_the_water() {
    let mut s = Stage::clocked("veins");
    let (ada, bob, eve) = (s.join("Ada", 0), s.join("Bob", 0), s.join("Eve", 1));
    let iron = s.players[ada].item("iron_ore");
    let start = s.players[ada].client.me().pos;
    let content = s.content.clone();
    let ore = |d: &ff_terrain::OrePlace| content.resource(d.resource).unwrap().item == iron;
    let places = s.map.deposits().filter(|(_, d)| ore(d)).map(|(_, d)| d.pos);
    let vein = places.min_by_key(|p| p.distance2(start)).unwrap();

    s.conjure(ada, &["oak_log", "plank"]);
    for who in [ada, bob] {
        walk_to(&mut s, who, vein.plus(Pos::new(0, 0, -4000)));
    }
    let place = s.players[ada].placing("fire_stack", vein.x, vein.z - 1500);
    let fire = s.build(ada, place);
    s.until(80, "the glow", |s| [ada, bob].iter().all(|p| heard(s, *p) == [VeinSign::Lit {}, VeinSign::Glows {}]));
    s.act(bob, PlayerCommand::Quench { fire });
    s.until(10, "the ore", |s| [ada, bob].iter().all(|p| s.players[*p].client.parcels().len() == 1));
    let cracked = heard(&s, ada).pop().unwrap();
    assert!(matches!(cracked, VeinSign::Cracked { item, amount } if item == iron && amount >= 30), "{cracked:?}");
    assert!(heard(&s, eve).is_empty());
    assert!(s.players[eve].client.parcels().is_empty());

    // The ore is as good as any other, and the stack is gone for both.
    let (&id, parcel) = s.players[ada].client.parcels().iter().next().unwrap();
    let amount = parcel.items[0].1;
    s.act(ada, PlayerCommand::Take { entity: id, item: iron, amount });
    s.until(10, "it in the bag", |s| s.players[ada].has("iron_ore") == amount);
    assert!(s.attempt(bob, PlayerCommand::Quench { fire }).is_err());
}
