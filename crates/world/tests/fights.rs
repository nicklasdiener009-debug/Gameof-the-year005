//! Swords in the world: who can strike whom, what it costs, and that it is all saved.

mod common;

use common::*;
use ff_api::*;
use ff_base::Pos;
use ff_combat::{side_of, BRACE, POWER, RECOVER, SWING};
use ff_world::World;
use std::collections::BTreeSet;

/// Two people of different teams who face each other, `a` to the south of `b`.
struct Duel {
    w: World,
    a: PlayerId,
    b: PlayerId,
    events: Vec<Event>,
}

const SOUTH: u16 = 32_768;
const LEFT: (i32, i32) = (-70_000, 30_000);

fn wish(w: &World, turn: u16, hand: (i32, i32), buttons: u8, forward: i8) -> PlayerCommand {
    PlayerCommand::Fight {
        seen: w.step() + 1,
        yaw: hand.0,
        pitch: hand.1,
        turn,
        reach: 0,
        buttons,
        right: Axis::new(0),
        forward: Axis::new(forward),
    }
}

fn pos(w: &World, player: PlayerId) -> Pos {
    w.players().get(player).unwrap().pos
}

/// Walks somebody there, to within a few centimetres.
fn walk(w: &mut World, player: PlayerId, x: i32, z: i32) {
    for _ in 0..60 * 600 {
        let (dx, dz) = (x - pos(w, player).x, z - pos(w, player).z);
        let most = dx.abs().max(dz.abs());
        if most < 100 {
            w.apply(&Command::Player { player, command: stand() }).unwrap();
            w.advance();
            return;
        }
        let part = |d: i32| Axis::new((i64::from(d) * 127 / i64::from(most)) as i8);
        let command =
            PlayerCommand::Move { right: part(dx), forward: part(dz), turn: 0, jump: false, sprint: most > 500 };
        w.apply(&Command::Player { player, command }).unwrap();
        w.advance();
    }
    panic!("stuck at {:?}", pos(w, player));
}

impl Duel {
    fn new(wounds: bool) -> Self {
        let mut c = easy_content(true);
        c.balance.insert("fight_wounds_at_home".into(), wounds.into());
        let mut w = world(c);
        w.apply(&started(1)).unwrap();
        let a = w.apply(&join("Ada", 0)).unwrap().unwrap();
        let b = w.apply(&join("Bo", 1)).unwrap().unwrap();
        let at = pos(&w, a);
        walk(&mut w, b, at.x, at.z + 1100);
        w.take_events();
        Self { w, a, b, events: vec![] }
    }
    fn act(&mut self, player: PlayerId, command: PlayerCommand) -> Result<(), Refusal> {
        act(&mut self.w, &Command::Player { player, command }).map(|_| ())
    }
    fn run(&mut self, steps: u32) {
        for _ in 0..steps {
            self.w.advance();
            self.events.extend(self.w.take_events());
        }
    }
    /// `a` strikes once from its left, while `b` does what is said.
    fn strike(&mut self, b: Option<((i32, i32), u8)>) -> Vec<Event> {
        self.events.clear();
        for n in 0..110 {
            let buttons = if n < 20 { POWER } else { 0 };
            let command = wish(&self.w, 0, LEFT, buttons, 0);
            self.act(self.a, command).unwrap();
            if let Some((hand, buttons)) = b {
                let command = wish(&self.w, SOUTH, hand, buttons, 0);
                self.act(self.b, command).unwrap();
            }
            self.run(1);
        }
        std::mem::take(&mut self.events)
    }
    fn life(&self, player: PlayerId) -> i64 {
        self.w.fights().hurt(player).map_or(100_000, |h| h.life)
    }
    /// Back to where a strike reaches, whatever the last one has pushed.
    fn near(&mut self) {
        let at = pos(&self.w, self.a);
        if !self.w.fights().is_armed(self.b) {
            walk(&mut self.w, self.b, at.x, at.z + 1100);
            self.w.take_events();
        }
    }
}

