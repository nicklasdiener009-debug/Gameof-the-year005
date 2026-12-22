//! Pipes with two players: both see the same liquid, and nobody gets any of it by hand.

mod common;

use common::*;
use ff_api::*;
use ff_content::{Flow, PortKind};

/// A pipe between the first openings for it.
fn pipe(s: &Stage, from: (EntityId, &str), to: (EntityId, &str)) -> PlayerCommand {
    let c = &s.content;
    let port = |(entity, machine): (EntityId, &str), flow| {
        let ports = &c.machine(c.find_machine(machine).unwrap()).unwrap().ports;
        let port = ports.iter().position(|p| p.kind == PortKind::Pipe && p.flow == flow).unwrap();
        PortRef { entity, port: port as u8 }
    };
    let kind = c.find_transport("pipe_1").unwrap();
    PlayerCommand::PlaceLine { kind, from: port(from, Flow::Out), to: port(to, Flow::In), via: vec![] }
}

/// Ada burns coke, and Bob lays the pipes that take away the tar, through a cross.
#[test]
fn two_players_make_coke_and_store_the_tar() {
    let mut s = Stage::new("pipes", FAST);
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let at = s.players[ada].client.me().pos;
    let kiln = build_paid(&mut s, ada, "kiln", at.x + 6000, at.z);
    let cistern = build_paid(&mut s, bob, "cistern", at.x + 6000, at.z + 14_000);
    let coke = s.content.find_recipe("coke");
    s.act(ada, PlayerCommand::SetRecipe { entity: kiln, recipe: coke });
    s.conjure(ada, &["coal"]);
    let coal = s.players[ada].has("coal").min(40);
    let put = s.players[ada].put(kiln, "coal", coal);
    s.act(ada, put);
    s.until(60, "tar in the kiln", |s| s.players[bob].inside(kiln, "coal_tar") > 0);

    s.conjure(bob, &["copper_foil"]);
    s.conjure(ada, &["copper_foil"]);
    let cross = {
        let id = s.content.find_transport("pipe_cross").unwrap();
        let PlayerCommand::Place { pos, turn, .. } = s.players[bob].placing("cistern", at.x + 6000, at.z + 7000) else {
            unreachable!()
        };
        s.build(bob, PlayerCommand::Place { kind: BuildKind::Junction { id }, pos, turn })
    };
    // Any opening of the cross will do, whichever way the liquid runs.
    let straight = pipe(&s, (kiln, "kiln"), (cistern, "cistern"));
    let PlayerCommand::PlaceLine { kind, from, to, .. } = straight else { unreachable!() };
    let side = |port| PortRef { entity: cross, port };
    s.act(bob, PlayerCommand::PlaceLine { kind, from, to: side(0), via: vec![] });
    s.act(ada, PlayerCommand::PlaceLine { kind, from: side(2), to, via: vec![] });
    s.until(60, "tar in the cistern", |s| [ada, bob].iter().all(|p| s.players[*p].inside(cistern, "coal_tar") > 0));
    // Nobody carries tar in the hands.
    let tar = s.players[ada].item("coal_tar");
    let take = PlayerCommand::Take { entity: kiln, item: tar, amount: 1 };
    assert_eq!(s.attempt(ada, take), Err(Refusal::NotPossibleHere {}));
    assert_eq!(s.players[ada].has("coal_tar"), 0);
    s.run(200);
    s.assert_mirrors(ada, 1);
    s.assert_mirrors(bob, 1);

    // What flowed is still there after a new start of the server, and flows on.
    let before = s.players[bob].inside(cistern, "coal_tar");
    s.players.clear();
    s.server = None;
    s.start(open());
    let bob = s.join("Bob", 0);
    s.until(20, "the site", |s| s.players[bob].inside(cistern, "coal_tar") >= before);
    s.run(200);
    s.assert_mirrors(bob, 1);
}
