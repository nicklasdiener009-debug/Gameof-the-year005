use ff_api::{Box3, BuildKind, EntityId, Ground, PortRef, Refusal, SiteId, Solids, TeamId};
use ff_base::{Bad, Pos, Reader, Rng};
use ff_building::{Building, Plan, Shape};
use ff_content::{Content, Flow, PortKind};
use std::path::Path;

fn content() -> Content {
    Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap()
}

/// 1 km across. Rises `pct` percent towards the east.
struct Slope(i32);
impl Ground for Slope {
    fn height(&self, x: i32, _: i32) -> i32 {
        (i64::from(x) * i64::from(self.0) / 100) as i32
    }
    fn inside(&self, x: i32, z: i32) -> bool {
        x.unsigned_abs() <= 500_000 && z.unsigned_abs() <= 500_000
    }
}
const FLAT: Slope = Slope(0);
const US: TeamId = TeamId(1);
const HERE: SiteId = SiteId(0);

fn machine(c: &Content, id: &str) -> BuildKind {
    BuildKind::Machine { id: c.find_machine(id).unwrap() }
}
fn junction(c: &Content, id: &str) -> BuildKind {
    BuildKind::Junction { id: c.find_transport(id).unwrap() }
}
fn structure(c: &Content, id: &str) -> BuildKind {
    BuildKind::Structure { id: c.find_structure(id).unwrap() }
}

struct Site {
    c: Content,
    b: Building,
    next: u32,
}

impl Site {
    fn new() -> Self {
        Self { c: content(), b: Building::new(), next: 1 }
    }
    fn plan(&self, kind: &BuildKind, pos: Pos, turn: u8) -> Result<Plan, Refusal> {
        self.b.plan_block(&self.c, &FLAT, &[], US, HERE, kind, pos, turn)
    }
    fn commit(&mut self, plan: Plan) -> EntityId {
        self.next += 1;
        self.b.commit(EntityId(self.next), plan);
        EntityId(self.next)
    }
    fn put(&mut self, kind: BuildKind, x: i32, y: i32, z: i32, turn: u8) -> EntityId {
        let plan = self.plan(&kind, Pos::new(x, y, z), turn).unwrap();
        self.commit(plan)
    }
    fn port(&self, entity: EntityId, kind: PortKind, flow: Flow) -> PortRef {
        let find = |p: &u8| {
            let port = self.b.port(&self.c, PortRef { entity, port: *p });
            port.is_some_and(|x| x.kind == kind && x.flow == flow)
        };
        PortRef { entity, port: (0..20).find(find).unwrap() }
    }
    fn belt(&self, kind: &str, from: EntityId, to: EntityId, via: &[Pos]) -> Result<Plan, Refusal> {
        let ends = (self.port(from, PortKind::Belt, Flow::Out), self.port(to, PortKind::Belt, Flow::In));
        self.line(kind, ends.0, ends.1, via)
    }
    fn line(&self, kind: &str, from: PortRef, to: PortRef, via: &[Pos]) -> Result<Plan, Refusal> {
        let kind = self.c.find_transport(kind).unwrap();
        self.b.plan_line(&self.c, &FLAT, US, kind, from, to, via)
    }
    fn bytes(&self) -> Vec<u8> {
        let mut out = vec![];
        self.b.write(&mut out);
        out
    }
}

fn read(c: &Content, bytes: &[u8]) -> Result<Building, Bad> {
    let mut r = Reader::new(bytes);
    let b = Building::read(c, &mut r)?;
    r.end().map(|()| b)
}

fn boxes(b: &Building, area: &Box3) -> Vec<Box3> {
    let mut found = vec![];
    b.solids(area, &mut |s| found.push(*s));
    found
}

