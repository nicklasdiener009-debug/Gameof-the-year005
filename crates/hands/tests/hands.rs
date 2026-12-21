use ff_api::{BuildKind, EntityId, Ground, PlayerCommand, PortRef};
use ff_base::Pos;
use ff_content::Content;
use ff_hands::*;
use std::path::Path;

struct Flat;
impl Ground for Flat {
    fn height(&self, _: i32, _: i32) -> i32 {
        0
    }
    fn inside(&self, _: i32, _: i32) -> bool {
        true
    }
}

fn content() -> Content {
    Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tools/content-format/example")).unwrap()
}

/// A look from `eye` to `at`, both in metres.
fn look(scene: &Scene, eye: [f64; 3], at: [f64; 3]) -> Look {
    let d: [f64; 3] = std::array::from_fn(|i| at[i] - eye[i]);
    let long = d.iter().map(|v| v * v).sum::<f64>().sqrt();
    let (eye, way) = (eye.map(|v| v * 1000.0), d.map(|v| v / long));
    Look { eye, way, hit: scene.aim(&Flat, eye, way, 40_000.0).expect("looks at something") }
}

/// Two machines in a row to the north, and which ports they have.
fn two_machines(c: &Content) -> (Scene, BuildKind, Pos) {
    let machine = c.machines.iter().position(|m| {
        let belt = |f| m.ports.iter().any(|p| p.kind == ff_content::PortKind::Belt && p.flow == f);
        belt(ff_content::Flow::In) && belt(ff_content::Flow::Out)
    });
    let kind = BuildKind::Machine { id: ff_content::MachineId(machine.expect("a crafter with belts") as u16) };
    let mut scene = Scene::default();
    let far = Pos::new(6000, 0, 20_000);
    scene.add(c, EntityId(1), What::Block { kind: kind.clone(), pos: Pos::default(), turn: 0 });
    scene.add(c, EntityId(2), What::Block { kind: kind.clone(), pos: far, turn: 0 });
    (scene, kind, far)
}

#[test]
fn a_block_lands_on_the_grid_and_turns() {
    let (c, scene) = (content(), Scene::default());
    let mut tool = Tool::default();
    let kind = BuildKind::Machine { id: ff_content::MachineId(0) };
    tool.choose(Some(Choice::Block(kind.clone())));
    for turn in 0..4u8 {
        let p = tool.propose(&c, &Flat, &scene, &look(&scene, [0.0, 1.7, 0.0], [3.3, 0.0, 7.8])).unwrap();
        let Some(PlayerCommand::Place { pos, turn: t, .. }) = p.command else { panic!("no place") };
        let size = c.machines[0].size;
        let (wide, deep) = if turn % 2 == 0 { (size.x, size.z) } else { (size.z, size.x) };
        assert_eq!(((pos.x - wide / 2) % 500, (pos.z - deep / 2) % 500, pos.y, t), (0, 0, 0, turn));
        tool.rotate(1);
    }
}

#[test]
fn a_block_goes_on_top_of_what_is_there() {
    let c = content();
    let (scene, kind, _) = two_machines(&c);
    let high = scene.get(EntityId(1)).unwrap().bounds.high.y;
    let mut tool = Tool::default();
    tool.choose(Some(Choice::Block(kind)));
    let up = f64::from(high) / 1000.0;
    let p = tool.propose(&c, &Flat, &scene, &look(&scene, [0.0, up + 4.0, -5.0], [0.0, up, 0.0])).unwrap();
    assert!(matches!(p.command, Some(PlayerCommand::Place { pos, .. }) if pos.y == high));
}

/// Clicking an exit and then an entrance gives a belt, and so does the other way round.
#[test]
fn a_belt_catches_ports_in_both_orders() {
    let c = content();
    let (mut scene, _, _) = two_machines(&c);
    let belt = c.transports.iter().position(|t| t.kind == ff_content::TransportKind::Belt).unwrap();
    let belt = ff_content::TransportId(belt as u16);
    let all = ff_api::Box3 { low: Pos::new(-50_000, -9, -50_000), high: Pos::new(50_000, 9_000, 50_000) };
    let free = scene.sockets(&all, ff_content::PortKind::Belt);
    let socket = |e, flow| *free.iter().find(|s| s.port.entity == EntityId(e) && s.flow == flow).unwrap();
    let (out, into) = (socket(1, ff_content::Flow::Out), socket(2, ff_content::Flow::In));
    let view = |scene: &Scene, s: &Socket| {
        let p = [s.pos.x, s.pos.y, s.pos.z].map(|v| f64::from(v) / 1000.0);
        let o = [f64::from(s.out.x), 0.0, f64::from(s.out.z)];
        look(scene, [p[0] + o[0] * 3.0, p[1] + 1.0, p[2] + o[2] * 3.0], [p[0], p[1], p[2]])
    };
    let mut made = vec![];
    for (first, second) in [(out, into), (into, out)] {
        let mut tool = Tool::default();
        tool.choose(Some(Choice::Line(belt)));
        let p = tool.propose(&c, &Flat, &scene, &view(&scene, &first)).unwrap();
        assert_eq!(tool.click(&p), None);
        let p = tool.propose(&c, &Flat, &scene, &view(&scene, &second)).unwrap();
        let Some(PlayerCommand::PlaceLine { from, to, via, .. }) = tool.click(&p) else { panic!("no belt") };
        assert_eq!((from, to), (out.port, into.port));
        let mut points = vec![out.pos];
        points.extend(&via);
        points.push(into.pos);
        for w in points.windows(2) {
            assert!((w[0].x == w[1].x) != (w[0].z == w[1].z), "runs along one axis: {points:?}");
        }
        // It leaves and arrives straight.
        assert_eq!((points[1].x - out.pos.x).signum(), out.out.x);
        assert_eq!((points[1].z - out.pos.z).signum(), out.out.z);
        made.push((from, to, via));
    }
    // A used port is not offered again.
    let (from, to, via) = made.remove(0);
    let mut points = vec![out.pos];
    points.extend(via);
    points.push(into.pos);
    scene.add(&c, EntityId(3), What::Line { kind: belt, from, to, points });
    let left = |scene: &Scene| scene.sockets(&all, ff_content::PortKind::Belt).len();
    assert_eq!(left(&scene), free.len() - 2);
    scene.remove(EntityId(3));
    assert_eq!(left(&scene), free.len());
}

