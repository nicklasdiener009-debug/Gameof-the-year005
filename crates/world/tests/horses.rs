//! Two players with horses and hand carts: who may do what, and that no item is ever
//! copied or lost, also when somebody drops out or the server starts anew.

mod common;

use common::*;
use ff_api::*;
use ff_base::Pos;

fn gallop() -> PlayerCommand {
    PlayerCommand::Move { right: Axis::new(0), forward: Axis::new(127), turn: 0, jump: false, sprint: true }
}

struct Two {
    g: Game,
    ben: PlayerId,
    eve: PlayerId,
    horse: EntityId,
}

/// Ada and Ben in one team, Eve in another. Ada has a horse 2 m to the east of her.
fn two() -> Two {
    let mut g = Game::new(easy_content(true));
    let ben = g.join("Ben", 0);
    let eve = g.join("Eve", 1);
    let cost = g.w.content().transport(g.line("riding_horse")).unwrap().build_cost.clone();
    let ids: Vec<String> = cost.iter().map(|(i, _)| g.w.content().item(*i).unwrap().id.clone()).collect();
    ids.iter().for_each(|id| g.conjure(&[id]));
    let at = g.pos();
    let horse = place(&mut g, "riding_horse", at.x + 2000, at.z).unwrap();
    g.assert_balanced();
    Two { g, ben, eve, horse }
}

fn place(g: &mut Game, id: &str, x: i32, z: i32) -> Result<EntityId, Refusal> {
    let kind = kind(g.w.content(), id);
    let pos = floor(&g.w, size(g.w.content(), &kind).unwrap(), x, z, 0);
    g.attempt(PlayerCommand::Place { kind, pos, turn: QuarterTurn::new(0) })?;
    Ok(g.w.animals().all().last().unwrap().0)
}

impl Two {
    fn at(&self, player: PlayerId) -> Pos {
        self.g.w.players().get(player).unwrap().pos
    }
    fn horse(&self) -> &ff_animals::Mount {
        self.g.w.animals().get(self.horse).unwrap()
    }
    fn put(&self, id: &str, amount: u32) -> PlayerCommand {
        PlayerCommand::Put { entity: self.horse, item: self.g.item(id), amount }
    }
    fn take(&self, id: &str, amount: u32) -> PlayerCommand {
        PlayerCommand::Take { entity: self.horse, item: self.g.item(id), amount }
    }
    fn mount(&self) -> PlayerCommand {
        PlayerCommand::Mount { entity: self.horse }
    }
}

#[test]
fn a_ride_takes_player_and_goods_along() {
    let mut t = two();
    t.g.conjure(&["plank"]);
    let planks = t.g.has("plank");
    let item = t.g.item("plank");
    t.g.act(t.put("plank", planks));
    assert_eq!((t.g.has("plank"), t.horse().luggage.count(item)), (0, planks));
    t.g.act(t.mount());
    let start = t.at(t.g.me);
    assert_eq!(start, t.horse().pos);
    t.g.act(gallop());
    for _ in 0..180 {
        t.g.run(1);
        assert_eq!(t.at(t.g.me), t.horse().pos);
    }
    assert!(t.horse().pos.z - start.z > 15_000, "{:?} {:?}", start, t.horse().pos);
    // Unloading works from the saddle. Ben is too far away by now.
    t.g.act(t.take("plank", planks - 1));
    assert_eq!(t.g.try_as(t.ben, t.take("plank", 1)), Err(Refusal::TooFar {}));
    t.g.act(stand());
    t.g.run(180);
    t.g.act(PlayerCommand::Dismount {});
    assert!(t.at(t.g.me).within(t.horse().pos, 1200) && t.at(t.g.me) != t.horse().pos);
    assert_eq!(t.g.attempt(PlayerCommand::Dismount {}), Err(Refusal::NotPossibleHere {}));
    // It waits there with what is left.
    let waits = t.horse().pos;
    t.g.run(600);
    assert_eq!((t.horse().pos, t.horse().luggage.count(item)), (waits, 1));
    t.g.assert_balanced();
}

