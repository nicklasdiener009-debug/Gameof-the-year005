//! Bots that steer like people: they see an old picture, need time to react, and their hand is not exact.
use crate::{core::*, data::*, math::*};
#[derive(Clone)] pub struct Rng(u32);
impl Rng {
    pub fn new(s: u32) -> Self { Rng(s) }
    pub fn u(&mut self) -> u32 { self.0 = self.0.wrapping_add(0x6D2B79F5); let a = self.0; let mut t = (a ^ (a >> 15)).wrapping_mul(a | 1); t ^= t.wrapping_add((t ^ (t >> 7)).wrapping_mul(t | 61)); t ^ (t >> 14) }
    pub fn f(&mut self) -> f64 { self.u() as f64 / 4294967296.0 }
    pub fn n(&mut self) -> f64 { let mut s = -6.0; for _ in 0..12 { s += self.f() } s }
    pub fn int(&mut self, k: u32) -> i64 { (self.u() % k) as i64 }
}
pub fn mix(a: u32, b: u32) -> u32 { let x = (a ^ 0x9E3779B9).wrapping_mul(0x85EBCA6B) ^ b.wrapping_add(0x7F4A7C15).wrapping_mul(0xC2B2AE35); x ^ (x >> 15) }
/// how much a bot wants each body part; None picks what is open
#[derive(Clone, Copy, Debug, PartialEq)] pub enum Aim { Mixed, Only(usize) }
#[derive(Clone, Debug)] pub struct Brain { pub skill: f64, pub aim: Aim }
#[derive(Clone, Copy, PartialEq, Debug)] enum Do { Wait, Wind, Strike, Back }
pub struct Bot {
    me: usize, b: Brain, pub r: Rng, act: Do, since: i64, next: i64, part: usize, th: i64, stab: bool, feint: i64, nx: f64, ny: f64, off: (i64, i64),
    lapse: i64, read: bool, was_up: bool, threat_seen: i64, side: i64, sway: i64, sway_t: i64, dodge: u32, clash: i64, hold: Option<(i64, i64)>, hold_t: i64, pub target: usize, pub strikes: u32,
}
pub struct Sight<'a> { pub t: i64, pub scr: &'a State, pub own: &'a Fighter }
impl Bot {
    pub fn new(me: usize, b: Brain, seed: u32) -> Self { let mut r = Rng::new(seed); let next = 40 + r.int(60);
        Bot { me, b, r, act: Do::Wait, since: 0, next, part: 1, th: 0, stab: false, feint: -1, nx: 0.0, ny: 0.0, off: (0, 0), lapse: 0, read: false, was_up: false, threat_seen: -100, side: 1, sway: 0, sway_t: 0, dodge: 0, clash: -1000, hold: None, hold_t: 0, target: 99, strikes: 0 } }
    /// how old the picture is that the hand works from, in ticks: 360 ms for a beginner, 170 for the best
    pub fn reaction(&self) -> i64 { ((360.0 - 190.0 * self.b.skill) * 0.06).round() as i64 }
    fn choose(&mut self, d: &Data, opp: &Fighter) {
        let r = &mut self.r; self.part = match self.b.aim { Aim::Only(p) => p, Aim::Mixed => { let x = r.f(); if x < 0.22 { 0 } else if x < 0.50 { 1 } else if x < 0.66 { 2 } else if x < 0.80 { 3 } else if x < 0.90 { 4 } else if x < 0.95 { 5 } else { 6 } } };
        self.stab = r.f() < 0.22;
        const A: [i64; 7] = [0, 3000, 6000, 9000, 12000, 15000, 18000]; self.th = A[r.int(7) as usize]; if self.part >= 5 && self.th > 0 && self.th < 18000 { self.th = if r.f() < 0.5 { 1500 } else { 16500 } }
        // away from where the enemy holds the guard: their left is my right
        if r.f() < 0.10 + 0.88 * self.b.skill && opp.guard > 300 { let (gy, gp) = (-opp.yaw / SUB, opp.pitch / SUB - d.control.guard_pitch_zero); let g = atan2(gp, gy);
            for _ in 0..3 { if wrap(self.th - g).abs() < 6000 { self.th = A[r.int(7) as usize] } } }
    }
    pub fn frame(&mut self, d: &Data, kits: &[Kit], s: Sight) -> Input {
        let me = self.me; let own = s.own; let t = s.t; let sk = self.b.skill; let mut i = Input { frame: t, yaw: own.yaw / SUB, pitch: own.pitch / SUB, face: own.face, dodge: self.dodge, guard: true, ..Default::default() };
        if !own.alive { return i }
        // pick an enemy: the nearest, with some loyalty
        let mut best = (i64::MAX, 99); for (j, f) in s.scr.f.iter().enumerate() { if f.team != own.team && f.alive { let (x, y) = ((f.x - own.x) / SUB, (f.y - own.y) / SUB); let q = isqrt(x * x + y * y) - if j == self.target { 500 } else { 0 }; if q < best.0 { best = (q, j) } } }
        if best.1 == 99 { return i } if best.1 != self.target { self.target = best.1; self.act = Do::Wait; }
        let rt = self.reaction(); let mut o = s.scr.f[self.target]; let k = &kits[me]; o.x += o.vx * 8 * rt * 7 / 10; o.y += o.vy * 8 * rt * 7 / 10; // people judge where a walking enemy will be
        // hand noise that wanders
        let sd = 1300.0 - 1080.0 * sk; self.nx += (self.r.n() * sd * 0.44 - self.nx) * 0.1 + 0.0; self.ny += (self.r.n() * sd * 0.44 - self.ny) * 0.1; let shake = shake_pct(d, own) as f64 / 100.0; let (nx, ny) = ((self.nx * 3.0 * shake) as i64, (self.ny * 3.0 * shake) as i64);
        let (dx, dy) = ((o.x - own.x) / SUB, (o.y - own.y) / SUB); let dist = isqrt(dx * dx + dy * dy).max(1); i.face = atan2(dy, dx);
        // danger: carry on the nearest enemy blades in the direction they move
        let mut danger: Option<(i64, [V; 2], bool)> = None;
        for (j, f) in s.scr.f.iter().enumerate() { if f.team == own.team || !f.alive { continue }
            let sp = isqrt(f.vyaw * f.vyaw + f.vpitch * f.vpitch); let stab = f.varm > 1500; if f.guard > 600 || (sp < 9000 && !stab) { continue }
            let (x, y) = ((f.x - own.x) / SUB, (f.y - own.y) / SUB); if x * x + y * y > 2600 * 2600 { continue }
            let mut g = *f; let mut v = sp; let acc = kits[j].w.accel * 8 / 10 / 60; let (ux, uy) = (f.vyaw as f64 / sp.max(1) as f64, f.vpitch as f64 / sp.max(1) as f64); let mut before = blade(d, &kits[j], &g);
            for m in 1..=30 { v = (v + acc).min(kits[j].w.top); if sp >= 9000 { g.yaw += (ux * v as f64 * 8.0) as i64; g.pitch += (uy * v as f64 * 8.0) as i64; } if stab { g.arm = (g.arm + g.varm * 8).min(d.control.arm_thrust * SUB) } g.x += f.vx * 8; g.y += f.vy * 8; g.guard = 0;
                if g.yaw.abs() > 12500 * SUB || g.pitch.abs() > 10000 * SUB { break }
                let b = blade(d, &kits[j], &g); let body = ([own.x * U / SUB, own.y * U / SUB, 350 * U], [own.x * U / SUB, own.y * U / SUB, 1650 * U]);
                let (q, _, _) = closest(b.h, b.t, body.0, body.1); if q < (300 * U) * (300 * U) { // where that blade is just before it arrives
                    let (_, u, _) = closest(b.h, b.t, body.0, body.1); let e = lerp(b.h, b.t, u, 1000); let p = [e, sub(lerp(before.h, before.t, u, 1000), e)];
                    if danger.map_or(true, |z| m < z.0) { danger = Some((m, p, stab && sp < 20000)) } break }
                before = b } }
        if danger.is_some() { if t - self.threat_seen > 25 { self.lapse = if self.r.f() < 0.40 - 0.36 * sk { 7 } else { 0 }; let e = 1900.0 - 1500.0 * sk; self.off = ((self.r.n() * e) as i64, (self.r.n() * e) as i64); self.hold_t = t + self.lapse; if self.r.f() < 0.10 + 0.25 * sk && own.stam > 40000 && self.act != Do::Strike { self.dodge += 1; } } self.threat_seen = t; }
        let mut to_guard = false;
        // a raised weapon already tells where the blow will come from
        let up = o.guard < 500 && dist < d.control.arm_normal + kits[self.target].w.length + 700; if up && !self.was_up { self.read = self.r.f() < 0.10 + 0.85 * sk } self.was_up = up;
        if up && danger.is_none() && self.read && self.act != Do::Strike { let (oy, op) = (o.yaw / SUB, o.pitch / SUB); let toward = (o.vyaw * o.yaw <= 0) || o.yaw.abs() > 2500 * SUB || op > 3500; let m = isqrt(oy * oy + op * op);
            let stab = o.arm / SUB < 400;
            if (m > 2800 && toward || stab) && !(self.act == Do::Wind && self.r.f() < 0.9 - 0.3 * sk) { self.hold = Some(if stab { (self.side * 3500, 800) } else { (-oy * 5000 / m.max(1) + self.off.0 / 3, op * 4500 / m.max(1) + self.off.1 / 3) }); self.act = Do::Back; self.since = t; to_guard = true } }
        // an enemy whose blade has just gone past is open
        if self.act == Do::Wait && danger.is_none() && o.guard < 300 && (o.vyaw * o.yaw > 0 || o.vpitch * o.pitch > 0) && !self.read && dist < 1900 && self.r.f() < 0.04 + 0.12 * sk { self.next = t }
        if let Some((m, p, stab)) = danger { let left = m - rt; // ticks until it arrives
            let committed = self.act == Do::Strike && (t - self.since > 8 || self.r.f() > 0.02 + 0.25 * sk); let trade = self.act == Do::Wind && left > 16 && self.r.f() < 0.3 * (1.0 - sk);
            if t >= self.hold_t && !committed && !trade { let c = [own.x * U / SUB, own.y * U / SUB, 0]; let q = to_local(own, add(p[1], c)); let m = isqrt(q[1] * q[1] + q[2] * q[2]).max(1); // guard on the side it comes from, at the height it goes to
                let mut a = q[1] * 5500 / m; let mut b = q[2] * 4200 / m + (p[0][2] / U - 1350) * 4; if stab { if t - self.since > 12 || self.act != Do::Back { self.side = if own.yaw > 0 { -1 } else { 1 } } a = self.side * 4500; b = 500; }
                self.hold = Some((a + self.off.0, b + self.off.1)); self.act = Do::Back; self.since = t; to_guard = true } }
        if self.act == Do::Back && !to_guard && t - self.since > 8 + self.r.int(5) { self.act = Do::Wait; self.hold = None; // answer at once after a caught blow
            if self.r.f() < 0.35 + 0.55 * sk { self.next = t } else { self.next = t + 10 + self.r.int(40) } }
        if own.clash != self.clash { self.clash = own.clash; if self.act == Do::Strike { self.act = Do::Wait; self.next = t + 14 + self.r.int(30) } }
        // where the chosen part is, in my own frame
        let hand = blade(d, &kits[self.target], &o).h; let (p, q, _) = capsule(&o, hand, self.part); let g = to_local(own, lerp(p, q, 1, 2)); let flat = isqrt(g[0] * g[0] + g[1] * g[1]).max(1); let ay = atan2(g[1], g[0]) + nx; let ap = atan2(g[2] - SHOULDER, flat) + ny;
        let reach = d.control.arm_normal * k.w.arm / 100 + k.w.length; let dz = (g[2] - SHOULDER) / U; let strike = isqrt((reach * reach - dz * dz).max(250000)) * 92 / 100 + if self.stab { 150 } else { 0 };
        let idle = reach.max(d.control.arm_normal + kits[self.target].w.length) + 480; let mut want = idle; let low = own.stam < 30000;
        match self.act {
            Do::Wait => { i.guard = true; if t > self.sway_t { self.sway_t = t + 20 + self.r.int(50); self.sway = self.r.int(3) - 1; self.off = (self.r.int(9000) - 4500, 2500 + self.r.int(3500)); }
                i.yaw = self.off.0.clamp(-6000, 6000) + nx; i.pitch = self.off.1.clamp(0, 6000) + ny; i.left = self.sway * 60;
                let busy = o.guard < 500 && dist < strike + 500 && self.r.f() < 0.1 + 0.88 * sk;
                if t >= self.next && !busy && !(low && self.r.f() < 0.97) { self.choose(d, &o); self.act = Do::Wind; self.since = t; self.feint = if !self.stab && self.r.f() < 0.08 + 0.25 * sk { 6 + self.r.int(5) } else { -1 } } }
            Do::Wind => { want = strike; i.guard = false; let w = if self.stab { 0 } else { 7000 }; i.arm = if self.stab { -1 } else { 0 }; i.yaw = ay + w * cos(self.th) / Q; i.pitch = ap + w * sin(self.th) / Q; i.full = !self.stab;
                let e = (i.yaw.clamp(-11000, 11000) - own.yaw / SUB).abs().max((i.pitch.clamp(-7000, 8500) - own.pitch / SUB).abs());
                if (e < 2200 && dist < strike + 260 && t - self.since > 6) || t - self.since > 60 { if dist < strike + 400 { self.act = Do::Strike; self.since = t; self.strikes += 1 } else { self.act = Do::Wait; self.next = t + 10 } } }
            Do::Strike => { want = strike - 120; i.guard = false; i.full = true; let q = t - self.since;
                if self.stab { i.arm = 1; i.yaw = ay; i.pitch = ap; if q > 22 { self.act = Do::Wait; self.next = t + 12 + self.r.int(60) } }
                else { let w = 6500; i.yaw = ay - w * cos(self.th) / Q; i.pitch = ap - w * sin(self.th) / Q; if self.part == 0 || dist > strike { i.arm = 0 }
                    if self.feint >= 0 && q >= self.feint { self.feint = -1; let was = self.th; self.choose(d, &o); if wrap(self.th - was).abs() < 5000 { self.th = wrap(was + if self.r.f() < 0.5 { 9000 } else { -9000 }).abs(); } self.act = Do::Wind; self.since = t; }
                    let along = ((ay - own.yaw / SUB) * cos(self.th) + (ap - own.pitch / SUB) * sin(self.th)) / Q; if along > 2500 || q > 45 { self.act = Do::Wait; self.next = t + 12 + self.r.int((90.0 - 40.0 * sk) as u32); } } }
            Do::Back => { let (a, b) = self.hold.unwrap_or((0, 3000)); i.guard = true; i.yaw = a + nx; i.pitch = b + ny; want = dist + 300; if self.dodge != own.dodge_n { i.fwd = -100; i.left = self.sway * 80 } } }
        i.dodge = self.dodge; let e = want - dist; if i.fwd == 0 { let v = ((own.vx * dx + own.vy * dy) - (o.vx * dx + o.vy * dy)) / dist; i.fwd = ((-e - v / 8) / 2).clamp(-100, 100) }
        i
    }
}
