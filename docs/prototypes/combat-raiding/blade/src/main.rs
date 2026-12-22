//! blade <group> [fights per number]. Groups: net, more, depth, builds, tiers, teams. Prints lines and appends them to results-<group>.json
use blade::{bot::*, core::*, data::*, net::*};
use serde_json::{json, Value};
fn seed(name: &str) -> u32 { name.bytes().fold(17u32, |a, b| mix(a, b as u32)) }
struct Lab { out: Vec<Value>, n: usize }
fn kit(d: &Data, w: &str) -> Kit { Kit { w: d.weapons[w].clone(), a: d.armour.sets["none"].clone(), dmg_pct: 100, soak_pct: 100 } }
fn pl(d: &Data, team: u8, skill: f64, rtt: f64) -> Player { Player { team, brain: Brain { skill, aim: Aim::Mixed }, kit: kit(d, "sword"), line: Line::new(rtt), hurt: None } }
const O: Opt = Opt { policy: Policy::HoldAll, limit: 60 * 240 };
impl Lab {
    fn run(&mut self, name: &str, d: &Data, ps: &[Player], o: &Opt) -> Cell {
        let seed = seed(name); let c = many(d, ps, self.n, seed, o); self.show(name, c)
    }
    fn show(&mut self, name: &str, c: Cell) -> Cell { let r = |x: f64| (x * 1000.).round() / 10.;
        println!("{name:44} {:5.1}% ±{:.1}  median {:4.1}s p90 {:5.1}  betrayed {:4.1}%  not seen {:4.1}%  wait {:3.0} ms  wounds {:.1} clashes {:.1} dodged {:.1}  first {:.0} two {:.0} timeout {:.1} friendly {:.1} left {:.1}", r(c.win), r(c.ci), c.med, c.p90, r(c.betrayed), r(c.free), c.hold, c.wounds, c.clashes, c.dodged, r(c.first), r(c.two), r(c.timeout), c.friendly, c.left);
        self.out.push(json!({"name": name, "fights": c.n, "win_pct": r(c.win), "ci": r(c.ci), "median_s": c.med, "p90_s": c.p90, "betrayed_pct": r(c.betrayed), "blocks_on_screen": c.seen, "blocked_unseen_pct": r(c.free), "wait_ms": c.hold.round(), "wounds": c.wounds, "friendly_wounds": c.friendly, "winners_left": c.left, "first_wound_wins_pct": r(c.first), "two_first_wins_pct": r(c.two), "timeout_pct": r(c.timeout), "wounds_by_part_pct": c.parts.map(r), "kills_by_part_then_blood_pct": c.kills.map(r), "hash": format!("{:016x}", c.hash)})); c
    }
}
fn main() {
    let a: Vec<String> = std::env::args().collect(); let g = a.get(1).map_or("net", |s| s); let n = a.get(2).map_or(2000, |x| x.parse().unwrap()); let d = Data::load(); let mut l = Lab { out: vec![], n }; let s = |r| pl(&d, 0, 0.5, r); let e = |r| pl(&d, 1, 0.5, r);
    match g {
        "net" => {
            for r in [30., 150.] { l.run(&format!("equal {r}/{r}"), &d, &[s(r), e(r)], &O); }
            for r in [80., 130., 150., 175., 200., 250.] { l.run(&format!("{r} against 30"), &d, &[s(r), e(30.)], &O); }
            for r in [80., 130., 200., 250.] { l.run(&format!("{r} against 30, no compensation"), &d, &[s(r), e(30.)], &Opt { policy: Policy::None, ..O }); }
            for r in [130., 200.] { l.run(&format!("{r} against 30, blocks only"), &d, &[s(r), e(30.)], &Opt { policy: Policy::HoldBlocks, ..O }); }
            for (r, q) in [(130., 0.02), (130., 0.05), (200., 0.05), (130., 0.10)] { let mut p = s(r); p.line.loss = q; l.run(&format!("{r} against 30, {}% lost", q * 100.), &d, &[p, e(30.)], &O); }
            for r in [30., 130., 200.] { let mut p = s(r); p.line.fake = true; l.run(&format!("fakes a long delay, really {r}"), &d, &[p, e(30.)], &O); }
            let mut p = s(30.); p.line.switch = true; l.run("cuts own line on and off", &d, &[p, e(30.)], &O);
            for g in [0.1, 0.2, 0.3, 0.5, 0.7, 1.0] { l.run(&format!("skill gap {g}"), &d, &[pl(&d, 0, 0.5 + g / 2., 30.), pl(&d, 1, 0.5 - g / 2., 30.)], &O); }
        }
        "more" => {
            for x in [50, 100] { let q = Data::with(&format!("network.extrapolate_ms={x}")); for r in [130., 200., 250.] { l.run(&format!("{r} against 30, enemy blade shown {x} ms ahead"), &q, &[s(r), e(30.)], &O); } l.run(&format!("equal 30/30, shown {x} ms ahead"), &q, &[s(30.), e(30.)], &O); }
            for c in [150, 260, 320] { let q = Data::with(&format!("network.hold_cap_ms={c}")); l.run(&format!("200 against 30, wait at most {c}"), &q, &[s(200.), e(30.)], &O); let mut p = s(30.); p.line.fake = true; l.run(&format!("fakes a long delay, wait at most {c}"), &q, &[p, e(30.)], &O); }
            for w in ["axe", "fists"] { let mut p = s(200.); let mut o = e(30.); p.kit = kit(&d, w); o.kit = kit(&d, w); l.run(&format!("200 against 30, both {w}"), &d, &[p, o], &O); }
        }
        "weapons" => { for w in [("axe", "sword"), ("fists", "sword"), ("fists", "axe")] { let mut p = s(30.); let mut o = e(30.); p.kit = kit(&d, w.0); o.kit = kit(&d, w.1); l.run(&format!("{} against {}", w.0, w.1), &d, &[p, o], &O); }
        }
        "aim" => { l.run("equal", &d, &[s(30.), e(30.)], &O); for (p, m) in [(0, "head"), (1, "chest"), (3, "sword arm"), (5, "left leg")] { let mut x = s(30.); x.brain.aim = Aim::Only(p); l.run(&format!("always the {m}"), &d, &[x, e(30.)], &O); } }
        "depth" => {
            let c = l.run("equal, no armour", &d, &[s(30.), e(30.)], &O); println!("   wounds {:?}\n   deaths {:?}", c.parts.map(|x| (x * 100.) as i32), c.kills.map(|x| (x * 100.) as i32));
            for a in ["none", "mail"] { for (p, m) in [(0, "head"), (1, "chest"), (2, "stomach"), (3, "sword arm"), (5, "left leg")] { let mut x = s(30.); let mut y = e(30.); x.brain.aim = Aim::Only(p); x.kit.a = d.armour.sets[a].clone(); y.kit.a = x.kit.a.clone(); l.run(&format!("always the {m}, armour {a}"), &d, &[x, y], &O); } }
            for (a, b) in [("mail", "none"), ("plate", "mail"), ("plate", "none"), ("plate", "plate")] { let mut x = s(30.); let mut y = e(30.); x.kit.a = d.armour.sets[a].clone(); y.kit.a = d.armour.sets[b].clone(); l.run(&format!("armour {a} against {b}"), &d, &[x, y], &O); }
            for (m, sec, bag) in [("at once", 1, [0u8; 8]), ("20 s, nothing to treat with", 20, [0; 8]), ("20 s, bandages", 20, [0, 5, 0, 0, 0, 0, 0, 0]), ("60 s, bandages, splint, salve", 60, [0, 6, 0, 2, 0, 4, 0, 0]), ("120 s, everything", 120, [0, 8, 0, 2, 2, 6, 0, 0])] {
                let ps = [s(30.), e(30.)]; let sd = seed(m); let recs = all(n, |i| { let mut q = 0; let f = loop { let r = fight(&d, &ps, mix(sd, (i * 8 + q) as u32), &O, None); if r.winner == 0 { break r.left[0] } q += 1; if q == 8 { break r.left[0] } };
                    let f = rest(&d, &ps[0].kit, &f, sec, &mut bag.clone()); let mut p = ps.clone(); if !f.alive { return Rec { winner: 1, first: -1, second: -1, ticks: 1, ..Default::default() } } p[0].hurt = Some(f); fight(&d, &p, mix(sd ^ 77, i as u32), &O, None) });
                l.show(&format!("second fight against a fresh enemy: {m}"), sum(&ps, n, recs)); }
        }
        "builds" => { for (w, b) in &d.builds { let mut all_b = vec![]; for (x, i) in &b.blades { for (y, j) in &b.grips { for (z, k) in &b.pommels { all_b.push((format!("{x} + {y} + {z}"), [x.clone(), y.clone(), z.clone()], d.weapons[w].with(i).with(j).with(k))); } } }
            let m = all_b.len(); let sd = seed(w); let pick = |i: usize| { let a = i % m; let mut r = Rng::new(mix(sd, i as u32)); let q = (a + 1 + r.int(m as u32 - 1) as usize) % m; (a, q) };
            let recs = all(n * m, |i| { let (a, q) = pick(i); let mut x = s(30.); let mut y = e(30.); x.kit.w = all_b[a].2.clone(); y.kit.w = all_b[q].2.clone(); fight(&d, &[x, y], mix(sd ^ 5, i as u32), &O, None).winner });
            let mut t = vec![(0.0, 0.0); m]; let mut part: std::collections::BTreeMap<String, (f64, f64)> = Default::default(); for (i, v) in recs { let v = match v { 0 => 1.0, 1 => 0.0, _ => 0.5 }; let (a, q) = pick(i); for (k, v) in [(a, v), (q, 1.0 - v)] { t[k].0 += v; t[k].1 += 1.0; for (j, x) in all_b[k].1.iter().enumerate() { let g = part.entry(format!("{} {x}", ["blade", "grip", "pommel"][j])).or_default(); g.0 += v; g.1 += 1.0; } } }
            let mut o: Vec<_> = (0..m).map(|i| (t[i].0 / t[i].1 * 100., 196. * (0.25 / t[i].1).sqrt(), all_b[i].0.clone())).collect(); o.sort_by(|a, b| b.0.total_cmp(&a.0)); println!("{w}"); for x in &o { println!("  {:5.1}% ±{:.1} {}", x.0, x.1, x.2); l.out.push(json!({"name": format!("{w}: {}", x.2), "win_pct": (x.0 * 10.).round() / 10., "ci": (x.1 * 10.).round() / 10.})); } for (k, g) in part { println!("  part {k}: {:.1}% ±{:.1}", g.0 / g.1 * 100., 196. * (0.25 / g.1).sqrt()); } } }
        "tiers" => { let t = |p: Player, n: &str| { let mut p = p; p.kit.dmg_pct = d.tiers[n].damage; p.kit.soak_pct = d.tiers[n].soak; p.kit.a = d.armour.sets["mail"].clone(); p }; let o = ["worn", "forged", "fine", "masterwork", "royal"];
            for i in 1..5 { l.run(&format!("{} against {}", o[i], o[i - 1]), &d, &[t(s(30.), o[i]), t(e(30.), o[i - 1])], &O); } l.run("royal against worn", &d, &[t(s(30.), "royal"), t(e(30.), "worn")], &O); for g in [0.3, 0.5, 0.7] { l.run(&format!("worn against royal, {g} more skill"), &d, &[t(pl(&d, 0, 0.5 + g / 2., 30.), "worn"), t(pl(&d, 1, 0.5 - g / 2., 30.), "royal")], &O); } }
        "teams" => { let tm = |a: &[f64], b: &[f64]| -> Vec<Player> { a.iter().map(|x| pl(&d, 0, *x, 30.)).chain(b.iter().map(|x| pl(&d, 1, *x, 30.))).collect() };
            for (m, a, b) in [("2 against 1", vec![0.5; 2], vec![0.5]), ("3 against 1", vec![0.5; 3], vec![0.5]), ("3 against 2", vec![0.5; 3], vec![0.5; 2]), ("4 against 2", vec![0.5; 4], vec![0.5; 2]), ("4 against 3", vec![0.5; 4], vec![0.5; 3]), ("2 against 2", vec![0.5; 2], vec![0.5; 2]), ("4 against 4", vec![0.5; 4], vec![0.5; 4]),
                ("1 against 2, 0.5 more skill", vec![0.75], vec![0.25; 2]), ("1 against 2, 0.8 more skill", vec![0.9], vec![0.1; 2]), ("2 against 2, 0.3 more skill", vec![0.65; 2], vec![0.35; 2]), ("4 against 4, 0.3 more skill", vec![0.65; 4], vec![0.35; 4]), ("2 against 3, 0.3 more skill", vec![0.65; 2], vec![0.35; 3])] { l.run(m, &d, &tm(&a, &b), &O); } }
        _ => panic!("unknown group"),
    }
    std::fs::write(format!("results-{g}.json"), serde_json::to_string_pretty(&l.out).unwrap()).unwrap();
}
