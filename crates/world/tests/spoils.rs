//! What chests, guards and drawings give, on a small map with one way in.

mod common;
use common::*;
use ff_api::*;
use ff_content::{Content, How, ItemId, DRAWING};
use ff_terrain::{Blocks, Map, Pack, Place, Spot};
use ff_world::World;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

const CHESTS: usize = 40;

fn server(w: &mut World, command: ServerCommand) -> Option<PlayerId> {
    w.apply(&Command::Server { command }).unwrap()
}

fn checked(w: &World) -> World {
    let again = loaded(w, &w.sections()).unwrap();
    assert!(again.sections() == w.sections());
    assert_eq!(w.imbalance(), []);
    again
}

/// A round with chests of tier 5 all around the way in. The two teams are in these stages at home.
fn round(seed: u64, stages: [&str; 2], makes: impl Fn(&Content, ItemId) -> bool) -> (World, [PlayerId; 2]) {
    let content = Arc::new(real_content());
    let map = Map::test_map(&content);
    let from = map.start(TeamId(1));
    let mut pack = Pack::read(&map.to_pack()).unwrap();
    pack.places.push(Place { kind: "entrance".into(), x: from.x, z: from.z });
    let spot = |n: i32| Spot {
        kind: "chest".into(),
        place: "yard".into(),
        tier: 5,
        pos: map.land().on_ground(from.x + 200 * (n % 7 - 3), from.z + 200 * (n / 7 - 3)),
    };
    pack.blocks = Blocks::new(vec![], vec![], (0..CHESTS as i32).map(spot).collect()).unwrap();
    let map = Arc::new(Map::from_pack(&content, &pack.write()).unwrap());
    let mut w = World::new(content.clone(), map, seed).unwrap();
    w.apply(&started(1)).unwrap();
    server(&mut w, ServerCommand::OpenRound { size: Size::Solo {} });
    let loot = content.expedition_loot().unwrap();
    let goods: BTreeSet<ItemId> = loot.crates().flat_map(|(.., c)| &c.goods).map(|(i, _)| *i).collect();
    let players = [("Ada", 0u16), ("Bo", 1)].map(|(name, team)| {
        let player = w.apply(&join(name, team)).unwrap().unwrap();
        let stage = content.find_stage(stages[usize::from(team)]).unwrap();
        let makes = goods.iter().copied().filter(|i| makes(&content, *i)).collect();
        server(&mut w, ServerCommand::TeamAhead { team: TeamId(team), stage, makes });
        let trip = TripId { home: 1, epoch: 1, counter: u32::from(team) + 1 };
        server(&mut w, ServerCommand::Admit { group: vec![Arrival { player, trip, goods: Default::default() }] });
        player
    });
    (w, players)
}

fn seen(w: &World, player: PlayerId) -> BTreeMap<EntityId, Vec<Stack>> {
    let mut all: BTreeMap<EntityId, Vec<Stack>> = BTreeMap::new();
    for (id, _, stack) in w.chests(player, u64::MAX) {
        all.entry(id).or_default().push(stack);
    }
    all
}

fn take(w: &mut World, player: PlayerId, entity: EntityId, s: Stack) -> Result<(), Refusal> {
    let command = PlayerCommand::Take { entity, item: s.item, amount: s.amount };
    w.apply(&Command::Player { player, command }).map(|_| ())
}

#[test]
fn a_chest_is_for_the_stage_of_the_team_that_opens_it() {
    let (mut w, [ada, bo]) = round(7, ["settlement", "windows"], |_, _| true);
    let stage = |w: &World, s: &Stack| w.content().stage(w.content().item(s.item).unwrap().stage).unwrap().order;
    let (poor, rich) = (seen(&w, ada), seen(&w, bo));
    assert_eq!((poor.len(), rich.len()), (CHESTS, CHESTS));
    let latest = |w: &World, all: &BTreeMap<_, Vec<Stack>>| all.values().flatten().map(|s| stage(w, s)).max().unwrap();
    // of the later stages the new team finds nothing but a good weapon, which is of the second
    assert_eq!((latest(&w, &poor), latest(&w, &rich)), (2, 3));
    // the best chests nearly always hold more than goods, and not always the same
    let more = rich.values().filter(|c| c.len() > 1).count();
    assert!(more > CHESTS / 2, "{more} of {CHESTS} hold more");
    let drawing = w.content().find_item(DRAWING).unwrap();
    assert!(rich.values().flatten().any(|s| s.item == drawing));
    checked(&w);

    // What Bo leaves is what the others find, whatever their stage.
    let (&chest, inside) = rich.iter().find(|(_, c)| c.len() > 1).unwrap();
    take(&mut w, bo, chest, inside[0]).unwrap();
    w = checked(&w);
    assert_eq!(seen(&w, ada)[&chest], inside[1..]);
    assert_eq!(take(&mut w, ada, chest, inside[0]), Err(Refusal::NotEnoughItems {}));
    for s in &inside[1..] {
        take(&mut w, ada, chest, *s).unwrap();
        w = checked(&w);
    }
    assert!(!seen(&w, bo).contains_key(&chest));
    assert_eq!(take(&mut w, bo, chest, inside[0]), Err(Refusal::NoSuchThing {}));
}