#[test]
fn removing_marks_what_is_looked_at() {
    let c = content();
    let (mut scene, _, _) = two_machines(&c);
    let mut tool = Tool::default();
    tool.choose(Some(Choice::Remove));
    let p = tool.propose(&c, &Flat, &scene, &look(&scene, [0.0, 1.7, -9.0], [0.0, 1.0, 0.0])).unwrap();
    assert_eq!(p.command, Some(PlayerCommand::Remove { entity: EntityId(1) }));
    scene.remove(EntityId(1));
    scene.remove(EntityId(2));
    let far = look(&scene, [0.0, 1.7, -9.0], [0.0, 0.0, 0.0]);
    assert_eq!(tool.propose(&c, &Flat, &scene, &far), None);
}

#[test]
fn going_back_takes_one_step_at_a_time() {
    let c = content();
    let (scene, _, _) = two_machines(&c);
    let mut tool = Tool::default();
    let belt = c.transports.iter().position(|t| t.kind == ff_content::TransportKind::Belt).unwrap();
    tool.choose(Some(Choice::Line(ff_content::TransportId(belt as u16))));
    let s = scene.sockets(&scene.get(EntityId(1)).unwrap().bounds, ff_content::PortKind::Belt)[0];
    assert_eq!(s.port, PortRef { entity: EntityId(1), port: 0 });
    let from = Ghost::Line { kind: ff_content::TransportId(belt as u16), points: vec![s.pos], from: Some(s), to: None };
    tool.click(&Proposal { ghost: from, command: None });
    let p = tool.propose(&c, &Flat, &scene, &look(&scene, [-20.0, 1.7, -20.0], [-20.0, 0.0, -15.0])).unwrap();
    assert_eq!(tool.click(&p), None);
    assert!(tool.back() && tool.back() && tool.choice().is_some());
    assert!(tool.back() && tool.choice().is_none() && !tool.back());
}

/// Stairs, a wall and a floor each carry the next floor at the right height and edge.
#[test]
fn floors_join_stairs_walls_and_floors() {
    let mut c = content();
    let piece = |id: &str, x, y, z| {
        let mut s = content().structures[0].clone();
        (s.id, s.size) = (id.into(), Pos::new(x, y, z));
        s
    };
    c.structures =
        vec![piece("a_floor", 4000, 200, 4000), piece("b_stairs", 4000, 4000, 4000), piece("c_wall", 4000, 4000, 200)];
    let kind = |i| BuildKind::Structure { id: ff_content::StructureId(i) };
    let mut tool = Tool::default();
    tool.choose(Some(Choice::Block(kind(0))));
    let place = |what, turn, eye, at| {
        let mut scene = Scene::default();
        scene.add(&c, EntityId(1), What::Block { kind: kind(what), pos: Pos::default(), turn });
        match tool.propose(&c, &Flat, &scene, &look(&scene, eye, at)).unwrap().command {
            Some(PlayerCommand::Place { pos, .. }) => (pos.x, pos.y, pos.z),
            _ => panic!("no place"),
        }
    };
    assert_eq!(place(1, 0, [0.0, 1.7, -8.0], [0.0, 2.0, 0.0]), (0, 4000, 4000));
    assert_eq!(place(1, 1, [-8.0, 1.7, 0.0], [0.0, 2.0, 0.0]), (4000, 4000, 0));
    // From the south the floor reaches south and lies on the whole wall.
    assert_eq!(place(2, 0, [0.0, 1.7, -8.0], [0.0, 3.0, 0.0]), (0, 4000, -1900));
    assert_eq!(place(2, 0, [0.0, 1.7, 8.0], [0.0, 3.0, 0.0]), (0, 4000, 1900));
    assert_eq!(place(0, 0, [0.0, 2.0, 0.0], [0.3, 0.2, 1.5]), (0, 0, 4000));
    assert_eq!(place(0, 0, [0.0, 2.0, 0.0], [-1.5, 0.2, 1.0]), (-4000, 0, 0));
}
