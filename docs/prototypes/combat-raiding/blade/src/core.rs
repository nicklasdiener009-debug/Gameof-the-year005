//! The fight itself: a pure step function on whole numbers. No clock, no randomness, no graphics.
//! Frame of a fighter: x forward, y left, z up. Positions in mm*480, blade angles in 1/100 degree*480,
//! so a speed per second is added exactly 480 times a second.
use crate::{data::*, math::*};
pub const U: i64 = 16; // length units per mm
pub const SUB: i64 = 480; // part-steps a second
pub const PARTS: usize = 7;
pub const NAMES: [&str; PARTS] = ["head", "chest", "stomach", "sword arm", "off arm", "left leg", "right leg"];

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Input { pub frame: i64, pub yaw: i64, pub pitch: i64, pub arm: i8, pub full: bool, pub guard: bool, pub fwd: i64, pub left: i64, pub face: i64, pub dodge: u32,
    /// treat a wound: item number + 1 (0 is none), body part, and who
    pub treat: (u8, u8, u8),
    /// which server tick of the enemy this input was looking at; filled in by the server from acknowledged packets, never by the client
    pub view: i64 }

/// What a fighter carries. `dmg_pct` and `soak_pct` hold the colour tier, `speed_pct` the swappable parts.
#[derive(Clone, Debug)]
pub struct Kit { pub w: Weapon, pub a: ArmourSet, pub dmg_pct: i64, pub soak_pct: i64 }

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Fighter {
    pub team: u8, pub alive: bool, pub x: i64, pub y: i64, pub vx: i64, pub vy: i64, pub face: i64,
    pub yaw: i64, pub pitch: i64, pub vyaw: i64, pub vpitch: i64, pub arm: i64, pub varm: i64, pub guard: i64, pub roll: i64,
    pub stam: i64, pub tired: i64, pub flinch: i64, pub dizzy: i64, pub dodge_t: i64, pub dodge_cd: i64, pub dodge_n: u32, pub ddx: i64, pub ddy: i64,
    pub hp: [i64; PARTS], pub cuts: [u8; PARTS], pub deep: [u8; PARTS], pub broken: [bool; PARTS], pub blood: i64,
    pub splint: [bool; PARTS], pub tied: [bool; PARTS], pub dirty: [bool; PARTS], pub salve: [i64; PARTS], pub cap: [i64; PARTS],
    pub treat_t: i64, pub poppy: i64, pub blur: i64, pub wine: i64, pub wine_wait: i64, pub drunk: i64,
    pub rearm: [i64; 8], pub input: Input, pub clash: i64,
}
#[derive(Clone, Copy, Debug, Default, PartialEq)] pub struct Seg { pub h: V, pub t: V }
#[derive(Clone, Copy, Debug, PartialEq)] pub struct Hit { pub at: i64, pub att: usize, pub def: usize, pub part: usize, pub place: i64, pub cut: i64, pub thrust: i64, pub seg: Seg, pub vy: i64, pub vp: i64 }
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Event { Clash { a: usize, b: usize, speed: i64 }, Touch(Hit), Wound { hit: Hit, dmg: i64 }, LateBlock(Hit), LateDodge(Hit), Dead { who: usize, by: usize }, Treated { by: usize, on: usize, item: u8, part: u8 } }
#[derive(Clone)] pub struct State { pub t: i64, pub f: Vec<Fighter>, pub pend: Vec<Hit>, pub ev: Vec<Event> }

/// weapon numbers in fixed form
#[inline] fn mul(a: i64, pct: i64) -> i64 { a * pct / 100 }

