//! What an engine draws and shows, with a real server behind the client core.

mod common;

use common::*;
use ff_api::*;
use ff_base::STEPS_PER_TICK;
use ff_client_core::MachineState;
use ff_content::How;

/// Coins, the big delivery, goods brought for an unlock, and offers reach everybody in the
/// team, nobody else, and also those who come back.
#[test]
fn the_team_knows_how_it_is_doing() {
    let mut content = easy_content();
    let first = content.find_unlock("first_tools").unwrap();
    content.unlocks[usize::from(first.0)].how = How::Milestone;
    let mut s = Stage::with("team", FAST, content);
    let direct = s.server().invitation();
    let (ada, bob, eve) = (s.join("Ada", 0), s.join("Bob", 0), s.join("Eve", 1));
    let wall = s.content.find_structure("timber_wall").unwrap();
    let pos = s.players[ada].client.me().pos.plus(ff_base::Pos::new(0, 0, 5000));
    let wall = PlayerCommand::Place { kind: BuildKind::Structure { id: wall }, pos, turn: ff_api::QuarterTurn::new(0) };
    assert_eq!(s.players[bob].client.can(&wall), Err(Refusal::NotUnlocked {}));

    let news = |s: &Stage, who: usize| s.players[who].client.progress().clone();
    s.until(5, "the first news", |s| !news(s, bob).delivery.is_empty());
    let before = news(&s, bob);
    assert!(before.coins == 0 && before.begun.is_empty() && !before.finished);
    let asked = before.delivery[0];
    let id = s.content.item(asked.item).unwrap().id.clone();
    s.conjure(ada, &[&id, "plank", "iron_bar"]);
    s.act(ada, PlayerCommand::GiveForStage { item: asked.item, amount: 3 });
    let plank = s.content.find_item("plank").unwrap();
    s.act(ada, PlayerCommand::GiveForUnlock { unlock: first, item: plank, amount: 7 });
    s.until(5, "the brought goods", |s| !news(s, bob).begun.is_empty());
    let after = news(&s, bob);
    assert_eq!((after.delivery[0].all, after.delivery[0].missing), (asked.all, asked.missing - 3));
    let wants = s.server().game().world.progress().team(TeamId(0)).unwrap().begun(&s.content);
    assert_eq!(after.begun, wants);
    assert!(wants[0].1.contains(&(plank, 13)));

    let iron = s.content.find_item("iron_bar").unwrap();
    s.act(ada, PlayerCommand::GiveForUnlock { unlock: first, item: plank, amount: 13 });
    s.act(ada, PlayerCommand::GiveForUnlock { unlock: first, item: iron, amount: 10 });
    s.until(5, "the unlock", |s| news(s, bob).begun.is_empty());
    assert_ne!(s.players[bob].client.can(&wall), Err(Refusal::NotUnlocked {}));

    let hall = s.content.find_machine("market_hall").unwrap();
    let cost = s.content.machine(hall).unwrap().build_cost.clone();
    let ids: Vec<String> = cost.iter().map(|(i, _)| s.content.item(*i).unwrap().id.clone()).collect();
    s.conjure(ada, &ids.iter().map(String::as_str).collect::<Vec<_>>());
    let start = s.players[ada].client.me().pos;
    let place = s.players[ada].placing("market_hall", start.x + 10_000, start.z);
    let market = s.build(ada, place);
    let missing = s.players[ada].has("plank");
    assert!(missing > 0);
    s.act(ada, PlayerCommand::Sell { market, item: plank, amount: 5 });
    let coins = 5 * u64::from(s.content.item(plank).unwrap().value);
    s.until(5, "coins", |s| news(s, bob).coins == coins);
    let offers = s.server().game().world.progress().offers(&s.content, TeamId(0), 0).unwrap();
    let shown: Vec<_> = news(&s, bob).offers.iter().map(|o| (o.item, o.price, o.left)).collect();
    assert_eq!(shown, offers.iter().map(|o| (o.item, o.price, o.left)).collect::<Vec<_>>());

    assert_eq!((news(&s, eve).coins, news(&s, eve).begun.len()), (0, 0));
    let hers = news(&s, eve).delivery[0];
    assert_eq!(hers.missing, hers.all, "not of the other team");
    assert!(hers.all < asked.all, "alone she delivers less than two");
    s.players.pop();
    s.players.pop();
    s.run(30);
    let bob = s.join_at(&direct, "Bob", 0);
    s.until(5, "coins again", |s| news(s, bob).coins == coins);
}

/// Everything near is of the tick that the copies of the sites show, and goods move on
/// between the ticks.
#[test]
fn what_is_near_is_all_of_one_tick() {
    let mut s = Stage::new("near", FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank", "peg", "rope", "iron_bar", "iron_strap", "timber_beam"]);
    let start = s.players[ada].client.me().pos;
    let place = |s: &Stage, z: i32| s.players[ada].placing("chest", start.x + 3000, start.z + z);
    let first = place(&s, -4000);
    let first = s.build(ada, first);
    let last = place(&s, 4000);
    let last = s.build(ada, last);
    let belt = s.players[ada].belt(first, last);
    let belt = s.build(ada, belt);
    let put = s.players[ada].put(first, "iron_bar", 30);
    s.act(ada, put);
    let middle = s.players[ada].client.me().feet;
    s.until(20, "goods on the belt", |s| s.players[ada].client.near(middle, 50_000.0).goods.len() > 3);
    // A copy can't show what was before it came, and on a fast computer it is still that new.
    s.until(5, "the tick of the copy", |s| {
        let client = &s.players[ada].client;
        client.mirrors()[0].shown_tick == Some(client.moment().0)
    });

    let (mut before, mut moved) = ((0, 0.0), 0);
    for _ in 0..200 {
        s.frame();
        let client = &s.players[ada].client;
        let near = client.near(middle, 50_000.0);
        assert_eq!((near.tick, near.part), client.moment());
        assert_eq!(client.mirrors()[0].shown_tick, Some(near.tick));
        assert_eq!((near.waiting, near.machines.len(), near.belts.len()), (0, 2, 1));
        assert_eq!((near.belts[0].entity, near.machines[0].state), (belt.0, MachineState::Rests as u32));
        // The same as when asked one by one.
        let one: Vec<f32> = client.belt(belt).iter().map(|g| g.along * near.belts[0].length).collect();
        let all: Vec<f32> = near.goods.iter().map(|g| g.along + (g.along_next - g.along) * near.part).collect();
        assert!(one.len() == all.len() && one.iter().zip(&all).all(|(a, b)| (a - b).abs() < 0.001));
        assert!((near.tick, near.part) >= before);
        moved += u32::from((near.tick, near.part) > before);
        before = (near.tick, near.part);
    }
    assert!(moved > 190, "{moved}: also between two ticks, which are {STEPS_PER_TICK} steps apart");
}
