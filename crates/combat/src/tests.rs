use crate::contact::{step, Contact, Kind, Pair};
use crate::maths::*;
use crate::strike::wound;
use crate::*;
use ff_base::Rng;
use ff_content::Content;
use std::path::Path;

fn rules() -> Rules {
    let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data");
    Rules::new(&Content::load(&folder).unwrap()).unwrap()
}

fn between(rng: &mut Rng, low: i64, high: i64) -> i64 {
    low + rng.below((high - low + 1) as u64) as i64
}

/// A hand that tears the blade around and presses anything.
fn wild(rng: &mut Rng, old: Input) -> Input {
    if rng.below(14) != 0 {
        return old;
    }
    Input {
        yaw: between(rng, -110_000, 110_000) as i32,
        pitch: between(rng, -70_000, 110_000) as i32,
        reach: between(rng, -1, 1) as i8,
        buttons: if rng.below(4) == 0 { rng.below(8) as u8 } else { POWER },
        left: between(rng, -100, 100) as i8,
        forward: between(rng, -20, 100) as i8,
        ..old
    }
}

fn facing(f: &[Fighter; 2], i: usize) -> i32 {
    atan2(f[1 - i].x - f[i].x, f[1 - i].z - f[i].z) as i32
}

/// Where the hand points for a place on the clock.
fn hand(side: i64) -> (i32, i32) {
    (((70_000 * sin(side)) >> 20) as i32, (30_000 + ((70_000 * cos(side)) >> 20)) as i32)
}

struct Struck {
    /// Steps from the commitment to the contact.
    after: i64,
    contact: Contact,
    fighters: [Fighter; 2],
}

/// The first one strikes once from `side`, the other guards at a place on the clock from a step on.
fn strike(side: i64, mm: i64, stab: bool, guard: Option<(i64, i64)>, then: impl Fn(&mut Input)) -> Option<Struck> {
    let r = rules();
    let mut f = [Fighter::new(&r, 0), Fighter::new(&r, 1)];
    (f[0].z, f[1].z) = (-mm * MM / 2, mm * MM / 2);
    let mut pair = Pair::default();
    let mut commit = None;
    for n in 0..150 {
        let (yaw, pitch) = hand(side);
        let buttons = if (30..34).contains(&n) { POWER } else { 0 };
        let mut a = Input { yaw, pitch, reach: i8::from(stab), buttons, ..Input::default() };
        let mut b = Input { yaw: 10_000, pitch: 55_000, face: 180_000, ..Input::default() };
        if let Some((place, raise)) = guard {
            (b.yaw, b.pitch) = hand(place);
            b.buttons = if n >= raise { BRACE } else { 0 };
        }
        if commit.is_some() {
            then(&mut a);
        }
        let mut out = vec![];
        step(&r, &mut f, &mut pair, &[a, b], None, &mut out);
        if commit.is_none() && f[0].phase == SWING {
            commit = Some(n);
        }
        if let Some(c) = out.into_iter().find(|c| c.by == 0 && matches!(c.kind, Kind::Hit | Kind::Block)) {
            return Some(Struck { after: n - commit?, contact: c, fighters: f });
        }
    }
    None
}

#[test]
fn angles() {
    for (angle, wanted) in [(0, 0), (30_000, Q / 2), (90_000, Q), (180_000, 0), (270_000, -Q), (-30_000, -Q / 2)] {
        assert!((sin(angle) - wanted).abs() < 20, "{angle}: {}", sin(angle));
    }
    for a in (-179_000..179_000).step_by(1931) {
        assert!(turn(atan2(sin(a), cos(a)), a).abs() <= 2, "{a}");
        assert!((hyp(sin(a), cos(a)) - Q).abs() < 40, "{a}");
    }
}

#[test]
fn a_strike_can_be_read_in_time() {
    let mut landed = 0;
    for side in (-150..=150).step_by(15) {
        for mm in [1000, 1150, 1300] {
            for stab in [false, true] {
                if let Some(s) = strike(side * 1000, mm, stab, None, |_| ()) {
                    landed += 1;
                    assert!(s.contact.kind == Kind::Hit && s.after >= 24, "side {side} at {mm}: {} steps", s.after);
                }
            }
        }
    }
    assert!(landed > 100, "{landed}");
}

