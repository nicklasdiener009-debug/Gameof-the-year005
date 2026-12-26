//! Hunting through the server: two players see the same animal, one shoots it and gets meat and hides.

use crate::common::*;
use ff_api::*;
use ff_combat::{BOW, POWER};

#[test]
fn both_see_the_game_and_the_archer_gets_the_meat() {
    let mut content = easy_content();
    // nothing is shy, so that walking up to it is sure to work
    ["still", "walk", "run"].iter().for_each(|k| _ = content.balance.insert(format!("wild_wary_{k}_mm"), 0));
    // and there is plenty, so that a deer is in sight wherever the server lets them in
    content.balance.insert("wild_animals".into(), 400);
    let mut s = Stage::with("hunting", FAST, content);
    let (ada, eve) = (s.join("Ada", 0), s.join("Eve", 0));
    s.until(20, "a deer", |s| s.players[ada].client.animals().iter().any(|a| a.kind == 0));

    let feet = |s: &Stage, who: usize| s.players[who].client.me().feet;
    let far = |at: [f64; 3], from: [f64; 3]| (at[0] - from[0]).hypot(at[2] - from[2]);
    let from = feet(&s, ada);
    let deer = *s.players[ada]
        .client
        .animals()
        .iter()
        .filter(|a| a.kind == 0)
        .min_by(|a, b| far(a.feet, from).total_cmp(&far(b.feet, from)))
        .expect("a deer in sight");
    s.until(10, "the same deer for both", |s| s.players[eve].client.animals().iter().any(|a| a.id == deer.id));
    let there = |s: &Stage| s.players[ada].client.animals().iter().find(|a| a.id == deer.id).copied();

    let arrows = s.server().game().world.content().find_recipe("~arrow").unwrap();
    s.act(ada, PlayerCommand::CraftByHand { recipe: arrows, times: 1 });
    s.until(10, "arrows in the bag", |s| s.players[ada].has("arrow") > 0);
    s.act(ada, PlayerCommand::Equip { gear: [BOW, 0, 0, 0].into() });
    for _ in 0..60 * 120 {
        let (a, me) = (there(&s).expect("it stays in sight"), feet(&s, ada));
        if far(a.feet, me) < 8000.0 {
            break;
        }
        let (dx, dz) = (a.feet[0] - me[0], a.feet[2] - me[2]);
        let most = dx.abs().max(dz.abs());
        s.players[ada].client.send(walk((dx / most * 127.0) as i8, (dz / most * 127.0) as i8));
        s.frame();
    }
    s.players[ada].client.send(walk(0, 0));
    s.act(ada, PlayerCommand::Draw {});
    s.run(150);

    let shots = [0, -4000, 4000, -8000, 8000, -12_000, 12_000, 0, -4000, 4000];
    'shooting: for pitch in shots {
        for n in 0..150 {
            let Some(a) = there(&s) else { break 'shooting };
            let me = feet(&s, ada);
            let turn = ((a.feet[0] - me[0]).atan2(a.feet[2] - me[2]) / std::f64::consts::TAU * 65_536.0) as i32 as u16;
            let buttons = if n < 100 { POWER } else { 0 };
            let wish = PlayerCommand::Fight {
                seen: 0,
                yaw: 0,
                pitch,
                turn,
                reach: 0,
                buttons,
                right: Axis::new(0),
                forward: Axis::new(0),
            };
            s.players[ada].client.send(wish);
            s.frame();
        }
    }
    s.until(10, "meat", |s| s.players[ada].has("raw_meat") == 6 && s.players[ada].has("hide") == 2);
    s.until(10, "it is gone for both", |s| {
        [ada, eve].iter().all(|who| s.players[*who].client.animals().iter().all(|a| a.id != deer.id))
    });
    assert_eq!(s.players[eve].has("raw_meat"), 0);
}