#[test]
fn where_blocks_may_stand() {
    let mut s = Site::new();
    let bench = machine(&s.c, "shaping_bench"); // 5 x 5 x 7 m
    let first = s.plan(&bench, Pos::new(0, 0, 0), 0).unwrap();
    assert_eq!(first.cost, s.c.machine(s.c.find_machine("shaping_bench").unwrap()).unwrap().build_cost);
    assert_eq!(first.length_mm, 0);
    s.commit(first);
    let at = |x, y, z, turn| s.plan(&bench, Pos::new(x, y, z), turn).map(|_| ());
    assert_eq!(at(4999, 0, 0, 0), Err(Refusal::Blocked {}));
    assert_eq!(at(5000, 0, 0, 0), Ok(()), "touching is fine");
    assert_eq!(at(5999, 0, 0, 1), Err(Refusal::Blocked {}), "turned, it is 7 m wide");
    assert_eq!(at(6000, 0, 0, 1), Ok(()));
    // Above and below the land.
    assert_eq!(at(20_000, 3000, 0, 0), Ok(()));
    assert_eq!(at(20_000, 3001, 0, 0), Err(Refusal::NotPossibleHere {}));
    assert_eq!(at(20_000, -500, 0, 0), Ok(()));
    assert_eq!(at(20_000, -501, 0, 0), Err(Refusal::TooSteep {}));
    // On top of another block, also half over its edge, but not beside it.
    assert_eq!(at(0, 5000, 0, 0), Ok(()));
    assert_eq!(at(4999, 5000, 0, 0), Ok(()));
    assert_eq!(at(5000, 5000, 0, 0), Err(Refusal::NotPossibleHere {}));
    assert_eq!(at(0, 5001, 0, 0), Err(Refusal::NotPossibleHere {}));
    // The edge of the map, and nonsense.
    assert_eq!(at(497_500, 0, 0, 0), Ok(()));
    assert_eq!(at(497_501, 0, 0, 0), Err(Refusal::NotPossibleHere {}));
    assert_eq!(at(0, 0, 100_000, 4), Err(Refusal::Invalid {}));
    for v in [i32::MIN, i32::MAX] {
        for pos in [Pos::new(v, 0, 0), Pos::new(0, v, 0), Pos::new(0, 0, v), Pos::new(v, v, v)] {
            assert!(s.plan(&bench, pos, 1).is_err());
        }
    }
    let far = BuildKind::Machine { id: ff_content::MachineId(9999) };
    assert_eq!(s.plan(&far, Pos::default(), 0), Err(Refusal::NoSuchThing {}));
    for id in ["belt_1", "cart", "pipe_1"] {
        let kind = junction(&s.c, id);
        assert_eq!(s.plan(&kind, Pos::new(50_000, 0, 0), 0), Err(Refusal::NotPossibleHere {}));
    }
}

#[test]
fn people_and_steep_land_are_in_the_way() {
    let s = Site::new();
    let bench = machine(&s.c, "shaping_bench");
    let plan = |ground: &Slope, bodies: &[Box3], y| {
        s.b.plan_block(&s.c, ground, bodies, US, HERE, &bench, Pos::new(0, y, 0), 0).map(|_| ())
    };
    let person = Box3::standing(Pos::new(2700, 0, 0), Pos::new(600, 1800, 600), 0);
    assert_eq!(plan(&FLAT, &[person], 0), Err(Refusal::Blocked {}));
    assert_eq!(plan(&FLAT, &[Box3::standing(Pos::new(2800, 0, 0), Pos::new(600, 1800, 600), 0)], 0), Ok(()));
    // 5 m wide: on a slope of 20% the corners lie 0.5 m above and below the middle.
    assert_eq!(plan(&Slope(20), &[], 0), Ok(()));
    assert_eq!(plan(&Slope(21), &[], 0), Err(Refusal::TooSteep {}));
    assert_eq!(plan(&Slope(70), &[], 1250), Ok(()));
    assert_eq!(plan(&Slope(71), &[], 1275), Err(Refusal::TooSteep {}));
}