#[test]
fn strangers_can_only_open_it_while_it_lies_down() {
    let mut t = two();
    t.g.conjure(&["plank"]);
    t.g.act(t.put("plank", 10));
    // Eve walks over, wherever her team started.
    let me = std::mem::replace(&mut t.g.me, t.eve);
    let there = t.horse().pos;
    t.g.walk(there.x + 1500, there.z);
    t.g.me = me;
    for command in [t.mount(), t.take("plank", 1), t.put("plank", 1), PlayerCommand::Remove { entity: t.horse }] {
        assert_eq!(t.g.try_as(t.eve, command.clone()), Err(Refusal::NotYours {}), "{command:?}");
    }
    t.g.assert_balanced();
}

#[test]
fn a_dropout_keeps_the_saddle_until_a_teammate_takes_it() {
    let mut t = two();
    t.g.conjure(&["plank"]);
    t.g.act(t.put("plank", 10));
    t.g.act(t.mount());
    t.g.act(gallop());
    t.g.run(120);
    t.g.w.apply(&leave(t.g.me)).unwrap();
    t.g.run(240);
    let waits = t.horse().pos;
    assert_eq!((t.horse().gait.speed, t.horse().rider), (0, Some(t.g.me)));
    // The server starts anew meanwhile.
    t.g.w = loaded(&t.g.w, &t.g.w.sections()).unwrap();
    t.g.w.apply(&started(2)).unwrap();
    t.g.join("Ben", 0);
    let ada = std::mem::replace(&mut t.g.me, t.ben);
    t.g.walk(waits.x + 1000, waits.z);
    t.g.act(t.mount());
    assert_eq!((t.horse().rider, t.at(t.ben)), (Some(t.ben), waits));
    assert!(t.at(ada) != waits && t.at(ada).within(waits, 1200));
    // Ada comes back, on foot.
    t.g.join("Ada", 0);
    assert_eq!(t.g.try_as(ada, PlayerCommand::Dismount {}), Err(Refusal::NotPossibleHere {}));
    assert_eq!(t.g.try_as(ada, t.mount()), Err(Refusal::Busy {}));
    t.g.assert_balanced();
}

#[test]
fn giving_it_back_returns_cost_and_luggage() {
    let mut t = two();
    let cost = t.g.w.content().transport(t.horse().kind).unwrap().build_cost.clone();
    let bag =
        |t: &Two| cost.iter().map(|(i, _)| t.g.w.players().get(t.g.me).unwrap().bag.count(*i)).collect::<Vec<_>>();
    let before = bag(&t);
    t.g.conjure(&["plank"]);
    t.g.act(t.put("plank", 10));
    let left = t.g.has("plank");
    t.g.act(t.mount());
    let remove = PlayerCommand::Remove { entity: t.horse };
    assert_eq!(t.g.try_as(t.ben, remove.clone()), Err(Refusal::Busy {}));
    t.g.act(PlayerCommand::Dismount {});
    t.g.act(remove.clone());
    assert_eq!(t.g.has("plank"), left + 10);
    let plank = t.g.item("plank");
    for ((n, before), (item, amount)) in bag(&t).into_iter().zip(before).zip(&cost) {
        assert!(n >= before + amount || *item == plank);
    }
    assert_eq!(t.g.attempt(remove), Err(Refusal::NoSuchThing {}));
    t.g.assert_balanced();
}

#[test]
fn getting_one_is_checked_like_building() {
    let mut g = Game::new(easy_content(false));
    let at = g.pos();
    assert_eq!(place(&mut g, "riding_horse", at.x + 2000, at.z), Err(Refusal::NotUnlocked {}));
    let mut g = Game::new(easy_content(true));
    assert_eq!(place(&mut g, "riding_horse", at.x + 2000, at.z), Err(Refusal::NotEnoughItems {}));
    assert_eq!(place(&mut g, "riding_horse", at.x + 40_000, at.z), Err(Refusal::TooFar {}));
    let mut t = two();
    let at = t.horse().pos;
    assert_eq!(place(&mut t.g, "riding_horse", at.x + 500, at.z), Err(Refusal::Blocked {}));
    // Nothing is built into a horse either.
    let wall = t.g.w.content().find_structure("timber_wall").unwrap();
    let cost = t.g.w.content().structure(wall).unwrap().build_cost.clone();
    let ids: Vec<String> = cost.iter().map(|(i, _)| t.g.w.content().item(*i).unwrap().id.clone()).collect();
    ids.iter().for_each(|id| t.g.conjure(&[id]));
    assert_eq!(t.g.try_place("timber_wall", at.x, at.z, 0), Err(Refusal::Blocked {}));
    // As a junction it is nothing.
    let junction = BuildKind::Junction { id: t.g.line("riding_horse") };
    let command = PlayerCommand::Place { kind: junction, pos: Pos { x: at.x + 5000, ..at }, turn: QuarterTurn::new(0) };
    assert_eq!(t.g.attempt(command), Err(Refusal::NotPossibleHere {}));
}

