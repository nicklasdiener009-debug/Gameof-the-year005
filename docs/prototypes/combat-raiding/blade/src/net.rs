//! A fight over the internet: each player acts on an old picture, the server decides.
use crate::{bot::*, core::*, data::*, math::*};
use std::collections::VecDeque;
#[derive(Clone, Copy, Debug)] pub struct Line { pub rtt: f64, pub jitter: f64, pub loss: f64, pub burst: f64, pub fake: bool, pub switch: bool }
impl Line { pub fn new(rtt: f64) -> Self { Line { rtt, jitter: 3.0, loss: 0.0, burst: 2.0, fake: false, switch: false } } pub fn loss(mut self, l: f64) -> Self { self.loss = l; self } }
#[derive(Clone)] pub struct Player { pub team: u8, pub brain: Brain, pub kit: Kit, pub line: Line, pub hurt: Option<Fighter> }
#[derive(Clone, Default, Debug)]
pub struct Rec { pub winner: i32, pub ticks: i64, pub hash: u64, pub clashes: u32, pub touches: u32, pub wounds: u32, pub late: u32, pub dodged: u32, pub seen_block: [u32; 8], pub betrayed: [u32; 8], pub free_block: [u32; 8], pub struck: [u32; 8],
    pub first: i32, pub second: i32, pub parts: [u32; PARTS], pub kill_part: [u32; PARTS + 1], pub left: Vec<Fighter>, pub bleedout: u32, pub friendly: u32, pub hold: f64 }