#[test]
fn a_right_guard_always_holds_and_a_wrong_one_does_not() {
    let (mut held, mut open) = (0, 0);
    for side in (-150..=150).step_by(15) {
        for off in [-48, -25, 0, 25, 48, 90, 180] {
            for stab in [false, true] {
                let near = i64::abs(off) <= if stab { 38 } else { 48 };
                let place = turn(-side * 1000 + off * 1000, 0);
                for raise in [0, 55] {
                    let Some(s) = strike(side * 1000, 1150, stab, Some((place, raise)), |_| ()) else { continue };
                    if near {
                        assert!(s.contact.kind == Kind::Block, "side {side}, guard {off} beside it, thrust {stab}");
                        held += 1;
                    } else if off >= 90 {
                        assert!(s.contact.kind == Kind::Hit, "side {side}, guard {off} beside it, thrust {stab}");
                        open += 1;
                    }
                }
            }
        }
    }
    assert!(held > 250 && open > 100, "{held} {open}");
}

/// Whatever the hand does afterwards: the same side, nearly the same moment.
#[test]
fn a_committed_strike_cannot_change() {
    for side in [-120_000, -60_000, 0, 45_000, 90_000, 150_000] {
        let calm = strike(side, 1150, false, None, |_| ()).unwrap();
        for (yaw, pitch, buttons) in [(-100_000, -60_000, 0), (100_000, 100_000, POWER), (-100_000, 100_000, BRACE)] {
            let change = |i: &mut Input| (i.yaw, i.pitch, i.buttons) = (yaw, pitch, buttons);
            let guarded = strike(side, 1150, false, Some((turn(-side, 0), 0)), change).unwrap();
            assert!(guarded.contact.kind == Kind::Block && guarded.fighters[0].side == calm.fighters[0].side);
            if let Some(s) = strike(side, 1150, false, None, change) {
                assert!((s.after - calm.after).abs() <= 4 && s.fighters[0].side == calm.fighters[0].side, "{side}");
            }
        }
    }
}

#[test]
fn nobody_dies_from_one_blow() {
    let r = rules();
    for part in 0..7 {
        for (open, least) in [(100, 4), (r.strike.open_pct, 3)] {
            let mut f = Fighter::new(&r, 0);
            let damage = r.weapon.full_damage * r.part_pct[part] * open / 100;
            let mut blows = 0;
            while f.alive {
                wound(&r, &mut f, part, damage, v(Q, 0, 0));
                blows += 1;
            }
            assert!((least..=7).contains(&blows), "{part}: {blows}");
        }
    }
}

#[test]
fn a_swinging_hand_alone_wounds_nobody() {
    let r = rules();
    let mut touches = 0;
    for seed in 0..30 {
        let mut rng = Rng::new(seed, "swinging");
        let mut duel = Duel::new(&r);
        let mut input = [Input::default(); 2];
        for _ in 0..1500 {
            for (k, i) in input.iter_mut().enumerate() {
                *i = Input { face: facing(&duel.fighters, k), seen: u32::MAX, ..wild(&mut rng, *i) };
                i.buttons &= !POWER;
            }
            touches += duel.step(&r, &input).len();
        }
        assert_eq!(duel.fighters.map(|f| f.life), [r.life * 1000; 2]);
    }
    assert!(touches > 100, "{touches}");
}

#[test]
fn tapping_the_guard_never_parries() {
    let r = rules();
    let mut f = [Fighter::new(&r, 0), Fighter::new(&r, 1)];
    let (mut pair, mut fresh, mut was) = (Pair::default(), 0, false);
    for n in 0..600 {
        let tap = Input { yaw: 60_000, pitch: 40_000, buttons: if n % 12 < 6 { BRACE } else { 0 }, ..Input::default() };
        step(&r, &mut f, &mut pair, &[tap, Input { face: 180_000, ..Input::default() }], None, &mut vec![]);
        let is = (r.guard.up..=r.guard.parry).contains(&f[0].guard);
        fresh += i32::from(is && !was);
        was = is;
    }
    assert_eq!(fresh, 1, "only the first one, after a long rest");
}

/// On which side of the second blade the first one lies, if both really cross.
fn side(r: &Rules, f: &[Fighter; 2]) -> Option<bool> {
    let (a, b) = (f[0].pose(r), f[1].pose(r));
    let (s, t, p, q) = closest(a.hand, a.tip, b.hand, b.tip);
    let inside = 2000..63_000;
    if !inside.contains(&s) || !inside.contains(&t) {
        return None;
    }
    let (x, y) = ((a.tip - a.hand).unit(), (b.tip - b.hand).unit());
    let n = v((x.y * y.z - x.z * y.y) >> 20, (x.z * y.x - x.x * y.z) >> 20, (x.x * y.y - x.y * y.x) >> 20);
    (n.length() >= Q / 6).then(|| (p - q).dot(n) > 0)
}