#[test]
fn a_fall_throws_the_rider_and_opens_the_bags() {
    // From a tower of floors, high above the land.
    let mut t = two();
    t.g.conjure(&["plank"]);
    t.g.act(t.put("plank", 10));
    t.g.act(t.mount());
    let mut sections = t.g.w.sections();
    // There is no cliff on the test map, so the horse is lifted by changing the save.
    let animals = sections.iter_mut().find(|s| s.id == 7).unwrap();
    let mut mounts = t.g.w.animals().clone();
    let old = mounts.remove(t.horse).unwrap();
    let c = t.g.w.content().clone();
    let high = Pos { y: old.pos.y + 40_000, ..old.pos };
    mounts.add(&c, t.horse, old.kind, old.team, high, 0);
    mounts.set_luggage(t.horse, old.luggage);
    mounts.mount(t.horse, (t.g.me, old.team, high), &|_| true, &**t.g.w.map(), t.g.w.building()).unwrap();
    animals.bytes.clear();
    mounts.write(&mut animals.bytes);
    t.g.w = loaded(&t.g.w, &sections).unwrap();
    t.g.run(400);
    let events = t.g.w.take_events();
    assert!(events.contains(&Event::HorseDown { entity: t.horse, thrown: Some(t.g.me) }), "{events:?}");
    assert_eq!(t.g.attempt(t.mount()), Err(Refusal::Busy {}));
    // Eve is there now and helps herself.
    let me = std::mem::replace(&mut t.g.me, t.eve);
    let there = t.horse().pos;
    t.g.walk(there.x + 1500, there.z);
    if t.horse().down == 0 {
        assert_eq!(t.g.attempt(t.take("plank", 4)), Err(Refusal::NotYours {}));
    } else {
        t.g.act(t.take("plank", 4));
    }
    t.g.me = me;
    t.g.run(3600);
    assert!(t.g.w.take_events().contains(&Event::HorseUp { entity: t.horse }));
    t.g.act(t.mount());
    t.g.assert_balanced();
}

#[test]
fn forged_saves() {
    let mut t = two();
    t.g.act(t.mount());
    let sections = t.g.w.sections();
    assert!(loaded(&t.g.w, &sections).unwrap().sections() == sections);
    // A horse whose number a building has, or that a stranger rides.
    let forged = |change: &dyn Fn(&mut ff_animals::Animals)| {
        let mut animals = t.g.w.animals().clone();
        change(&mut animals);
        let mut all = sections.clone();
        let section = all.iter_mut().find(|s| s.id == 7).unwrap();
        section.bytes.clear();
        animals.write(&mut section.bytes);
        loaded(&t.g.w, &all).map(|_| ())
    };
    let (map, building, pos) = (&**t.g.w.map(), t.g.w.building(), t.horse().pos);
    assert_eq!(forged(&|_| ()), Ok(()));
    let ride = |a: &mut ff_animals::Animals, who| {
        a.dismount(t.g.me, map, building).unwrap();
        a.mount(t.horse, (who, TeamId(0), pos), &|_| true, map, building).unwrap();
    };
    assert_eq!(forged(&|a| ride(a, t.ben)), Ok(()));
    assert!(forged(&|a| ride(a, t.eve)).is_err());
    assert!(forged(&|a| ride(a, PlayerId(99))).is_err());
}

fn afford(g: &mut Game, cost: &ff_content::Amounts) {
    let ids: Vec<String> = cost.iter().map(|(i, _)| g.w.content().item(*i).unwrap().id.clone()).collect();
    ids.iter().for_each(|id| g.conjure(&[id]));
}

/// Put one down, take the handles, let go, give it back: all without a step in between.
fn hop(g: &mut Game, way: Pos, turn: u8) -> Result<(), Refusal> {
    let (kind, pos) = (kind(g.w.content(), "cargo_rope"), g.pos().plus(way));
    g.attempt(PlayerCommand::Place { kind, pos, turn: QuarterTurn::new(turn) })?;
    let entity = g.w.animals().all().last().unwrap().0;
    let done = g.attempt(PlayerCommand::Mount { entity }).and_then(|()| g.attempt(PlayerCommand::Dismount {}));
    g.attempt(PlayerCommand::Remove { entity })?;
    done
}