#[test]
fn a_tower_ends_200_m_above_the_land() {
    let mut s = Site::new();
    let lodge = machine(&s.c, "foresters_lodge"); // 6 m high
    let mut y = 0;
    while let Ok(plan) = s.plan(&lodge, Pos::new(0, y, 0), 0) {
        s.commit(plan);
        y += 6000;
    }
    assert_eq!(y, 204_000);
}

#[test]
fn a_factory_on_two_floors() {
    let mut s = Site::new();
    let bench = machine(&s.c, "shaping_bench");
    let floor = structure(&s.c, "gravel_path"); // 4 x 0.1 x 4 m
    let low = s.put(bench.clone(), 0, 0, 0, 0);
    for (x, z) in [(-2000, -2000), (2000, -2000), (-2000, 2000), (2000, 2000)] {
        s.put(floor.clone(), x, 5000, z, 0);
    }
    let up = s.put(bench, 0, 5100, 0, 2);
    let side = [Pos::new(0, 1000, 4500), Pos::new(0, 6100, 4500)];
    assert_eq!(s.belt("belt_1", low, up, &side), Err(Refusal::TooSteep {}), "belts don't climb like that");
    let plan = s.belt("lift_1", low, up, &side).unwrap();
    assert_eq!(plan.length_mm, 1000 + 5100 + 1000);
    // Every started 2 m cost one plank and one rope.
    assert!(plan.cost.iter().all(|(_, n)| *n == 4) && plan.cost.len() == 2);
    let cost = plan.cost.clone();
    let lift = s.commit(plan);
    assert_eq!(s.b.removal(low), [low, lift]);
    assert_eq!(s.b.removal(lift), [lift]);
    assert_eq!(s.b.distance(&s.c, lift, Pos::new(0, 3000, 5500)), Some(1000));
    assert_eq!(s.b.distance(&s.c, low, Pos::new(3500, 100, 0)), Some(1000));
    assert_eq!(s.b.solid(lift), None);
    assert_eq!(s.b.port(&s.c, PortRef { entity: lift, port: 0 }), None);
    // Straight through the floors it doesn't go.
    let inner = [Pos::new(0, 1000, 3600), Pos::new(0, 6100, 3600)];
    assert_eq!(s.belt("lift_2", low, up, &inner), Err(Refusal::Blocked {}));

    let again = read(&s.c, &s.bytes()).unwrap();
    assert!(again.all().eq(s.b.all()));
    assert_eq!(s.b.remove(&s.c, lift), Some(cost));
    assert_eq!(s.b.removal(low), [low]);
    assert_eq!(s.b.remove(&s.c, lift), None);
    assert_eq!(s.b.removal(lift), []);
}

