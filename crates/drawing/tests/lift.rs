//! Goods ride through a lift on its trays, and are where the simulation has them at both ends.

use ff_drawing::{read, OnBelt, Row, Scene, Vec3, PERIOD, TICK};

/// As in `crates/world`.
const GAP: f32 = 0.6;

/// As the finished models have them, with fewer places on the wheel.
fn marks() -> String {
    let mut out = String::from(
        "model belt_1\nmodel lift_1\nmodel lift_1_foot\nport_belt_in_1 0 1 -1\nway_in_1_1 0 1 -0.9\n\
         way_in_1_2 0 1 -0.5093\nway_in_1_3 0 2 -0.5093\nmodel lift_1_head\nport_belt_out_1 0 1 1\n",
    );
    let mut way = vec![(0.0, -0.5093)];
    way.extend((0..=16).map(|i| {
        let (sin, cos) = (i as f32 / 16.0 * std::f32::consts::PI).sin_cos();
        (0.99 + 0.5093 * sin, -0.5093 * cos)
    }));
    way.extend([(1.0, 0.5093), (1.0, 0.9)]);
    for (i, (up, north)) in way.iter().enumerate() {
        out += &format!("way_out_1_{} 0 {up} {north}\n", i + 1);
    }
    out
}

struct Run {
    scene: Scene,
    goods: Vec<f32>,
    now: f64,
    length: f32,
    speed: f32,
    names: Vec<String>,
}

impl Run {
    fn new(points: &[[f32; 3]], speed: f32) -> Self {
        let models = read(&marks()).expect("readable");
        let names = models.iter().map(|m| m.name.clone()).collect();
        let mut scene = Scene::new(models);
        let points: Vec<Vec3> = points.iter().map(|p| Vec3::new(p[0], p[1], p[2])).collect();
        scene.build_lift(1, 1, &points, speed);
        scene.line_state(1, true);
        let length = points.windows(2).map(|p| (p[1] - p[0]).length()).sum();
        Self { scene, goods: vec![], now: 0.0, length, speed, names }
    }

    /// One tick of the simulation; gives where its goods are drawn, from the end to the start.
    fn tick(&mut self, open: bool, comes: bool) -> Vec<Vec3> {
        let step = self.speed * TICK as f32;
        let mut most = f32::MAX;
        if open && self.goods.first().is_some_and(|&g| g >= self.length - 1e-4) {
            self.goods.remove(0);
        }
        for g in &mut self.goods {
            *g = (*g + step).min(self.length).min(most).max(*g);
            most = *g - GAP;
        }
        if comes && most >= 0.0 {
            self.goods.push(0.0);
        }
        self.now += TICK;
        self.scene.tick(self.now);
        let goods: Vec<OnBelt> = self.goods.iter().map(|&at| OnBelt { good: 0, at }).collect();
        self.scene.line_goods(1, &goods);
        // Goods are shown one tick late.
        let shown = self.scene.frame(self.now + TICK);
        shown.get(&0).into_iter().flatten().map(|g| g.at).collect()
    }

    fn rows(&mut self) -> Vec<(String, Row)> {
        let all = self.scene.changes();
        all.iter().flat_map(|b| b.rows.iter().map(|r| (self.names[b.key.model as usize].clone(), *r))).collect()
    }
}

fn apart(a: f32) -> f32 {
    (a - a.round()).abs()
}