#[test]
fn carts_are_no_ladder_and_not_faster_than_a_horse() {
    let mut g = Game::new(easy_content(true));
    let cost = g.w.content().transport(g.line("cargo_rope")).unwrap().build_cost.clone();
    afford(&mut g, &cost);
    let start = g.pos();
    for y in [400, 1000, 2900, 20_000] {
        assert_eq!(hop(&mut g, Pos::new(0, y, 0), 0), Err(Refusal::Blocked {}));
    }
    // As fast as the server takes commands, for three seconds.
    let hops = (0..180).filter(|_| {
        let done = hop(&mut g, Pos::new(-2800, 100, 0), 0).is_ok();
        g.run(1);
        done
    });
    assert_eq!(hops.count(), 3);
    assert!(g.pos().within(start, 3 * 4100), "{start:?} {:?}", g.pos());
    g.assert_balanced();
}

/// Somebody who drops out stays in the saddle at first. When the body is put away, the
/// horse belongs to the others again, wherever its rider is.
#[test]
fn who_is_gone_for_long_leaves_the_horse_to_the_others() {
    let mut t = two();
    t.g.act(t.mount());
    let me = t.g.me;
    t.g.w.apply(&leave(me)).unwrap();
    let stays = t.g.w.content().balance["away_body_seconds"] as u32 * 60;
    t.g.run(stays - 2);
    assert_eq!((t.horse().rider, t.g.w.players().get(me).unwrap().put_away), (Some(me), false));
    t.g.run(4);
    assert_eq!((t.horse().rider, t.g.w.players().get(me).unwrap().put_away), (None, true));
    let read = loaded(&t.g.w, &t.g.w.sections()).unwrap();
    assert_eq!(read.sections(), t.g.w.sections());
    // Back again, beside the horse, and into the saddle.
    assert_eq!(t.g.join("Ada", 0), me);
    assert_ne!(t.at(me), t.horse().pos);
    t.g.run(120);
    t.g.act(t.mount());
    assert_eq!(t.horse().rider, Some(me));
    t.g.assert_balanced();
}

#[test]
fn what_strangers_leave_standing_is_not_in_the_way() {
    let mut t = two();
    t.g.conjure(&["plank"]);
    t.g.act(t.put("plank", 10));
    let at = t.horse().pos;
    let ada = std::mem::replace(&mut t.g.me, t.eve);
    t.g.walk(at.x + 4000, at.z);
    let wall = t.g.w.content().find_structure("timber_wall").unwrap();
    let cost = t.g.w.content().structure(wall).unwrap().build_cost.clone();
    afford(&mut t.g, &cost);
    // With somebody in the saddle it is.
    t.g.try_as(ada, t.mount()).unwrap();
    assert_eq!(t.g.try_place("timber_wall", at.x, at.z, 0).err(), Some(Refusal::Blocked {}));
    t.g.try_as(ada, PlayerCommand::Dismount {}).unwrap();
    // The two of them step out of the way.
    for player in [ada, t.ben] {
        t.g.me = player;
        t.g.walk(at.x - 4000, at.z);
    }
    t.g.me = t.eve;
    t.g.try_place("timber_wall", at.x, at.z, 0).unwrap();
    // It stands on the wall now, with everything that was in it.
    let now = t.horse().pos;
    assert!(now.y > at.y + 1000 && (now.x, now.z) == (at.x, at.z), "{now:?}");
    t.g.run(60);
    assert_eq!((t.horse().pos, t.horse().luggage.count(t.g.item("plank"))), (now, 10));
    // Its owner can't use it to get up there.
    assert_eq!(t.g.try_as(ada, t.mount()), Err(Refusal::TooFar {}));
    t.g.assert_balanced();
}

#[test]
fn a_new_one_is_not_put_behind_a_wall() {
    let mut t = two();
    let at = t.g.pos();
    let wall = t.g.w.content().find_structure("timber_wall").unwrap();
    let cost = t.g.w.content().structure(wall).unwrap().build_cost.clone();
    (0..3).for_each(|_| afford(&mut t.g, &cost));
    t.g.try_place("timber_wall", at.x, at.z + 3000, 0).unwrap();
    assert_eq!(place(&mut t.g, "riding_horse", at.x, at.z + 6000).err(), Some(Refusal::Blocked {}));
}