#[test]
fn blades_and_bodies_are_solid() {
    let mut r = rules();
    // far wilder than the game allows
    r.weapon.accel *= 3;
    r.weapon.top_speed = 1200;
    let (mut in_body, mut in_blade, mut clashes, mut hits) = (0, 0, 0, 0);
    for seed in 0..60 {
        let mut rng = Rng::new(seed, "solid");
        let mut f = [Fighter::new(&r, 0), Fighter::new(&r, 1)];
        let (mut pair, mut input, mut last) = (Pair::default(), [Input::default(); 2], None);
        for n in 0..1800 {
            for (k, i) in input.iter_mut().enumerate() {
                *i = Input { face: facing(&f, k), ..wild(&mut rng, *i) };
                f[k].stamina = 100_000;
            }
            let mut out = vec![];
            step(&r, &mut f, &mut pair, &input, None, &mut out);
            clashes += out.iter().filter(|c| c.kind == Kind::Clash).count();
            hits += out.iter().filter(|c| c.kind == Kind::Hit).count();
            let pose = [f[0].pose(&r), f[1].pose(&r)];
            let (_, _, x, y) = closest(pose[0].hand, pose[0].tip, pose[1].hand, pose[1].tip);
            let gap = (x - y).length();
            in_blade = in_blade.max(r.contact.blade_gap * MM - gap);
            // changing side without coming apart first would be passing through
            if gap < 60 * MM {
                let now = side(&r, &f);
                assert!(last.is_none() || now.is_none() || last == now, "fight {seed} step {n}: blades passed through");
                last = now;
            } else {
                last = None;
            }
            for by in 0..2 {
                for part in 0..7 {
                    let (from, to, radius) = f[1 - by].part(&r, part);
                    let (_, _, x, y) = closest(pose[by].hand, pose[by].tip, from, to);
                    in_body = in_body.max((radius - r.contact.bite) * MM - (x - y).length());
                }
            }
        }
    }
    assert!(clashes > 250 && hits > 250, "{clashes} {hits}");
    assert!(in_blade < 25 * MM && in_body < 45 * MM, "{in_blade} {in_body}");
}

/// The bounds hold for any input, and the numbers never run away.
#[test]
fn any_input_is_harmless() {
    let r = rules();
    for seed in 0..12 {
        let mut rng = Rng::new(seed, "hostile");
        let mut duel = Duel::new(&r);
        for _ in 0..2000 {
            let before = duel.fighters;
            let input = [0, 1].map(|_| {
                let mut any = || rng.next_u64();
                Input {
                    seen: any() as u32,
                    yaw: any() as i32,
                    pitch: any() as i32,
                    face: any() as i32,
                    reach: any() as i8,
                    buttons: any() as u8,
                    left: any() as i8,
                    forward: any() as i8,
                }
            });
            duel.step(&r, &input);
            for (a, b) in before.iter().zip(&duel.fighters) {
                assert!(hyp(b.x - a.x, b.z - a.z) <= 140 * MM);
                // the arms' limits, and what a blade can turn further in a quarter of a step
                assert!(b.yaw.abs() <= 123_000 && (-83_000..=123_000).contains(&b.pitch), "{} {}", b.yaw, b.pitch);
                assert!(turn(b.body, a.body).abs() <= 4_100);
                assert!((0..=100_000).contains(&b.stamina) && b.life <= a.life && (FREE..=OPEN).contains(&b.phase));
                assert!(b.lift.abs() <= 300 * MM && b.reach.abs() <= 300 * MM);
            }
        }
    }
}

