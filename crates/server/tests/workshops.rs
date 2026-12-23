//! Every workshop machine, built and fed by two players of one team on a real server.

mod common;

use common::*;
use ff_api::*;
use ff_content::{Form, RecipeId};

/// Ada builds the machine, Bob chooses its recipe, both bring goods, and both see it make some.
fn two_players_work(id: &str) {
    let mut s = Stage::new(id, FAST);
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let c = s.content.clone();
    let machine = c.find_machine(id).unwrap();
    let solid =
        |goods: &[(ff_content::ItemId, u32)]| goods.iter().all(|(i, _)| c.item(*i).unwrap().form == Form::Solid);
    // The first recipe that needs no pipe to start and no drive shaft: all that goes in is solid, and it asks for
    // no power of its own. A liquid that comes out stays in the machine.
    let (n, recipe) = c
        .recipes
        .iter()
        .enumerate()
        .find(|(_, r)| {
            r.machines.contains(&machine)
                && r.power_w.is_none()
                && solid(&r.inputs)
                && r.outputs.iter().any(|o| solid(&[*o]))
        })
        .unwrap_or_else(|| panic!("{id} has no recipe that starts without liquids"));
    let name = |item: ff_content::ItemId| c.item(item).unwrap().id.clone();

    let at = s.players[ada].client.me().pos;
    // Just beside them: goods are only put in from close by.
    let near = c.machine(machine).unwrap().size.x / 2 + 2_000;
    let built = build_paid(&mut s, ada, id, at.x + near, at.z);
    s.until(20, "Bob's sight of it", |s| s.players[bob].client.machine(built).is_some());
    s.act(bob, PlayerCommand::SetRecipe { entity: built, recipe: Some(RecipeId(n as u16)) });

    // The two take turns bringing what one run needs.
    for (turn, &(item, amount)) in recipe.inputs.iter().enumerate() {
        let who = if turn % 2 == 0 { bob } else { ada };
        let good = name(item);
        while s.players[who].has(&good) < amount {
            let had = s.players[who].has(&good);
            let command = s.players[who].conjuring(&good);
            s.act(who, command);
            s.until(20, "goods", |s| s.players[who].has(&good) > had);
        }
        let put = s.players[who].put(built, &good, amount);
        s.act(who, put);
    }

    let (made, amount) = *recipe.outputs.iter().find(|o| solid(&[**o])).unwrap();
    let made = name(made);
    s.until(120, "goods from the machine", |s| [ada, bob].iter().all(|p| s.players[*p].inside(built, &made) >= amount));
    assert_eq!(s.players[ada].inside(built, &made), s.players[bob].inside(built, &made));
}

#[test]
fn mill() {
    two_players_work("mill");
}

#[test]
fn kiln() {
    two_players_work("kiln");
}

#[test]
fn joiner_bench() {
    two_players_work("joiner_bench");
}

#[test]
fn weaving_shed() {
    two_players_work("weaving_shed");
}

#[test]
fn crucible() {
    two_players_work("crucible");
}

#[test]
fn boiling_vat() {
    two_players_work("boiling_vat");
}

#[test]
fn cooperage() {
    two_players_work("cooperage");
}

#[test]
fn grand_workshop() {
    two_players_work("grand_workshop");
}