#[test]
fn goods_ride_on_trays_and_none_jumps() {
    let ways: [&[[f32; 3]]; 6] = [
        &[[5.0, 1.0, 5.0], [5.0, 5.0, 7.0]],
        &[[5.0, 1.0, 5.0], [11.0, 13.0, 5.0]],
        &[[5.0, 1.0, 5.0], [5.0, 1.0, 9.0], [9.0, 41.0, 9.0]],
        &[[5.0, 9.0, 5.0], [5.0, 1.0, 7.0]],
        &[[5.0, 13.0, 5.0], [5.0, 1.0, 12.0]],
        &[[5.0, 1.0, 5.0], [5.0, 7.5, 5.5]],
    ];
    for points in ways {
        for speed in [0.8, 1.333] {
            let mut run = Run::new(points, speed);
            let rows = run.rows();
            let foot = rows.iter().find(|r| r.0 == "lift_1_foot").expect("has a foot").1;
            let head = rows.iter().find(|r| r.0 == "lift_1_head").expect("has a head").1;
            let (first, last) = (points[0], points[points.len() - 1]);
            let mut before: Vec<Vec3> = vec![];
            let mut riding = 0;
            for n in 0..2400 {
                let gone = run.goods.first().is_some_and(|&g| g >= run.length - 1e-4);
                let now = run.tick(true, n % 7 != 0);
                assert_eq!(now.len(), run.goods.len());
                let old = &before[usize::from(gone)..];
                // The chain is less than twice as fast as the belt, and what fell behind may be 2.5 times as fast.
                let pace = (foot.data[1] * 4.0).abs();
                assert!(pace < 5.0 * speed, "{pace}");
                for (a, b) in old.iter().zip(&now) {
                    let step = (*b - *a).length();
                    assert!(step < 2.6 * pace * TICK as f32 + 0.03, "{points:?} {n}: {step}");
                }
                if gone {
                    let end = Vec3::new(last[0], last[1], last[2]);
                    assert!((before[0] - end).length() < 0.05, "{points:?} {n}: {:?}", before[0]);
                }
                if let Some(g) = now.last().filter(|_| run.goods.last() == Some(&0.0)) {
                    assert!((*g - Vec3::new(first[0], first[1], first[2])).length() < 0.3);
                }
                // In the shaft, on the side that rises, every good is level with a tray.
                let run_of_chain =
                    (f64::from(foot.data[0]) + f64::from(foot.data[1]) * (run.now.rem_euclid(PERIOD))) as f32 * 4.0;
                let stretch = (head.at.y - foot.at.y - 2.0) / (head.at.y - foot.at.y - 2.0).round().max(1.0);
                for g in now.iter().filter(|g| g.y > foot.at.y + 1.1 && g.y < head.at.y - 0.1) {
                    let up = g.y - foot.at.y;
                    let by_chain = if up > 2.0 { 2.0 + (up - 2.0) / stretch } else { up };
                    assert!(apart(by_chain - 0.64 - run_of_chain) < 0.02, "{points:?} {n}: {by_chain} {run_of_chain}");
                    riding += 1;
                }
                before = now;
            }
            assert!(riding > 500, "{points:?}: {riding}");
        }
    }
}

#[test]
fn a_blocked_lift_holds_its_goods_and_goes_on() {
    let mut run = Run::new(&[[5.0, 1.0, 5.0], [5.0, 7.0, 7.0]], 0.8);
    let mut before: Vec<Vec3> = vec![];
    for n in 0..3000 {
        let open = n % 1000 > 600;
        let gone = open && run.goods.first().is_some_and(|&g| g >= run.length - 1e-4);
        let moving = run.goods.len();
        let now = run.tick(open, true);
        for (a, b) in before[usize::from(gone)..].iter().zip(&now) {
            assert!((*b - *a).length() < 0.25, "{n} of {moving}: {a:?} {b:?}");
            assert!(b.y > a.y - 0.25);
        }
        // Two may share a tray, side by side, and no more lie in one place.
        for (i, a) in now.iter().enumerate() {
            assert!(now[i + 1..].iter().all(|b| (*b - *a).length() > 0.2), "{n}: {now:?}");
        }
        before = now;
    }
}

#[test]
fn a_tower_has_a_foot_a_head_and_whole_pieces_between() {
    let mut run = Run::new(&[[5.0, 1.0, 5.0], [5.0, 13.5, 12.0]], 0.8);
    let rows = run.rows();
    let of = |name: &str| rows.iter().filter(|r| r.0 == name).map(|r| r.1).collect::<Vec<_>>();
    let (foot, head, tower, belt) = (of("lift_1_foot"), of("lift_1_head"), of("lift_1"), of("belt_1"));
    assert_eq!((foot.len(), head.len(), tower.len(), belt.len()), (1, 1, 11, 5));
    assert!((foot[0].at - Vec3::new(5.0, 0.0, 11.0)).length() < 1e-4);
    assert!((head[0].at - Vec3::new(5.0, 12.5, 11.0)).length() < 1e-4);
    let long: f32 = tower.iter().map(|t| t.length).sum();
    assert!((long - 10.5).abs() < 1e-3);
    assert!(tower.iter().all(|t| t.data == foot[0].data && t.facing.rise > 1.5));
    assert!(belt[0].data[1] > 0.0 && (belt[0].at.z - 5.0).abs() < 1e-4);
    run.scene.remove(1);
    assert!(run.scene.changes().iter().all(|b| b.rows.is_empty()));
}