/// Two hands that strike and guard by a plan drawn from `seed`; each sees the other `late` steps late.
fn exchange(seed: u64, late: [u32; 2]) -> (Duel, Vec<Event>) {
    let r = rules();
    let mut rng = Rng::new(seed, "exchange");
    let mut duel = Duel::new(&r);
    let mut plan = [(0, 0, false); 2];
    let mut events = vec![];
    for n in 0..60 * 40 {
        let mut input = [Input::default(); 2];
        for (k, i) in input.iter_mut().enumerate() {
            if n >= plan[k].0 {
                plan[k] = (n + between(&mut rng, 25, 60), between(&mut rng, -150, 150) * 1000, rng.below(3) == 0);
            }
            let (until, place, guards) = plan[k];
            (i.yaw, i.pitch) = hand(place);
            i.buttons = if guards {
                BRACE
            } else if until - n > 22 {
                POWER
            } else {
                0
            };
            let f = &duel.fighters;
            i.face = facing(f, k);
            i.forward = if hyp(f[0].x - f[1].x, f[0].z - f[1].z) > 1200 * MM { 80 } else { 0 };
            i.seen = (duel.step + 1).saturating_sub(late[k]);
        }
        events.extend(duel.step(&r, &input));
    }
    (duel, events)
}

#[test]
fn same_start_same_fight() {
    let (a, seen) = exchange(3, [2, 9]);
    let (b, again) = exchange(3, [2, 9]);
    assert!(a.fighters == b.fighters && seen == again);
    assert!(exchange(4, [2, 9]).1 != seen);
    // The same on every computer. A changed rule or number changes this line, and nothing else may.
    let sum = seen.iter().fold(0u64, |sum, e| {
        [e.what as i64, i64::from(e.step), e.place.x, e.place.y, e.place.z, e.damage]
            .iter()
            .fold(sum, |sum, n| sum.wrapping_mul(1_000_003).wrapping_add(*n as u64))
    });
    assert_eq!((seen.len(), sum), (27, 17_435_766_035_237_100_633));
}

/// A guard that is up when the blow lands on the defender's own screen counts, also when the server heard of it late.
#[test]
fn a_late_guard_counts() {
    let r = rules();
    let fight = |late: u32| {
        let mut duel = Duel::new(&r);
        (duel.fighters[0].z, duel.fighters[1].z) = (-575 * MM, 575 * MM);
        let mut found = vec![];
        for n in 0..140u32 {
            let buttons = if (30..34).contains(&n) { POWER } else { 0 };
            let (yaw, pitch) = hand(0);
            let a = Input { yaw, pitch, buttons, seen: n + 1, ..Input::default() };
            // raised 12 steps before contact on their own screen, which runs `late` steps behind
            let raised = n >= 45 + 27 - 12 + late;
            let buttons = if raised { BRACE } else { 0 };
            let seen = (n + 1).saturating_sub(late);
            // until then the blade points elsewhere, so nothing is stopped by chance
            let (yaw, pitch) = if raised { (yaw, pitch) } else { (10_000, 55_000) };
            let b = Input { yaw, pitch, buttons, face: 180_000, seen, ..Input::default() };
            found.extend(
                duel.step(&r, &[a, b])
                    .into_iter()
                    .filter(|e| matches!(e.what, What::Wound | What::Block | What::Parry)),
            );
        }
        found.first().map(|e| e.what)
    };
    for late in 0..=r.net.wait_cap_steps as u32 {
        assert!(matches!(fight(late), Some(What::Block | What::Parry)), "{late} steps late");
    }
    assert_eq!(fight(r.net.wait_cap_steps as u32 + 14), Some(What::Wound), "nobody waits for ever");
}

/// What a blow leads to starts for both at the same step, whichever of the two has the slow connection.
#[test]
fn both_wait_equally() {
    let r = rules();
    for late in [[0, 10], [10, 0]] {
        let mut duel = Duel::new(&r);
        (duel.fighters[0].z, duel.fighters[1].z) = (-575 * MM, 575 * MM);
        duel.fighters.iter_mut().for_each(|f| f.stamina = 11_000);
        let (yaw, pitch) = hand(0);
        let (mut back, mut spent) = (None, None);
        for n in 0..140u32 {
            let buttons = if (30..34).contains(&n) { POWER } else { 0 };
            let a = Input { yaw, pitch, buttons, seen: (n + 1).saturating_sub(late[0]), ..Input::default() };
            let seen = (n + 1).saturating_sub(late[1]);
            let b = Input { yaw, pitch, buttons: BRACE, face: 180_000, seen, ..Input::default() };
            duel.step(&r, &[a, b]);
            if back.is_none() && duel.fighters[0].phase == RECOVER {
                back = Some(n);
            }
            if spent.is_none() && duel.fighters[1].phase == OPEN {
                spent = Some(n);
            }
        }
        assert!(back.is_some() && back == spent, "{late:?}: {back:?} {spent:?}");
    }
}