pub fn fighter(d: &Data, team: u8, x_mm: i64, y_mm: i64, face: i64) -> Fighter {
    let mut hp = [0; PARTS]; for i in 0..PARTS { hp[i] = d.part(i).health * 1000; }
    Fighter { team, alive: true, x: x_mm * SUB, y: y_mm * SUB, vx: 0, vy: 0, face, yaw: 0, pitch: 1500 * SUB, vyaw: 0, vpitch: 0, arm: d.control.arm_normal * SUB, varm: 0, guard: 1000, roll: 0,
        stam: d.stamina.max * 1000, tired: 0, flinch: 0, dizzy: 0, dodge_t: 0, dodge_cd: 0, dodge_n: 0, ddx: 0, ddy: 0, hp, cuts: [0; PARTS], deep: [0; PARTS], broken: [false; PARTS], blood: d.wounds.blood * 1000,
        splint: [false; PARTS], tied: [false; PARTS], dirty: [false; PARTS], salve: [0; PARTS], cap: hp, treat_t: 0, poppy: 0, blur: 0, wine: 0, wine_wait: 0, drunk: 0, rearm: [0; 8], input: Input { pitch: 1500, guard: true, face, ..Default::default() }, clash: -1000 }
}
pub fn dir(yaw: i64, pitch: i64) -> V { let c = cos(pitch); [c * cos(yaw) / Q, c * sin(yaw) / Q, sin(pitch)] }
fn world(f: &Fighter, v: V) -> V { let (c, s) = (cos(f.face), sin(f.face)); [f.x * U / SUB + (v[0] * c - v[1] * s) / Q, f.y * U / SUB + (v[0] * s + v[1] * c) / Q, v[2]] }
pub fn to_local(f: &Fighter, p: V) -> V { let (c, s) = (cos(f.face), sin(f.face)); let (x, y) = (p[0] - f.x * U / SUB, p[1] - f.y * U / SUB); [(x * c + y * s) / Q, (-x * s + y * c) / Q, p[2]] }
pub const SHOULDER: i64 = 1400 * U;
/// the blade in the world: from the hand to the tip
pub fn blade(d: &Data, k: &Kit, f: &Fighter) -> Seg { blade_at(d, k, f, f.yaw / SUB, f.pitch / SUB) }
pub fn blade_at(d: &Data, k: &Kit, f: &Fighter, yaw: i64, pitch: i64) -> Seg {
    let l = k.w.length * U; let s = [0, 0, SHOULDER]; let n = dir(yaw, pitch);
    let h = along(s, n, f.arm * U / SUB); let t = along(h, n, l);
    let (mut a, mut b) = (h, t);
    if f.guard > 0 { // the guard lies across the steered direction
        let (left, up) = ([-sin(yaw), cos(yaw), 0], [-sin(pitch) * cos(yaw) / Q, -sin(pitch) * sin(yaw) / Q, cos(pitch)]);
        let (cr, sr) = (cos(f.roll), sin(f.roll)); let tv = [(left[0] * cr + up[0] * sr) / Q, (left[1] * cr + up[1] * sr) / Q, (left[2] * cr + up[2] * sr) / Q];
        let l = k.w.guard_length * U; let c = along(s, n, d.control.guard_center * U); let (gh, gt) = (along(c, tv, -l * 38 / 100), along(c, tv, l * 62 / 100));
        a = lerp(h, gh, f.guard, 1000); b = lerp(t, gt, f.guard, 1000);
    }
    Seg { h: world(f, a), t: world(f, b) }
}
/// centre line and radius of a body part
pub fn capsule(f: &Fighter, hand: V, i: usize) -> (V, V, i64) {
    let m = |x: i64, y: i64, z: i64| world(f, [x * U, y * U, z * U]);
    match i { 0 => (m(0, 0, 1580), m(0, 0, 1680), 92 * U), 1 => (m(0, 0, 1190), m(0, 0, 1400), 165 * U), 2 => (m(0, 0, 930), m(0, 0, 1120), 155 * U),
        3 => { let s = m(0, -210, 1400); (s, lerp(s, hand, 80, 100), 50 * U) } 4 => { let s = m(0, 210, 1400); (s, m(230, 130, 1130), 50 * U) }
        5 => (m(0, 110, 80), m(0, 100, 840), 80 * U), _ => (m(0, -110, 80), m(0, -100, 840), 80 * U) }
}
/// how well one limb works, in percent
pub fn limb(d: &Data, f: &Fighter, i: usize) -> i64 {
    let w = &d.wounds; let (worst, ruined) = if i < 5 { (w.arm_weakest_pct, w.ruined_arm_pct) } else { (w.leg_slowest_pct, w.ruined_leg_pct) };
    let mut p = if f.hp[i] <= 0 { if f.splint[i] { w.splinted_ruined_pct } else { ruined } } else { worst + (100 - worst) * f.hp[i] / (d.part(i).health * 1000) };
    if f.broken[i] { p = p.min(if f.splint[i] { w.splinted_broken_pct } else { w.broken_pct }) } if f.tied[i] { p = p.min(w.tourniquet_pct) } if f.poppy > 0 { p = p.max(d.treatment.poppy_floor_pct) } p
}
pub fn arm_pct(d: &Data, k: &Kit, f: &Fighter) -> i64 { let (m, o) = (limb(d, f, 3), limb(d, f, 4)); if k.w.two_hands { (m * 6 + o * 4) / 10 } else { (m * 9 + o) / 10 } }
pub fn leg_pct(d: &Data, f: &Fighter) -> i64 { let (a, b) = (limb(d, f, 5), limb(d, f, 6)); (a.min(b) * 7 + a.max(b) * 3) / 10 }
/// how much a player's hand and view shake, in percent of normal
pub fn shake_pct(d: &Data, f: &Fighter) -> i64 { let t = &d.treatment; (if f.dizzy > 0 { 300 } else { 100 }) * (if f.blur > 0 && f.poppy == 0 { t.blur_shake_pct } else { 100 }) / 100 * (if f.drunk > 0 { t.drunk_shake_pct } else { 100 }) / 100 }
fn blood_pct(d: &Data, f: &Fighter) -> i64 { let w = &d.wounds; let b = f.blood / 1000; if b >= w.blood_weak_from { 100 } else { w.blood_weakest_pct + (100 - w.blood_weakest_pct) * b / w.blood_weak_from } }
pub fn strength(d: &Data, k: &Kit, f: &Fighter) -> i64 { // percent
    let e = d.stamina.empty_strength_pct; let s = e + (100 - e) * f.stam / (d.stamina.max * 1000);
    let mut p = mul(mul(mul(if f.input.full || f.input.guard { 100 } else { d.control.soft_strength_pct }, s), arm_pct(d, k, f)), blood_pct(d, f));
    p = mul(p, k.a.swing_pct); if f.flinch > 0 { p = mul(p, if f.wine > 0 { (100 + d.contact.flinch_pct) / 2 } else { d.contact.flinch_pct }) } p.max(5)
}
/// once per tick: timers, stamina, walking speed
pub fn pre(d: &Data, k: &Kit, f: &mut Fighter) {
    let hz = d.tick_hz; let i = f.input; let c = &d.control;
    for t in [&mut f.flinch, &mut f.dizzy, &mut f.dodge_cd, &mut f.poppy, &mut f.blur, &mut f.wine, &mut f.wine_wait, &mut f.drunk] { *t = (*t - 1).max(0); }
    for t in f.rearm.iter_mut() { *t = (*t - 1).max(0); }
    let turn = wrap(i.face - f.face).clamp(-c.body_turn / hz, c.body_turn / hz); f.face = wrap(f.face + turn);
    let err = (i.yaw - f.yaw / SUB).abs().max((i.pitch - f.pitch / SUB).abs());
    if i.full && !i.guard && err > d.stamina.drain_min_error { f.stam -= mul(d.stamina.drain_per_s * 1000 / hz, k.w.stamina_pct); f.tired = d.ticks(d.stamina.regen_wait_ms); }
    else if f.tired > 0 { f.tired -= 1 } else {
        let w = &d.wounds; let chest = w.chest_regen_worst_pct + (100 - w.chest_regen_worst_pct) * f.hp[1].max(0) / (d.parts.chest.health * 1000); f.stam += mul(d.stamina.regen_per_s * 1000 / hz, chest); }
    f.stam = f.stam.clamp(0, d.stamina.max * 1000);
    let m = &d.mv; let sp = mul(mul(mul(leg_pct(d, f), k.a.move_pct), k.w.walk_pct), if f.treat_t > 0 { d.treatment.walk_pct } else { 100 });
    if i.dodge != f.dodge_n { f.dodge_n = i.dodge; if f.dodge_cd == 0 && f.stam >= m.dodge_stamina * 1000 && f.hp[5] > 0 && f.hp[6] > 0 && (i.fwd != 0 || i.left != 0) {
        f.stam -= m.dodge_stamina * 1000; f.dodge_t = d.ticks(m.dodge_ms); f.dodge_cd = d.ticks(m.dodge_cooldown_ms); let l = isqrt(i.fwd * i.fwd + i.left * i.left).max(1);
        let (a, b) = (m.dodge_speed * i.fwd / l, m.dodge_speed * i.left / l); f.ddx = mul((a * cos(f.face) - b * sin(f.face)) / Q, sp); f.ddy = mul((a * sin(f.face) + b * cos(f.face)) / Q, sp); } }
    if f.dodge_t > 0 { f.dodge_t -= 1; f.vx = f.ddx; f.vy = f.ddy; }
    else {
        let fw = i.fwd.clamp(-100, 100) * if i.fwd > 0 { m.forward } else { m.back } / 100; let le = i.left.clamp(-100, 100) * m.side / 100;
        let (wx, wy) = (mul((fw * cos(f.face) - le * sin(f.face)) / Q, sp), mul((fw * sin(f.face) + le * cos(f.face)) / Q, sp));
        let (dx, dy) = (wx - f.vx, wy - f.vy); let l = isqrt(dx * dx + dy * dy); let a = m.accel / hz; if l <= a { f.vx = wx; f.vy = wy } else { f.vx += dx * a / l; f.vy += dy * a / l }
    }
}
/// one part-step of a blade and body on their own; also used by the client to show its own blade at once
/// all part-steps of one tick, without anything in the way
pub fn alone(d: &Data, k: &Kit, f: &mut Fighter) { pre(d, k, f); let p = plan(d, k, f); for _ in 0..d.part_steps { motion(d, k, f, p) } }
/// strength and wanted roll of the guard, fixed for one tick
pub fn plan(d: &Data, k: &Kit, f: &Fighter) -> (i64, i64) {
    let (a, b) = (f.yaw / SUB, f.pitch / SUB - d.control.guard_pitch_zero); (strength(d, k, f), if a.abs().max(b.abs()) < 500 { f.roll } else { atan2(-a, b) })
}
pub fn motion(d: &Data, k: &Kit, f: &mut Fighter, (p, lie): (i64, i64)) {
    let c = &d.control; let i = f.input;
    let (mut acc, mut top) = (mul(k.w.accel, p), mul(k.w.top, 40 + p * 60 / 100)); if i.guard { acc = mul(acc, c.guard_accel_pct); top = mul(top, c.guard_top_pct); }
    let ey = i.yaw.clamp(-c.yaw_limit, c.yaw_limit) * SUB - f.yaw; let ep = i.pitch.clamp(c.pitch_min, c.pitch_max) * SUB - f.pitch; let e = isqrt(ey / 16 * (ey / 16) + ep / 16 * (ep / 16)) * 16; // *480
    let brake = mul(acc, c.brake_pct); let want = top.min(isqrt(2 * brake * (e / SUB)));
    let (wy, wp) = if e == 0 { (0, 0) } else { ((ey as i128 * want as i128 / e as i128) as i64, (ep as i128 * want as i128 / e as i128) as i64) };
    let (dy, dp) = (wy - f.vyaw, wp - f.vpitch); let l = isqrt(dy * dy + dp * dp);
    let slowing = (f.vyaw * dy + f.vpitch * dp) < 0; let a = if slowing { brake } else { acc } / SUB;
    if l <= a { f.vyaw = wy; f.vpitch = wp } else { f.vyaw += dy * a / l; f.vpitch += dp * a / l }
    f.yaw += f.vyaw; f.pitch += f.vpitch;
    let (hy, lo, hi) = ((c.yaw_limit + 1500) * SUB, (c.pitch_min - 1000) * SUB, (c.pitch_max + 1000) * SUB); // the arm goes no further, however hard the push
    if f.yaw.abs() > hy { f.yaw = f.yaw.clamp(-hy, hy); f.vyaw = 0 } if f.pitch < lo || f.pitch > hi { f.pitch = f.pitch.clamp(lo, hi); f.vpitch = 0 }
    let goal = match i.arm { -1 => c.arm_back, 0 => c.arm_normal, _ => c.arm_thrust } * k.w.arm / 100; let aa = mul(c.arm_accel, p * 100 / k.w.inertia.max(60)); let ed = goal * SUB - f.arm; let wv = c.arm_speed.min(isqrt(2 * aa * 2 * (ed.abs() / SUB))) * ed.signum();
    f.varm += (wv - f.varm).clamp(-aa / SUB, aa / SUB); f.arm += f.varm;
    let g = 1000 * 1000 / SUB / c.guard_turn_ms; f.guard = if i.guard { (f.guard + g).min(1000) } else { (f.guard - g).max(0) };
    f.roll = wrap(f.roll + wrap(lie - f.roll).clamp(-c.roll_speed / SUB, c.roll_speed / SUB));
    f.x += f.vx; f.y += f.vy;
}
fn near(a: &Fighter, b: &Fighter, mm: i64) -> bool { let (x, y) = ((a.x - b.x) / SUB, (a.y - b.y) / SUB); x * x + y * y < mm * mm }
fn place(s: &Seg, u: i64) -> V { lerp(s.h, s.t, u, 1000) }
/// how the point at `u` moves (1/16 mm) when the blade turns one degree
fn lever(d: &Data, k: &Kit, f: &Fighter, u: i64, n: V, nl: i64) -> (i64, i64) {
    let (y, p) = (f.yaw / SUB, f.pitch / SUB); let o = place(&blade_at(d, k, f, y, p), u);
    (dot(sub(place(&blade_at(d, k, f, y + 100, p), u), o), n) / nl, dot(sub(place(&blade_at(d, k, f, y, p + 100), u), o), n) / nl)
}
/// do two blades cross while they go from (a0,b0) to (a1,b1)?
pub fn cross(a0: &Seg, a1: &Seg, b0: &Seg, b1: &Seg, reach: i64) -> bool {
    (1..=6).any(|i| closest(lerp(a0.h, a1.h, i, 6), lerp(a0.t, a1.t, i, 6), lerp(b0.h, b1.h, i, 6), lerp(b0.t, b1.t, i, 6)).0 < reach * reach)
}
pub fn touch(d: &Data, kd: &Kit, f: &Fighter, s: &Seg, slack: i64) -> Option<(usize, i64, i64)> {
    let (cx, cy) = (f.x * U / SUB, f.y * U / SUB); let (dd, _, _) = closest(s.h, s.t, [cx, cy, 0], [cx, cy, 1700 * U]); if dd > (760 * U) * (760 * U) { return None }
    let hand = blade(d, kd, f).h; let mut best: Option<(i64, usize, i64, i64)> = None;
    for i in 0..PARTS { let (p, q, r) = capsule(f, hand, i); let (d2, u, v) = closest(s.h, s.t, p, q); let r = r + slack; if d2 < r * r { let g = isqrt(d2) - r; if best.map_or(true, |b| g < b.0) { best = Some((g, i, u, v)); } } }
    best.map(|b| (b.1, b.2, b.3))
}
/// One tick of the server. `kits` never change during a fight.
/// Hits only touch here; `settle` decides them once the defender's delay has passed.
pub fn step(d: &Data, kits: &[Kit], s: &State, inputs: &[Option<Input>]) -> State {
    let mut s = State { t: s.t + 1, f: s.f.clone(), pend: s.pend.clone(), ev: vec![] }; let n = s.f.len(); let c = &d.contact;
    for i in 0..n { if !s.f[i].alive { continue } if let Some(x) = inputs[i] { s.f[i].input = x } pre(d, &kits[i], &mut s.f[i]); }
    let pw: Vec<(i64, i64)> = (0..n).map(|i| plan(d, &kits[i], &s.f[i])).collect(); let mut seg: Vec<Seg> = (0..n).map(|i| blade(d, &kits[i], &s.f[i])).collect();
    // which pairs can meet at all during this tick? The rest skips the exact tests.
    let far: Vec<i64> = (0..n).map(|i| { let f = &s.f[i]; let i = &f.input; let v = f.vyaw.abs().max(f.vpitch.abs()) + 4500; v * 3 / 60 / 6 + f.vx.abs().max(f.vy.abs()) / 40 + 40 + f.varm.abs() / 60 + if (f.guard > 0) != i.guard || (f.guard > 0 && f.guard < 1000) { 260 } else { 0 } + if f.guard > 0 { d.control.roll_speed / 60 * 12 / 1000 * 10 / 10 } else { 0 } }).collect();
    let mut bb = [[false; 8]; 8]; let mut hb = [[false; 8]; 8];
    for i in 0..n { for j in 0..n { if i != j && s.f[i].alive && s.f[j].alive { let m = (far[i] + far[j] + 60) * U;
        if i < j { bb[i][j] = closest(seg[i].h, seg[i].t, seg[j].h, seg[j].t).0 < m * m }
        let (cx, cy) = (s.f[j].x * U / SUB, s.f[j].y * U / SUB); let m = (far[i] + far[j] + 760) * U; hb[i][j] = closest(seg[i].h, seg[i].t, [cx, cy, 0], [cx, cy, 1700 * U]).0 < m * m; } } }
    for _ in 0..d.part_steps {
        let old = s.f.clone(); let was = seg.clone();
        for i in 0..n { if s.f[i].alive { motion(d, &kits[i], &mut s.f[i], pw[i]); } }
        for i in 0..n { for j in i + 1..n { if s.f[i].alive && s.f[j].alive && near(&s.f[i], &s.f[j], d.mv.min_gap) { // bodies don't overlap
            let (a, b) = (s.f[i], s.f[j]); let (x, y) = ((b.x - a.x) / SUB, (b.y - a.y) / SUB); let l = isqrt(x * x + y * y).max(1); let g = (d.mv.min_gap - l) * SUB / 2;
            s.f[i].x -= x * g / l; s.f[i].y -= y * g / l; s.f[j].x += x * g / l; s.f[j].y += y * g / l; } } }
        for i in 0..n { if s.f[i].alive { seg[i] = blade(d, &kits[i], &s.f[i]); } }
        let mut back = [false; 8];
        for i in 0..n { for j in i + 1..n { // blade against blade
            if !bb[i][j] { continue }
            let th = c.thickness * U; let (d2, u, v) = closest(seg[i].h, seg[i].t, seg[j].h, seg[j].t); if d2 >= th * th { continue } let (_, v2, u2) = closest(seg[j].h, seg[j].t, seg[i].h, seg[i].t); let (u, v) = ((u + u2) / 2, (v + v2) / 2); // the same whoever comes first
            let mut nv = sub(place(&seg[j], v), place(&seg[i], u)); let before = sub(place(&was[j], v), place(&was[i], u));
            if dot(nv, before) < 0 || dot(nv, nv) < 25 { nv = before } let nl = len(nv).max(1);
            let close = dot(sub(before, sub(place(&seg[j], v), place(&seg[i], u))), nv) / nl * SUB / U; // mm/s
            if close <= 0 { continue }
            let (ay, ap) = lever(d, &kits[i], &old[i], u, nv, nl); let (by, bp) = lever(d, &kits[j], &old[j], v, nv, nl);
            let ine = |x: usize| { let f = &s.f[x]; kits[x].w.inertia * (100 + (d.control.guard_inertia_pct - 100) * f.guard / 1000 * arm_pct(d, &kits[x], f) / 100) };
            let (ia, ib) = (ine(i), ine(j)); let ka = (ay * ay + ap * ap) * 1000 / ia; let kb = (by * by + bp * bp) * 1000 / ib; let sum = (ka + kb).max(1);
            // lever in 1/16 mm per degree; speeds in 1/100 degree per second
            let j0 = close * U * 100 * (100 + c.bounce_pct) / 100; // wanted change along the push
            let turn = |l: i64, ine: i64| (j0 as i128 * l as i128 * 1000 / ine as i128 / sum as i128) as i64;
            let (da, dp) = (turn(ay, ia), turn(ap, ia)); let (ea, ep) = (turn(by, ib), turn(bp, ib)); let cap = |x: i64| x.clamp(-90000, 90000);
            { let f = &mut s.f[i]; f.vyaw -= cap(da); f.vpitch -= cap(dp); f.stam = (f.stam - isqrt(da * da + dp * dp).min(60000) * d.stamina.stop_600dps * 1000 / 60000).max(0); }
            { let f = &mut s.f[j]; f.vyaw += cap(ea); f.vpitch += cap(ep); f.stam = (f.stam - isqrt(ea * ea + ep * ep).min(60000) * d.stamina.stop_600dps * 1000 / 60000).max(0); }
            back[i] = true; back[j] = true;
            if close > c.caught_blow_min { s.f[i].clash = s.t; s.f[j].clash = s.t; s.ev.push(Event::Clash { a: i, b: j, speed: close }); }
        } }
        for i in 0..n { if back[i] { let (vy, vp) = (s.f[i].vyaw, s.f[i].vpitch); s.f[i].yaw = old[i].yaw; s.f[i].pitch = old[i].pitch; s.f[i].arm = old[i].arm; s.f[i].varm = 0; s.f[i].guard = old[i].guard; s.f[i].roll = old[i].roll; s.f[i].vyaw = vy; s.f[i].vpitch = vp; seg[i] = blade(d, &kits[i], &s.f[i]); } }
        // blade against body: first find every touch, then act, so that nobody is served before the other
        let mut found: Vec<(usize, usize, usize, i64, i64, Seg, bool)> = vec![];
        for i in 0..n { for j in 0..n { if hb[i][j] { if let Some((p, u, v)) = touch(d, &kits[j], &s.f[j], &seg[i], 0) { found.push((i, j, p, u, v, seg[i], s.f[i].guard < 500)); } } } }
        let speed: Vec<(i64, i64)> = s.f.iter().map(|f| (f.vyaw, f.vpitch)).collect();
        for (i, j, part, u, v, sg, open) in found {
            let go = sub(sub(place(&sg, u), place(&was[i], u)), [(s.f[j].x - old[j].x) * U / SUB, (s.f[j].y - old[j].y) * U / SUB, 0]);
            let bl = sub(sg.t, sg.h); let al = dot(go, bl) / len(bl).max(1); let (sp, th) = (len(go) * SUB / U, al * SUB / U); let cut = isqrt((sp * sp - th * th).max(0));
            let w = &kits[i].w; let f = &mut s.f[i]; let (vy, vp) = speed[i];
            f.yaw = old[i].yaw; f.pitch = old[i].pitch; f.arm = old[i].arm; f.vyaw = -vy * c.rebound_pct / 100; f.vpitch = -vp * c.rebound_pct / 100; f.varm = 0; // the blade stays outside the body
            if f.rearm[j] == 0 && open && (cut >= w.min_speed || (th >= d.thrust.min_speed && u > 900)) {
                f.rearm[j] = d.ticks(c.rearm_ms); let h = Hit { at: s.t, att: i, def: j, part, place: v, cut, thrust: if u > 900 { th.max(0) } else { 0 }, seg: sg, vy, vp }; s.pend.push(h); s.ev.push(Event::Touch(h)); }
            seg[i] = blade(d, &kits[i], &s.f[i]);
        }
    }
    treat(d, &mut s); bleed(d, &mut s); s
}
/// Treating needs both hands and time. Swinging, guarding or being hit breaks it off and the item is kept.
fn treat(d: &Data, s: &mut State) {
    for i in 0..s.f.len() { let f = s.f[i]; let (it, part, on) = f.input.treat; let (part, on) = (part as usize, on as usize);
        let fits = it >= 1 && it <= 8 && part < PARTS && on < s.f.len() && f.alive && s.f[on].alive && !f.input.full && !f.input.guard && f.flinch == 0 && f.dodge_t == 0 && (on == i || (s.f[on].team == f.team && near(&f, &s.f[on], d.treatment.friend_reach)));
        if !fits { s.f[i].treat_t = 0; continue }
        let k = it as usize - 1; let item = d.item(k); let need = d.ticks(item.seconds * 1000) * if on != i { d.treatment.friend_time_pct } else { 100 } / 100; s.f[i].treat_t += 1; if s.f[i].treat_t < need { continue }
        s.f[i].treat_t = 0; s.f[i].input.treat = (0, 0, 0); let limb = part >= 3; let hz = d.tick_hz; let g = &mut s.f[on];
        let ok = match k { 0 => { let any = g.cuts[part] + g.deep[part] > 0; g.cuts[part] = g.deep[part].min(1); g.deep[part] = 0; g.dirty[part] = any || g.dirty[part]; any }
            1 => { let any = g.cuts[part] + g.deep[part] > 0 || g.dirty[part]; g.cuts[part] = 0; g.deep[part] = 0; g.dirty[part] = false; g.tied[part] = false; any }
            2 => { let ok = limb && !g.tied[part]; if ok { g.tied[part] = true } ok }
            3 => { let ok = limb && !g.splint[part] && (g.broken[part] || g.hp[part] <= 0); if ok { g.splint[part] = true } ok }
            4 => { let max = d.part(part).health * 1000; let ok = g.hp[part] <= 0 || g.broken[part] || g.deep[part] > 0; if ok { if g.hp[part] <= 0 { g.cap[part] = max * d.treatment.surgeon_health_pct / 100; g.hp[part] = g.cap[part] } g.broken[part] = false; g.splint[part] = false; g.cuts[part] = 0; g.deep[part] = 0; g.tied[part] = false; g.dirty[part] = false } ok }
            5 => { let ok = g.hp[part] > 0 && g.hp[part] < g.cap[part]; if ok { g.salve[part] = item.lasts_s * hz } ok }
            6 => { g.poppy = item.lasts_s * hz; g.blur = (item.lasts_s + item.after_s) * hz; true }
            _ => { if g.wine_wait > 0 { g.drunk = item.after_s * hz } g.wine = item.lasts_s * hz; g.wine_wait = d.treatment.wine_again_s * hz; g.stam = (g.stam + d.treatment.wine_stamina * 1000).min(d.stamina.max * 1000); true } };
        if ok { s.ev.push(Event::Treated { by: i, on, item: k as u8, part: part as u8 }) }
    }
}
fn bleed(d: &Data, s: &mut State) {
    let w = &d.wounds; for i in 0..s.f.len() { let f = &mut s.f[i]; if !f.alive { continue } let mut r = 0;
        for p in 0..PARTS { if f.tied[p] { continue } r += (f.cuts[p] as i64 * w.bleed_per_s_milli + f.deep[p] as i64 * w.deep_bleed_per_s_milli) * if p == 2 { w.stomach_bleed_pct } else { 100 } / 100; }
        if r == 0 { f.blood = (f.blood + w.blood_back_per_s_milli / d.tick_hz).min(w.blood * 1000) }
        for p in 0..PARTS { if f.salve[p] > 0 { f.salve[p] -= 1; if f.hp[p] > 0 { let h = d.treatment.salve_hp_per_s_milli / d.tick_hz; f.hp[p] = (f.hp[p] + if f.dirty[p] { h * d.treatment.dirty_salve_pct / 100 } else { h }).min(f.cap[p]) } } }
        f.blood -= r / d.tick_hz; if f.blood <= 0 { f.alive = false; s.ev.push(Event::Dead { who: i, by: i }); } }
}
pub fn damage(d: &Data, att: &Kit, def: &Kit, h: &Hit, friendly: bool) -> i64 { // in 1/1000 health
    let w = &att.w; let lin = |v: i64, lo: i64, hi: i64, full: i64| if v < lo { 0 } else { full * 1000 * (30 + 70 * (v - lo).min(hi - lo) / (hi - lo)) / 100 };
    let (c, t) = (lin(h.cut, w.min_speed, w.full_speed, w.cut), lin(h.thrust, d.thrust.min_speed, d.thrust.full_speed, w.thrust));
    let a = def.a.part(h.part); let g = d.armour.gap_end_permille; let gap = h.place < g || h.place > 1000 - g; let soak = |p: i64| { let p = p * def.soak_pct / 100; (if gap { p * (100 - d.armour.gap_leak_pct) / 100 } else { p }).min(85) };
    let r = (c * (100 - soak(a[0])) / 100).max(t * (100 - soak(a[1])) / 100) * att.dmg_pct / 100; if friendly { r / 2 } else { r }
}
/// A blow that was not stopped wounds.
pub fn wound(d: &Data, kits: &[Kit], s: &mut State, h: &Hit) {
    let w = &d.wounds; let dmg = damage(d, &kits[h.att], &kits[h.def], h, s.f[h.att].team == s.f[h.def].team); let f = &mut s.f[h.def]; if !f.alive || dmg <= 0 { return }
    let p = h.part; let before = f.hp[p].max(0); f.hp[p] -= dmg; let spill = (dmg - before).max(0);
    if f.hp[p] <= 0 { f.hp[p] = 0; if d.part(p).kills { f.alive = false } else { let to = if p == 2 || p >= 5 { 2 } else { 1 }; let extra = spill * w.spill_pct / 100; if to != p { f.hp[to] -= extra; if f.hp[to] <= 0 { f.hp[to] = 0; if d.part(to).kills { f.alive = false } } } else { f.hp[1] -= extra; if f.hp[1] <= 0 { f.hp[1] = 0; f.alive = false } } } }
    let blunt = kits[h.att].w.blunt_pct; let open = dmg * (100 - blunt) / 100 / 1000; if open >= w.deep_bleed_from { f.deep[p] += 1 } else if open >= w.bleed_from { f.cuts[p] += 1 }
    if dmg * blunt / 100 / 1000 >= w.break_from * 60 / 100 && dmg / 1000 >= w.break_from && p >= 3 { f.broken[p] = true; f.splint[p] = false }
    f.treat_t = 0; f.salve[p] = 0; f.flinch = d.ticks(d.contact.flinch_ms); f.vyaw /= 2; f.vpitch /= 2; if p == 0 && dmg / 1000 >= w.dizzy_from { f.dizzy = d.ticks(w.dizzy_ms); }
    let dead = !f.alive; s.ev.push(Event::Wound { hit: *h, dmg }); if dead { s.ev.push(Event::Dead { who: h.def, by: h.att }); }
}
/// Network rules around the fight. Every input is tied to the enemy picture it was based on (`Input::view`),
/// so the server can put the defender's blade and the attacker's blade side by side as the defender saw them.
#[derive(Clone, Copy, PartialEq, Debug)] pub enum Policy { None, HoldBlocks, HoldAll }
/// `hist` holds the states before `s`. `screens[i]` is player i's own blade as their screen showed it, with the tick of the enemy picture beside it.
/// The server works that out itself: it knows which state and which inputs that screen was drawn from, and the rules are the same.
pub fn settle(d: &Data, kits: &[Kit], s: &mut State, hist: &[State], screens: &[Vec<(i64, Seg)>], pol: Policy) {
    let net = &d.network; let x = d.ticks(net.extrapolate_ms); let cap = d.ticks(net.hold_cap_ms); let mut keep = vec![]; let pend = std::mem::take(&mut s.pend);
    for h in pend {
        if pol != Policy::None {
            let ready = s.f[h.def].input.view + x >= h.at || s.t >= h.at + cap || !s.f[h.def].alive;
            if !ready { keep.push(h); continue }
            let at = |t: i64| -> &State { if t >= s.t { s } else { &hist[t.max(0) as usize] } };
            let raw = |t: i64| blade(d, &kits[h.att], &at(t).f[h.att]);
            let shown = |t: i64| if x == 0 { raw(t) } else { let (a, b) = (raw(t - x), raw(t - x - 1)); let go = |a: V, b: V| [a[0] + (a[0] - b[0]) * x, a[1] + (a[1] - b[1]) * x, a[2] + (a[2] - b[2]) * x]; Seg { h: go(a.h, b.h), t: go(a.t, b.t) } };
            let reach = (d.contact.thickness + net.forgive) * U; let from = h.at - net.window_ticks - 1; let mut blocked = false; let mut prev: Option<(i64, Seg, Seg)> = None;
            for &(v, own) in &screens[h.def] { let v = (v + x).min(h.at); if v < from { continue }
                let foe = if v == h.at { h.seg } else { match prev { Some(p) if p.0 == v => p.1, _ => shown(v) } };
                if let Some(p) = prev { if cross(&p.1, &foe, &p.2, &own, reach) { blocked = true; break } } prev = Some((v, foe, own)); if v == h.at { break } }
            if blocked { let f = &mut s.f[h.att]; f.vyaw = f.vyaw / 2 - h.vy * d.contact.rebound_pct / 100; f.vpitch = f.vpitch / 2 - h.vp * d.contact.rebound_pct / 100; f.clash = s.t; let c = isqrt(h.vy * h.vy + h.vp * h.vp).min(60000) * d.stamina.stop_600dps * 1000 / 60000; f.stam = (f.stam - c).max(0); let g = &mut s.f[h.def]; g.clash = s.t; g.stam = (g.stam - c / 2).max(0); s.ev.push(Event::LateBlock(h)); continue }
            if pol == Policy::HoldAll { let g = s.f[h.def]; if touch(d, &kits[h.def], &g, &h.seg, net.dodge_slack * U).is_none() { s.ev.push(Event::LateDodge(h)); continue } }
        }
        wound(d, kits, s, &h);
    }
    s.pend = keep;
}