/// The hand goes to the right for a strike from the left of the one who guards.
#[test]
fn a_sword_strikes_and_a_guard_holds() {
    let mut d = Duel::new(true);
    assert_eq!(d.act(d.a, wish(&d.w, 0, LEFT, 0, 0)), Err(Refusal::NotPossibleHere {}));
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    assert_eq!(d.act(d.a, PlayerCommand::Draw {}), Err(Refusal::Busy {}));
    assert!(d.w.fights().is_armed(d.a) && !d.w.fights().is_armed(d.b) && d.w.fights().fighter(d.b).is_some());
    // without a sword nobody can guard
    let hit = d.strike(None);
    let struck: Vec<_> = hit.iter().filter(|e| matches!(e, Event::Struck { .. })).collect();
    let [Event::Struck { by, who, damage, .. }] = struck[..] else { panic!("{hit:?}") };
    assert_eq!((*by, *who, d.life(d.b)), (d.a, d.b, 100_000 - i64::from(*damage) * 10));
    assert!(*damage > 500);

    d.near();
    d.act(d.b, PlayerCommand::Draw {}).unwrap();
    let life = d.life(d.b);
    // the guard on the side from which the blade comes: left for one is right for the other
    let held = d.strike(Some(((70_000, 30_000), BRACE)));
    assert!(held.iter().any(|e| matches!(e, Event::Blocked { by, who, .. } if (*by, *who) == (d.a, d.b))), "{held:?}");
    assert!(d.life(d.b) >= life);
    let wrong = d.strike(Some(((-70_000, 30_000), BRACE)));
    assert!(wrong.iter().any(|e| matches!(e, Event::Struck { who, .. } if *who == d.b)), "{wrong:?}");
    assert!(d.life(d.b) < life);
    assert_eq!(side_of(70_000, 30_000), Some(90_000));
}

/// Hands that hold a sword do nothing else, and it isn't put away in the middle of a strike.
#[test]
fn hands_are_full() {
    let mut d = Duel::new(true);
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    d.run(60);
    let recipe = d.w.content().find_recipe("~plank").unwrap();
    assert_eq!(d.act(d.a, PlayerCommand::CraftByHand { recipe, times: 1 }), Err(Refusal::Busy {}));
    d.act(d.b, PlayerCommand::CraftByHand { recipe, times: 1 }).unwrap();
    // `Move` moves nobody who holds a sword, `Fight` does
    let before = pos(&d.w, d.a);
    let north =
        PlayerCommand::Move { right: Axis::new(0), forward: Axis::new(-127), turn: 0, jump: true, sprint: true };
    d.act(d.a, north.clone()).unwrap();
    d.run(30);
    assert!(pos(&d.w, d.a).distance(before) < 100);
    d.act(d.a, wish(&d.w, 0, LEFT, 0, -127)).unwrap();
    d.run(60);
    let back = pos(&d.w, d.a);
    assert!(back.z < before.z - 1000 && back.x.abs_diff(before.x) < 100, "{before:?} {back:?}");
    d.act(d.a, wish(&d.w, 0, LEFT, POWER, 0)).unwrap();
    d.run(20);
    d.act(d.a, wish(&d.w, 0, LEFT, 0, 0)).unwrap();
    d.run(2);
    assert_eq!(d.w.fights().fighter(d.a).unwrap().phase, SWING);
    assert_eq!(d.act(d.a, PlayerCommand::Sheathe {}), Err(Refusal::Busy {}));
    d.run(120);
    d.act(d.a, PlayerCommand::Sheathe {}).unwrap();
    assert_eq!(d.act(d.a, PlayerCommand::Sheathe {}), Err(Refusal::NotPossibleHere {}));
    d.act(
        d.a,
        PlayerCommand::Move { right: Axis::new(0), forward: Axis::new(127), turn: 0, jump: false, sprint: false },
    )
    .unwrap();
    d.run(60);
    assert!(pos(&d.w, d.a).z > back.z + 1000);
    assert!(d.w.fights().groups().is_empty(), "no sword, no fight");
}

/// Struck down, somebody lies there, stands at the start of the team again, and nothing is lost. Rest heals.
#[test]
fn falling_getting_up_and_healing() {
    let mut d = Duel::new(true);
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    let mut blows = 0;
    let fell = loop {
        blows += 1;
        assert!(blows < 12);
        d.near();
        let events = d.strike(None);
        if events.contains(&Event::Fell { who: d.b, by: d.a }) {
            break events;
        }
    };
    assert!(blows > 3, "nobody dies from few blows: {blows}");
    assert!(d.w.fights().has_fallen(d.b), "{fell:?}");
    let there = pos(&d.w, d.b);
    assert_eq!(d.act(d.b, PlayerCommand::Draw {}), Err(Refusal::Busy {}));
    d.act(
        d.b,
        PlayerCommand::Move { right: Axis::new(127), forward: Axis::new(0), turn: 0, jump: false, sprint: true },
    )
    .unwrap();
    d.run(100);
    assert!(pos(&d.w, d.b).distance(there) < 1500, "who lies there doesn't walk");
    d.act(d.b, stand()).unwrap();
    d.run(8 * 60);
    assert!(d.events.contains(&Event::GotUp { who: d.b }) && !d.w.fights().has_fallen(d.b));
    let start = d.w.map().start(TeamId(1));
    assert!(pos(&d.w, d.b).distance(start) < 5000 && d.life(d.b) == 100_000);
    assert!(d.w.fights().fighter(d.b).is_none(), "far away from the sword");

    // the one who is hurt heals only once the sword is put away
    let mut d = Duel::new(true);
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    d.act(d.b, PlayerCommand::Draw {}).unwrap();
    d.strike(Some((LEFT, 0)));
    let life = d.life(d.b);
    assert!(life < 100_000);
    d.run(15 * 60);
    assert_eq!(d.life(d.b), life);
    d.act(d.b, PlayerCommand::Sheathe {}).unwrap();
    d.run(5 * 60);
    assert!(d.life(d.b) > life);
    d.run(60 * 60);
    assert!(d.w.fights().hurt(d.b).is_none());
}