#[test]
fn no_chest_holds_goods_that_the_team_has_yet_to_learn() {
    // of the third stage this team makes nothing yet, so it finds goods of the second
    let old = |c: &Content, i: ItemId| c.stage(c.item(i).unwrap().stage).unwrap().order < 3;
    let (w, [_, bo]) = round(8, ["settlement", "windows"], old);
    let loot = w.content().expedition_loot().unwrap();
    let walls = w.content().find_stage("walls").unwrap();
    let goods = &loot.of(walls, 5).unwrap().goods;
    for (_, chest) in seen(&w, bo) {
        assert!(chest.iter().any(|s| goods.contains(&(s.item, s.amount))), "{chest:?}");
    }
}

#[test]
fn another_round_holds_other_things() {
    let what = |seed| {
        let (w, [ada, _]) = round(seed, ["walls", "walls"], |_, _| true);
        seen(&w, ada)
    };
    assert_eq!(what(1), what(1));
    assert_ne!(what(1), what(2));
}

/// Of a save from before the chests had a section of their own, the goods in the round itself are still there.
#[test]
fn a_round_from_before_keeps_its_chests() {
    use ff_base::Wire;
    let (w, [ada, _]) = round(7, ["walls", "walls"], |_, _| true);
    let peg = w.content().find_item("peg").unwrap();
    let mut sections = w.sections();
    sections.retain(|s| s.id != 43);
    // the round ends with its stock, chests and guards, which are all empty here
    let bytes = &mut sections.iter_mut().find(|s| s.id == 14).unwrap().bytes;
    assert!(bytes.ends_with(&[0, 0, 0]));
    bytes.truncate(bytes.len() - 3);
    let chest = Stack { item: peg, amount: 5 };
    BTreeMap::from([(peg, 5u64)]).put(bytes);
    BTreeMap::from([(EntityId(1), chest)]).put(bytes);
    bytes.push(0);
    let mut old = loaded(&w, &sections).unwrap();
    assert_eq!(seen(&old, ada), [(EntityId(1), vec![chest])].into());
    old = checked(&old);
    take(&mut old, ada, EntityId(1), chest).unwrap();
    assert!(seen(&checked(&old), ada).is_empty());
}

#[test]
fn a_drawing_brought_home_teaches_the_team() {
    let mut w = world(real_content());
    w.apply(&started(1)).unwrap();
    let ada = w.apply(&join("Ada", 0)).unwrap().unwrap();
    let drawing = w.content().find_item(DRAWING).unwrap();
    let found = |w: &World| {
        let known = w.progress().team(TeamId(0)).unwrap().unlocked().iter();
        known.filter(|u| w.content().unlock(**u).unwrap().how == How::Found).count()
    };
    let trip = |w: &mut World, n: u64| {
        server(w, ServerCommand::Depart { player: ada, home: 1, host: 2 });
        let trip = w.trips().unwrap().away(ada).unwrap().trip;
        server(w, ServerCommand::TripOpened { trip });
        let end = ServerCommand::TripEnded { trip, goods: [(drawing, n)].into() };
        server(w, end.clone());
        server(w, end);
        *w = checked(w);
        w.apply(&join("Ada", 0)).unwrap();
    };
    trip(&mut w, 2);
    assert_eq!(found(&w), 2);
    // when there is nothing left to learn it is a key part
    trip(&mut w, 200);
    let learnt = found(&w);
    assert!(learnt > 5 && w.progress().could_find(w.content(), TeamId(0)).next().is_none());
    let bag = &w.players().get(ada).unwrap().bag;
    assert_eq!(bag.count(drawing), 0);
    let parts: u32 = w.content().parts.iter().map(|p| bag.count(p.item)).sum();
    assert_eq!(parts as usize, 202 - learnt);
}

/// Whoever asks for what they cannot see learns nothing of it.
#[test]
fn a_chest_far_away_keeps_its_secret() {
    let (mut w, [ada, _]) = round(7, ["walls", "walls"], |_, _| true);
    let all = seen(&w, ada);
    let nail = w.content().find_item("nail").unwrap();
    let forward =
        PlayerCommand::Move { right: Axis::default(), forward: Axis::new(127), turn: 0, jump: false, sprint: false };
    w.apply(&Command::Player { player: ada, command: forward }).unwrap();
    (0..600).for_each(|_| w.advance());
    for (id, inside) in all {
        for s in [inside[0], Stack { item: nail, amount: 999 }] {
            assert_eq!(take(&mut w, ada, id, s), Err(Refusal::TooFar {}));
        }
    }
}