#[test]
fn belts_have_the_right_length_cost_and_ends() {
    let mut s = Site::new();
    let splitter = junction(&s.c, "splitter");
    let bench = machine(&s.c, "shaping_bench");
    let a = s.put(splitter.clone(), 0, 0, 0, 0);
    let b = s.put(bench.clone(), 0, 0, 20_000, 0);
    let out = |port| PortRef { entity: a, port };
    let into = s.port(b, PortKind::Belt, Flow::In);
    // Straight from the northern exit at z = 1 m to the entrance at 16.5 m.
    let straight = s.line("belt_1", out(2), into, &[]).unwrap();
    assert_eq!(straight.length_mm, 15_500);
    assert!(straight.cost.iter().all(|(_, n)| *n == 8));
    // Segments are rounded down one by one: root of 2 * 1000^2 is 1414.2.
    let bent = s.line("belt_1", out(2), into, &[Pos::new(1000, 1000, 2000)]).unwrap();
    assert_eq!(bent.length_mm, 1414 + 14_534);
    // Up at 65% is allowed, a little more is not.
    let hill = |y| s.line("belt_1", out(2), into, &[Pos::new(0, y, 8750)]).map(|_| ());
    assert_eq!(hill(1000 + 5037), Ok(()));
    assert_eq!(hill(1000 + 5038), Err(Refusal::TooSteep {}));
    // 50 m at most.
    let round = |x| s.line("belt_1", out(2), into, &[Pos::new(x, 1000, 8000)]).map(|p| p.length_mm);
    assert!(round(23_000).unwrap() > 47_000);
    assert_eq!(round(26_000), Err(Refusal::TooLong {}));
    // Wrong ends.
    let wrong = Err(Refusal::WrongPort {});
    assert_eq!(s.line("belt_1", into, out(2), &[]), wrong);
    assert_eq!(s.line("belt_1", out(0), into, &[]), wrong);
    assert_eq!(s.line("shaft_1", out(2), into, &[]), wrong);
    assert_eq!(s.line("belt_1", out(9), into, &[]), wrong);
    assert_eq!(s.line("belt_1", out(2), s.port(b, PortKind::Shaft, Flow::In), &[]), wrong);
    // Nonsense.
    let nothing = PortRef { entity: EntityId(999), port: 0 };
    assert_eq!(s.line("belt_1", nothing, into, &[]), Err(Refusal::NoSuchThing {}));
    assert_eq!(s.line("belt_1", out(2), out(2), &[]), Err(Refusal::Invalid {}));
    assert_eq!(s.line("belt_1", out(2), into, &[Pos::new(0, 1000, 1000)]), Err(Refusal::Invalid {}));
    assert_eq!(s.line("belt_1", out(2), into, &[Pos::new(0, 0, 5000); 33]), Err(Refusal::Invalid {}));
    for v in [i32::MIN, i32::MAX] {
        for p in [Pos::new(v, 0, 0), Pos::new(0, v, 0), Pos::new(0, 0, v)] {
            assert_eq!(s.line("belt_1", out(2), into, &[p]), Err(Refusal::NotPossibleHere {}));
        }
    }
    for id in ["pipe_1", "cart", "splitter"] {
        assert_eq!(s.line(id, out(2), into, &[]), Err(Refusal::NotPossibleHere {}));
    }
    // Something in the way, and the land.
    let low = [Pos::new(0, -501, 5000), Pos::new(0, -501, 12_000)];
    assert_eq!(s.line("belt_1", out(2), into, &low), Err(Refusal::Blocked {}));
    let c = s.put(splitter, 1500, 0, 8000, 0);
    assert_eq!(s.line("belt_1", out(2), into, &[]), Ok(straight), "1 m wide: it just touches");
    s.b.remove(&s.c, c);
    let near = junction(&s.c, "merger");
    s.put(near, 1499, 0, 8000, 0);
    assert_eq!(s.line("belt_1", out(2), into, &[]), Err(Refusal::Blocked {}));
}

#[test]
fn lines_stay_in_one_site_and_team() {
    let mut s = Site::new();
    let kind = junction(&s.c, "gearbox_1");
    let mut put = |team, site, x| {
        let pos = Pos::new(x, 0, 0);
        let plan = s.b.plan_block(&s.c, &FLAT, &[], team, site, &kind, pos, 0).unwrap();
        s.commit(plan)
    };
    let mine = put(US, HERE, 0);
    let there = put(US, SiteId(1), 10_000);
    let theirs = put(TeamId(2), HERE, -10_000);
    let next = put(US, HERE, 100_000);
    let port = |entity, port| PortRef { entity, port };
    assert_eq!(s.line("shaft_1", port(mine, 3), port(there, 1), &[]), Err(Refusal::AcrossSites {}));
    assert_eq!(s.line("shaft_1", port(mine, 1), port(theirs, 3), &[]), Err(Refusal::NotYours {}));
    // Shafts have no longest length in the content. They go around what is in the way.
    let round = [Pos::new(2000, 1000, 3000), Pos::new(98_000, 1000, 3000)];
    assert_eq!(s.line("shaft_1", port(mine, 3), port(next, 1), &[]), Err(Refusal::Blocked {}));
    let shaft = s.line("shaft_1", port(mine, 3), port(next, 1), &round).unwrap();
    assert_eq!(shaft.length_mm, 96_000 + 2 * 3162);
    assert_eq!(shaft.cost[0].1, 2 * 26, "2 planks for every started 4 m");
}