/// At home blades only push, until raids say otherwise.
#[test]
fn nobody_is_wounded_at_home() {
    let mut d = Duel::new(false);
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    let hit = d.strike(None);
    assert!(hit.iter().any(|e| matches!(e, Event::Struck { damage: 0, .. })), "{hit:?}");
    assert_eq!(d.life(d.b), 100_000);
    assert_eq!(real_content().balance["fight_wounds_at_home"], 0);
}

/// Whoever loses the connection stands there with the sword until the fight lets them put it away, and can be struck.
#[test]
fn leaving_is_no_way_out() {
    let mut d = Duel::new(true);
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    d.act(d.b, PlayerCommand::Draw {}).unwrap();
    d.run(60);
    d.act(d.b, wish(&d.w, SOUTH, LEFT, POWER, 0)).unwrap();
    d.run(10);
    act(&mut d.w, &leave(d.b)).unwrap();
    let hit = d.strike(None);
    assert!(hit.iter().any(|e| matches!(e, Event::Struck { who, .. } if *who == d.b)), "{hit:?}");
    d.run(120);
    assert!(!d.w.fights().is_armed(d.b));
    let life = d.life(d.b);
    act(&mut d.w, &join("Bo", 1)).unwrap();
    assert_eq!(d.life(d.b), life);
}

/// Drawn swords far apart are fights of their own, near each other they are one, and somebody who only passes by comes
/// and goes. A save at any moment changes nothing.
#[test]
fn fights_meet_and_part_and_are_saved() {
    let mut d = Duel::new(true);
    let c = d.w.apply(&join("Cy", 0)).unwrap().unwrap();
    let e = d.w.apply(&join("Di", 1)).unwrap().unwrap();
    let at = pos(&d.w, d.a);
    walk(&mut d.w, c, at.x + 25_000, at.z);
    walk(&mut d.w, e, at.x + 25_000, at.z + 1100);
    for player in [d.a, c] {
        d.act(player, PlayerCommand::Draw {}).unwrap();
    }
    d.run(30);
    let groups = |w: &World| w.fights().groups().iter().map(|g| g.who.clone()).collect::<Vec<_>>();
    assert_eq!(groups(&d.w), [vec![d.a, d.b], vec![c, e]]);
    let mut copy = loaded(&d.w, &d.w.sections()).unwrap();
    let mut seen = BTreeSet::new();
    // the two with the swords walk towards each other and strike, past each other, and apart again
    for n in 0..60 * 40u32 {
        let there = n < 60 * 20;
        let (west, east) = if there { (16_384, 49_152) } else { (49_152, 16_384) };
        let buttons = if n % 60 < 15 { POWER } else { 0 };
        for (player, turn) in [(d.a, west), (c, east)] {
            let command = Command::Player { player, command: wish(&d.w, turn, LEFT, buttons, 127) };
            assert_eq!(d.w.apply(&command), copy.apply(&command));
        }
        d.w.advance();
        copy.advance();
        assert_eq!(d.w.take_events(), copy.take_events());
        if n % 97 == 0 {
            let sections = d.w.sections();
            assert!(sections == copy.sections(), "{n}");
            copy = loaded(&copy, &sections).unwrap();
        }
        seen.insert(groups(&d.w).iter().map(Vec::len).collect::<Vec<_>>());
    }
    assert!([vec![2, 2], vec![4]].iter().all(|s| seen.contains(s)) && seen.len() > 2, "{seen:?}");
}

/// A world that was saved before there were swords.
#[test]
fn old_worlds_have_no_fights() {
    let d = Duel::new(true);
    let mut sections = d.w.sections();
    let before = sections.len();
    sections.retain(|s| s.id != 10);
    assert_eq!(sections.len() + 1, before);
    let old = loaded(&d.w, &sections).unwrap();
    assert!(old.sections() == d.w.sections());
}

/// What a fight takes from the hands: drawing is not instant.
#[test]
fn drawing_takes_a_moment() {
    let mut d = Duel::new(true);
    d.act(d.a, PlayerCommand::Draw {}).unwrap();
    assert_eq!(d.w.fights().fighter(d.a).unwrap().phase, RECOVER);
}