struct Wire { r: Rng, way: f64, l: Line, bad: bool }
impl Wire { fn send(&mut self, t: f64) -> Option<f64> { let l = &self.l; if l.loss > 0.0 { let to = l.loss / (l.burst * (1.0 - l.loss)); self.bad = if self.bad { self.r.f() >= 1.0 / l.burst } else { self.r.f() < to } } let j = self.r.n().abs() * l.jitter; if self.bad { None } else { Some(t + self.way + j) } } }
pub const DT: f64 = 1000.0 / 60.0;
struct Check { h: Hit, wounded: bool }
pub struct Opt { pub policy: Policy, pub limit: i64 }
pub fn fight(d: &Data, ps: &[Player], seed: u32, opt: &Opt, mut watch: Option<&mut dyn FnMut(&State)>) -> Rec {
    let n = ps.len(); let kits: Vec<Kit> = ps.iter().map(|p| p.kit.clone()).collect(); let mut cnt = [0i64; 2]; let tot = |t: u8| ps.iter().filter(|p| p.team == t).count() as i64;
    let f = ps.iter().map(|p| { let i = cnt[p.team as usize]; cnt[p.team as usize] += 1; let y = (2 * i - tot(p.team) + 1) * 700; let (x, y, a) = if p.team == 0 { (-1300, y, 0) } else { (1300, -y, 18000) }; let mut f = fighter(d, p.team, x, y, a); if let Some(h) = &p.hurt { f = Fighter { team: f.team, x: f.x, y: f.y, face: f.face, input: f.input, vx: 0, vy: 0, yaw: f.yaw, pitch: f.pitch, vyaw: 0, vpitch: 0, rearm: [0; 8], treat_t: 0, guard: f.guard, roll: f.roll, arm: f.arm, varm: 0, clash: f.clash, dodge_n: 0, dodge_t: 0, flinch: 0, dizzy: 0, ..*h } } f }).collect();
    let s0 = State { t: 0, f, pend: vec![], ev: vec![] }; let mut hist = vec![s0.clone()]; let mut s = s0;
    let mut bots: Vec<Bot> = ps.iter().enumerate().map(|(i, p)| Bot::new(i, p.brain.clone(), mix(seed, 7 + i as u32))).collect();
    let mut up: Vec<Wire> = ps.iter().enumerate().map(|(i, p)| Wire { r: Rng::new(mix(seed, 100 + i as u32)), way: p.line.rtt / 2.0, l: p.line, bad: false }).collect();
    let mut down: Vec<Wire> = ps.iter().enumerate().map(|(i, p)| Wire { r: Rng::new(mix(seed, 200 + i as u32)), way: p.line.rtt / 2.0, l: p.line, bad: false }).collect();
    let mut coming: Vec<Vec<(f64, i64)>> = vec![vec![]; n]; let mut going: Vec<Vec<(f64, Input, i64)>> = vec![vec![]; n]; let mut newest = vec![0i64; n]; let mut applied = vec![-1i64; n];
    let mut sent: Vec<VecDeque<Input>> = vec![VecDeque::new(); n]; let mut screen: Vec<VecDeque<(i64, Seg, i64, i64)>> = vec![VecDeque::new(); n]; 
    let mut pred: Vec<VecDeque<Fighter>> = vec![VecDeque::new(); n]; let mut cut = vec![-1000i64; n]; let mut checks: Vec<Vec<Check>> = (0..n).map(|_| vec![]).collect(); let net = &d.network; let x = d.ticks(net.extrapolate_ms); let cap = d.ticks(net.hold_cap_ms);
    let mut rec = Rec { winner: -1, first: -1, second: -1, hash: 1469598103934665603, ..Default::default() }; let (mut holds, mut holdn) = (0i64, 0i64); let mut at_touch: Vec<(i64, usize, usize)> = vec![];
    for t in 0..opt.limit { let now = t as f64 * DT;
        let mut inp: Vec<Option<Input>> = vec![None; n];
        for p in 0..n { if !s.f[p].alive { continue }
            let nw = &mut newest[p]; coming[p].retain(|a| if a.0 <= now { *nw = (*nw).max(a.1); false } else { true });
            let v = (((now - ps[p].line.rtt / 2.0 - net.interp_ms as f64) / DT).floor() as i64).min(newest[p]).max(0); let shown = (v + x).min(newest[p] + x);
            let mut own = hist[newest[p] as usize].f[p]; own.input.view = 0; let ack = own.input.frame; let agreed = newest[p] > 0 && { let mut o = own; o.input.view = 0; pred[p].iter().any(|q| *q == o) }; // the client's own copy: go on from the last picture if the server agreed with it, otherwise replay from the server's state
            if agreed { own = *pred[p].back().unwrap() } else { pred[p].clear(); for i in sent[p].iter() { if i.frame > ack || newest[p] == 0 { own.input = *i; alone(d, &kits[p], &mut own); } } }
            let old = (v - bots[p].reaction()).max(0); let past; let scr: &State = if x == 0 { &hist[old as usize] } else { let mut scr = hist[old as usize].clone(); for (j, f) in scr.f.iter_mut().enumerate() { if j != p { f.yaw += f.vyaw * 8 * x; f.pitch += f.vpitch * 8 * x; f.arm = (f.arm + f.varm * 8 * x).clamp(d.control.arm_back * SUB, d.control.arm_thrust * SUB); f.x += f.vx * 8 * x; f.y += f.vy * 8 * x; } } past = scr; &past };
            let i = bots[p].frame(d, &kits, Sight { t, scr, own: &own });
            sent[p].push_back(i); while sent[p].len() > 60 || sent[p].front().map_or(false, |q| q.frame <= ack && newest[p] > 0) { sent[p].pop_front(); }
            let mut o2 = own; o2.input = i; alone(d, &kits[p], &mut o2); pred[p].push_back(o2); while pred[p].len() > 40 { pred[p].pop_front(); } screen[p].push_back((shown, blade(d, &kits[p], &o2), t, v)); if screen[p].len() > 90 { screen[p].pop_front(); }
            if ps[p].line.switch && t > cut[p] + 60 && up[p].r.f() < 0.03 { cut[p] = t + 18 }
            let a = up[p].send(now); if t >= cut[p] || !ps[p].line.switch { if let Some(a) = a { going[p].push((a, i, v)) } }
            let sc = &screen[p]; let hs = &hist; let sv = v; let rr = &mut rec; checks[p].retain(|c| { if sv < c.h.at + 1 { return true }
                let sh = |m: i64| { let m = m.clamp(0, hs.len() as i64 - 1); blade(d, &kits[c.h.att], &hs[m as usize].f[c.h.att]) }; let mut b = false;
                for w in 1..sc.len() { let (q, r) = (&sc[w - 1], &sc[w]); if r.0 >= c.h.at - net.window_ticks && r.0 <= c.h.at && q.0 <= r.0 { let e = if r.0 == c.h.at { c.h.seg } else { sh(r.0) }; if cross(&sh(q.0), &e, &q.1, &r.1, d.contact.thickness * U) { b = true; break } } }
                if b { rr.seen_block[p] += 1; if c.wounded { rr.betrayed[p] += 1 } } else if !c.wounded { rr.free_block[p] += 1 } rr.struck[p] += 1; false }); }
        // the server's tick
        let srv = t as f64 * DT + DT;
        for p in 0..n { if !s.f[p].alive { continue } let mut b: Option<(Input, i64)> = None; going[p].retain(|g| if g.0 <= srv { if g.1.frame > applied[p] && b.map_or(true, |q| g.1.frame > q.0.frame) { b = Some((g.1, g.2)) } false } else { true });
            if let Some((i, v)) = b { applied[p] = i.frame; let mut i = i; i.view = if ps[p].line.fake { (s.t + 1 - cap).max(0) } else { v }; inp[p] = Some(i) }
        }
        s = step(d, &kits, &s, &inp); let busy = !s.pend.is_empty(); let screens: Vec<Vec<(i64, Seg)>> = (0..n).map(|p| if !busy { vec![] } else { screen[p].iter().filter(|q| q.2 <= applied[p]).map(|q| (if ps[p].line.fake { q.2 + 1 - cap } else { q.3 }, q.1)).collect() }).collect(); settle(d, &kits, &mut s, &hist, &screens, opt.policy);
        for e in &s.ev { let mut hx = |a: i64| { rec.hash = (rec.hash ^ a as u64).wrapping_mul(1099511628211) }; match e {
            Event::Clash { speed, .. } => { rec.clashes += 1; hx(*speed) }
            Event::Touch(h) => { rec.touches += 1; hx(h.cut * 7 + h.thrust); at_touch.push((h.at, h.att, h.def)) }
            Event::Wound { hit, dmg } => { rec.wounds += 1; rec.parts[hit.part] += 1; hx(*dmg); let a = ps[hit.att].team as i32; if a == ps[hit.def].team as i32 { rec.friendly += 1 } if rec.first < 0 { rec.first = a } else if rec.second < 0 { rec.second = a } if !ps[hit.def].line.fake { checks[hit.def].push(Check { h: *hit, wounded: true }) } }
            Event::LateBlock(h) => { rec.late += 1; if !ps[h.def].line.fake { checks[h.def].push(Check { h: *h, wounded: false }) } } Event::LateDodge(_) => rec.dodged += 1,
            Event::Dead { who, by } => { if who == by { rec.bleedout += 1; rec.kill_part[PARTS] += 1 } } Event::Treated { .. } => {} } }
        for w in 0..s.ev.len() { if let Event::Dead { who, by } = s.ev[w] { if who != by { if let Some(Event::Wound { hit, .. }) = s.ev[..w].iter().rev().find(|e| matches!(e, Event::Wound { .. })) { rec.kill_part[hit.part] += 1 } } } }
        at_touch.retain(|a| if s.pend.iter().any(|h| (h.at, h.att, h.def) == *a) { true } else { holds += s.t - a.0; holdn += 1; false });
        hist.push(s.clone()); for p in 0..n { if let Some(a) = down[p].send(srv) { coming[p].push((a, s.t)) } }
        if let Some(w) = watch.as_mut() { w(&s) }
        let live = [0u8, 1].map(|k| s.f.iter().any(|f| f.team == k && f.alive)); if (!live[0] || !live[1]) && s.pend.is_empty() { rec.winner = if live[0] { 0 } else if live[1] { 1 } else { 2 }; break }
    }
    rec.ticks = s.t; for f in &s.f { for v in [f.x, f.y, f.yaw, f.pitch, f.stam, f.blood, f.hp[0], f.hp[1]] { rec.hash = (rec.hash ^ v as u64).wrapping_mul(1099511628211) } } rec.left = s.f.clone(); rec.hold = if holdn > 0 { holds as f64 / holdn as f64 * DT } else { 0.0 }; let _ = sin(0); rec
}
#[derive(Clone, Default, Debug)] pub struct Cell { pub n: usize, pub win: f64, pub ci: f64, pub draw: f64, pub timeout: f64, pub med: f64, pub p90: f64, pub betrayed: f64, pub seen: u32, pub free: f64, pub clashes: f64, pub touches: f64, pub wounds: f64, pub late: f64, pub dodged: f64, pub first: f64, pub two: f64, pub parts: [f64; PARTS], pub kills: [f64; PARTS + 1], pub hash: u64, pub hold: f64, pub friendly: f64, pub left: f64 }
/// Time to treat wounds between two fights, by the real rules. `bag` counts the items in the order of ITEMS and shrinks.
pub fn rest(d: &Data, k: &Kit, f: &Fighter, seconds: i64, bag: &mut [u8; 8]) -> Fighter {
    let mut s = State { t: 0, f: vec![*f], pend: vec![], ev: vec![] }; s.f[0].input = Input { face: f.face, ..Default::default() };
    for t in 0..seconds * d.tick_hz { let f = s.f[0]; let mut job = None; let worst = |v: [i64; PARTS]| (0..PARTS).filter(|p| v[*p] > 0).max_by_key(|p| v[*p]);
        if let Some(p) = worst(std::array::from_fn(|p| f.deep[p] as i64 * 3 + f.cuts[p] as i64)) { if bag[1] > 0 { job = Some((1, p)) } else if bag[0] > 0 { job = Some((0, p)) } }
        if job.is_none() && bag[4] > 0 && seconds * d.tick_hz - t > 30 * d.tick_hz { if let Some(p) = worst(std::array::from_fn(|p| (f.hp[p] <= 0) as i64)) { job = Some((4, p)) } }
        if job.is_none() && bag[3] > 0 { if let Some(p) = worst(std::array::from_fn(|p| (p >= 3 && !f.splint[p] && (f.broken[p] || f.hp[p] <= 0)) as i64)) { job = Some((3, p)) } }
        if job.is_none() && bag[5] > 0 { if let Some(p) = worst(std::array::from_fn(|p| if f.hp[p] > 0 && f.salve[p] == 0 { (f.cap[p] - f.hp[p]) / 1000 - 9 } else { 0 })) { job = Some((5, p)) } }
        let mut i = Input { frame: t, face: f.face, pitch: 1500, ..Default::default() }; if let Some((k, p)) = job { i.treat = (k as u8 + 1, p as u8, 0) }
        s = step(d, std::slice::from_ref(k), &s, &[Some(i)]); for e in &s.ev { if let Event::Treated { item, .. } = e { bag[*item as usize] -= 1 } } if !s.f[0].alive { break } }
    s.f[0]
}
/// many fights on all cores; the result does not depend on the number of cores. Team 0's side is measured.
pub fn many(d: &Data, ps: &[Player], n: usize, seed: u32, opt: &Opt) -> Cell { sum(ps, n, all(n, |i| fight(d, ps, mix(seed, i as u32), opt, None))) }
pub fn all<T: Send>(n: usize, job: impl Fn(usize) -> T + Sync) -> Vec<(usize, T)> {
    let c = std::thread::available_parallelism().map_or(4, |c| c.get()); let next = std::sync::atomic::AtomicUsize::new(0); let mut all: Vec<(usize, T)> = std::thread::scope(|sc| (0..c).map(|_| sc.spawn(|| { let mut o = vec![]; loop { let i = next.fetch_add(1, std::sync::atomic::Ordering::Relaxed); if i >= n { break o } o.push((i, job(i))) } })).collect::<Vec<_>>().into_iter().flat_map(|h| h.join().unwrap()).collect());
    all.sort_by_key(|a| a.0); all
}
pub fn sum(ps: &[Player], n: usize, all: Vec<(usize, Rec)>) -> Cell {
    let mut r = Cell { n, ..Default::default() }; let nf = n as f64; let mut t = vec![]; let (mut w2, mut bt, mut fr, mut st, mut fw, mut fn_, mut tw, mut tn) = (0.0, 0u32, 0u32, 0u32, 0.0, 0.0, 0.0, 0.0); let team0: Vec<usize> = (0..ps.len()).filter(|i| ps[*i].team == 0).collect();
    for (_, a) in &all { let v = match a.winner { 0 => 1.0, 1 => 0.0, _ => 0.5 }; r.win += v; w2 += v * v; if a.winner == 2 { r.draw += 1.0 } if a.winner < 0 { r.timeout += 1.0 } t.push(a.ticks); for &p in &team0 { r.seen += a.seen_block[p]; bt += a.betrayed[p]; fr += a.free_block[p]; st += a.struck[p] }
        r.clashes += a.clashes as f64; r.touches += a.touches as f64; r.wounds += a.wounds as f64; r.late += a.late as f64; r.dodged += a.dodged as f64; r.hold += a.hold; r.friendly += a.friendly as f64; if a.winner == 0 { r.left += a.left.iter().filter(|f| f.team == 0 && f.alive).count() as f64 } for i in 0..PARTS { r.parts[i] += a.parts[i] as f64 } for i in 0..=PARTS { r.kills[i] += a.kill_part[i] as f64 }
        if a.winner == 0 || a.winner == 1 { if a.first >= 0 { fn_ += 1.0; if a.first == a.winner { fw += 1.0 } } if a.second >= 0 && a.first == a.second { tn += 1.0; if a.first == a.winner { tw += 1.0 } } } r.hash = (r.hash ^ a.hash).wrapping_mul(1099511628211) }
    r.left /= r.win.max(1.0); r.friendly /= nf; r.win /= nf; r.ci = 1.96 * ((w2 / nf - r.win * r.win).max(0.0) / nf).sqrt(); r.draw /= nf; r.timeout /= nf; t.sort(); r.med = t[n / 2] as f64 / 60.0; r.p90 = t[n * 9 / 10] as f64 / 60.0; r.betrayed = bt as f64 / r.seen.max(1) as f64; r.free = fr as f64 / st.max(1) as f64; for v in [&mut r.clashes, &mut r.touches, &mut r.wounds, &mut r.late, &mut r.dodged, &mut r.hold] { *v /= nf } r.first = fw / f64::max(fn_, 1.0); r.two = tw / f64::max(tn, 1.0);
    let s: f64 = r.parts.iter().sum::<f64>().max(1.0); for v in r.parts.iter_mut() { *v /= s } let s: f64 = r.kills.iter().sum::<f64>().max(1.0); for v in r.kills.iter_mut() { *v /= s } r }