fn random_kind(c: &Content, rng: &mut Rng) -> BuildKind {
    let all = ["splitter", "merger", "gearbox_1"];
    match rng.below(4) {
        0 => BuildKind::Machine { id: ff_content::MachineId(rng.below(c.machines.len() as u64) as u16) },
        1 => junction(c, all[rng.below(3) as usize]),
        _ => BuildKind::Structure { id: ff_content::StructureId(rng.below(c.structures.len() as u64) as u16) },
    }
}

/// Fills a place with blocks and lines, taking some away again.
fn random_site(seed: u64, tries: u32) -> Site {
    let mut s = Site::new();
    let mut rng = Rng::new(seed, "random site");
    let ground = Slope(8);
    let mut last = EntityId(0);
    for i in 0..tries {
        let kind = random_kind(&s.c, &mut rng);
        let mut mm = |n: u64| (rng.below(n) as i32 - n as i32 / 2) * 500;
        let (x, z) = (mm(160), mm(160));
        let mut pos = Pos::new(x, ground.height(x, z) + 1000 + mm(4), z);
        if let Some(b) = s.b.solid(last).filter(|_| i % 3 == 0) {
            pos = Pos::new(b.low.x + mm(4), b.high.y, b.low.z);
        }
        let turn = rng.below(4) as u8;
        if let Ok(plan) = s.b.plan_block(&s.c, &ground, &[], US, HERE, &kind, pos, turn) {
            last = s.commit(plan);
        }
        let any = |rng: &mut Rng| PortRef { entity: EntityId(rng.below(80) as u32 + 1), port: rng.below(4) as u8 };
        for _ in 0..40 {
            let kind = ff_content::TransportId(rng.below(s.c.transports.len() as u64) as u16);
            let (from, to) = (any(&mut rng), any(&mut rng));
            if let Ok(plan) = s.b.plan_line(&s.c, &ground, US, kind, from, to, &[]) {
                s.commit(plan);
            }
        }
        if i % 17 == 0 {
            for e in s.b.removal(EntityId(rng.below(u64::from(s.next)) as u32)) {
                assert!(s.b.remove(&s.c, e).is_some());
            }
        }
    }
    s
}

#[test]
fn random_building_never_overlaps_and_the_grid_misses_nothing() {
    let s = random_site(5, 3000);
    let solid: Vec<Box3> = s.b.all().filter_map(|(e, _)| s.b.solid(e)).collect();
    let lines = s.b.all().filter(|(_, b)| matches!(b.shape, Shape::Line { .. })).count();
    assert!(solid.len() > 250 && lines > 20, "{} blocks, {lines} lines", solid.len());
    for (i, a) in solid.iter().enumerate() {
        assert!(solid[..i].iter().all(|b| !a.overlaps(b)), "{a:?}");
    }
    let mut rng = Rng::new(6, "areas");
    let again = read(&s.c, &s.bytes()).unwrap();
    for _ in 0..3000 {
        let mut p = || (rng.below(100_000) as i32 - 50_000) / [1, 1, 4][rng.below(3) as usize];
        let (a, b) = (Pos::new(p(), p() / 4, p()), Pos::new(p(), p() / 4, p()));
        let area = Box3 {
            low: Pos::new(a.x.min(b.x), a.y.min(b.y), a.z.min(b.z)),
            high: Pos::new(a.x.max(b.x), a.y.max(b.y), a.z.max(b.z)),
        };
        // `solid` is in the order of the ids, so this checks order and "once each" too.
        let slow: Vec<Box3> = solid.iter().filter(|b| b.overlaps(&area)).copied().collect();
        assert_eq!(boxes(&s.b, &area), slow);
        assert_eq!(boxes(&again, &area), slow);
    }
    let all = Box3 { low: Pos::new(i32::MIN, i32::MIN, i32::MIN), high: Pos::new(i32::MAX, i32::MAX, i32::MAX) };
    assert_eq!(boxes(&s.b, &all), solid);
}

#[test]
fn what_is_paid_comes_back_exactly() {
    let mut s = Site::new();
    let mut rng = Rng::new(8, "cost");
    let mut paid = vec![];
    for _ in 0..400 {
        let kind = random_kind(&s.c, &mut rng);
        let pos = Pos::new(rng.below(300_000) as i32 - 150_000, 0, rng.below(300_000) as i32 - 150_000);
        if let Ok(plan) = s.plan(&kind, pos, 0) {
            let cost = plan.cost.clone();
            paid.push((s.commit(plan), cost));
        }
    }
    assert!(paid.len() > 100);
    for (e, cost) in paid {
        assert_eq!(s.b.remove(&s.c, e), Some(cost));
    }
    assert_eq!(s.bytes(), [0]);
    let all = Box3 { low: Pos::new(i32::MIN, i32::MIN, i32::MIN), high: Pos::new(i32::MAX, i32::MAX, i32::MAX) };
    assert!(boxes(&s.b, &all).is_empty());
}

/// Does everything one can do with buildings from an unknown source.
fn use_it(c: &Content, mut b: Building) {
    let area = Box3::standing(Pos::new(0, 0, 0), Pos::new(50_000, 50_000, 50_000), 0);
    boxes(&b, &area);
    let ids: Vec<EntityId> = b.all().map(|(e, _)| e).collect();
    let end = PortRef { entity: ids.first().copied().unwrap_or_default(), port: 1 };
    for &entity in &ids {
        for port in [0, 1, 255] {
            b.port(c, PortRef { entity, port });
        }
        b.distance(c, entity, Pos::new(i32::MAX, i32::MIN, 0)).unwrap();
        for kind in ["belt_1", "lift_1", "shaft_1"].map(|k| c.find_transport(k).unwrap()) {
            let _ = b.plan_line(c, &FLAT, US, kind, end, PortRef { entity, port: 0 }, &[]);
        }
    }
    let _ = b.plan_block(c, &FLAT, &[], US, HERE, &machine(c, "hearth"), Pos::new(0, 0, 0), 0);
    for e in ids {
        assert!(b.removal(e).len() <= 1 + b.all().count());
        b.remove(c, e).unwrap();
    }
}

#[test]
fn damaged_bytes_never_panic() {
    let s = random_site(9, 90);
    let whole = s.bytes();
    assert!(s.b.all().any(|(_, b)| matches!(b.shape, Shape::Line { .. })));
    for n in 0..whole.len() {
        assert!(read(&s.c, &whole[..n]).is_err());
    }
    let mut rng = Rng::new(3, "damage");
    let (mut good, mut bad) = (0, 0);
    for _ in 0..8000 {
        let mut bytes = whole.clone();
        for _ in 0..1 + rng.below(3) {
            let at = rng.below(bytes.len() as u64) as usize;
            bytes[at] = rng.next_u64() as u8;
        }
        match read(&s.c, &bytes) {
            Ok(b) => {
                let mut out = vec![];
                b.write(&mut out);
                assert_eq!(out, bytes);
                use_it(&s.c, b);
                good += 1;
            }
            Err(_) => bad += 1,
        }
    }
    assert!(good > 100 && bad > 100, "{good} {bad}");
    for _ in 0..100_000 {
        let bytes: Vec<u8> = (0..rng.below(40)).map(|_| [0, 1, 1, 2, 3, 9, 200, 255][rng.below(8) as usize]).collect();
        if let Ok(b) = read(&s.c, &bytes) {
            use_it(&s.c, b);
        }
    }
}
