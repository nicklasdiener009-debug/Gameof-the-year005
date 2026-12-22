//! Blades against blades and bodies, and one step for a pair of fighters.
use crate::fighter::*;
use crate::maths::*;
use crate::numbers::Rules;
use crate::strike::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Clash,
    Hit,
    Slap,
    Block,
}
/// `by` = whose blade. For a clash `damage` is 0 and `part` 255.
#[derive(Clone, Copy, Debug)]
pub struct Contact {
    pub kind: Kind,
    pub by: usize,
    pub part: u8,
    pub pos: V3,
    pub dir: V3,
    pub speed: i64,
    pub damage: i64,
}

/// Lasting facts about the pair that are needed between steps.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Pair {
    pub bind: i64,
    pub first: usize,
}

/// The other fighter when a client predicts: moves from .0 to .1 during the step and does not give way.
pub type Ghost = (Fighter, Fighter);

/// Push model of one blade point along `n`: (how easily it gives way, share of yaw, share of pitch).
struct Lever {
    k: i64,
    jy: i64,
    jp: i64,
}
fn lever(r: &Rules, f: &Fighter, s: i64, n: V3) -> Lever {
    let at = |y, p| {
        let q = f.pose_at(r, y, p);
        q.hand.lerp(q.tip, s, 65536)
    };
    let jy = (at(f.yaw + 1000, f.pitch) - at(f.yaw - 1000, f.pitch)).mul(1, 2).along(n);
    let jp = (at(f.yaw, f.pitch + 1000) - at(f.yaw, f.pitch - 1000)).mul(1, 2).along(n);
    Lever { k: (jy * jy + jp * jp) / inertia(r, f), jy, jp }
}
fn inertia(r: &Rules, f: &Fighter) -> i64 {
    r.weapon.inertia
        * if f.phase == SWING {
            r.strike.swing_inertia
        } else if f.braced {
            r.strength_pct.brace_inertia
        } else {
            100
        }
        / 100
}
fn body_k(r: &Rules, n: V3) -> i64 {
    let h = hyp(n.x, n.z);
    ((h * h) >> 20) * 18_000 / Q / r.contact.body_kg + 1
}
/// Speed of a blade point, u/s.
fn blade_speed(r: &Rules, f: &Fighter, s: i64) -> V3 {
    let at = |y, p| {
        let q = f.pose_at(r, y, p);
        q.hand.lerp(q.tip, s, 65536)
    };
    let p = at(f.yaw, f.pitch);
    let q = f.pose(r);
    let a = (at(f.yaw + 1000, f.pitch) - at(f.yaw - 1000, f.pitch)).mul(f.wy, 2000);
    let b = (at(f.yaw, f.pitch + 1000) - at(f.yaw, f.pitch - 1000)).mul(f.wp, 2000);
    let t = v(p.z - f.z, 0, -(p.x - f.x)).mul(f.turning * 175 / 10_000, 1_000);
    a + b + t + q.hand_dir.mul(f.wr, Q) + v(f.vx + f.kx, 0, f.vz + f.kz)
}
/// Moves blade (and a little the body) so that its point shifts by `push` along n, given total softness k.
fn give(r: &Rules, f: &mut Fighter, l: &Lever, n: V3, amount: i64, k: i64, speed: bool) {
    // amount: u (place) or u/s (speed) that all sides together must give
    let i = inertia(r, f);
    let big = |j: i64| ((amount as i128 * j as i128 * 1000) / (k as i128 * i as i128)) as i64;
    let (dy, dp) = (big(l.jy), big(l.jp));
    let b = (amount as i128 * body_k(r, n) as i128 / k as i128) as i64;
    if speed {
        f.wy += dy;
        f.wp += dp;
        f.push(r, n.x * b / Q, n.z * b / Q)
    } else {
        f.yaw += dy;
        f.pitch += dp;
        f.x += n.x * b / Q;
        f.z += n.z * b / Q
    }
}
fn clamp_blade(r: &Rules, f: &mut Fighter) {
    let l = &r.limits;
    let (y, lo, hi) = (l.yaw * 1000 + 8000, l.pitch_low * 1000 - 8000, l.pitch_high * 1000 + 8000);
    if f.yaw.abs() > y {
        f.yaw = f.yaw.clamp(-y, y);
        f.wy = 0
    }
    if f.pitch < lo || f.pitch > hi {
        f.pitch = f.pitch.clamp(lo, hi);
        f.wp = 0
    }
}

/// One step for both. With a ghost only fighter 0 moves for real and nothing is wounded.
pub fn step(
    r: &Rules,
    f: &mut [Fighter; 2],
    pair: &mut Pair,
    input: &[Input; 2],
    ghost: Option<&Ghost>,
    out: &mut Vec<Contact>,
) {
    let live = if ghost.is_some() { 1 } else { 2 };
    // whose blade comes first changes every step, so neither place in the list is the better one
    pair.first = 1 - pair.first;
    let start = [0, 1].map(|i| (f[i].x, f[i].z));
    let mut plans = [Plan::default(); 2];
    for i in 0..live {
        plans[i] = decide(r, &mut f[i], &input[i]);
        legs(r, &mut f[i], &input[i])
    }
    if let Some(g) = ghost {
        f[1] = g.0
    }
    for (i, plan) in plans.iter_mut().enumerate().take(live) {
        meet(r, f, i, plan)
    }
    let mut clash = 0i64;
    let mut touching = false;
    for part in 0..PARTS {
        for i in 0..live {
            arms(r, &mut f[i], &plans[i])
        }
        let fast = |g: &Fighter| {
            (g.wy.abs().max(g.turning.abs()) + g.wp.abs()) / 1000 * 1745 * 15 / 10
                + g.wr.abs()
                + g.vx.abs()
                + g.vz.abs()
                + g.kx.abs()
                + g.kz.abs()
        };
        let sum = fast(&f[0])
            + match ghost {
                None => fast(&f[1]),
                Some(g) => {
                    ((g.1.yaw - g.0.yaw).abs() + (g.1.pitch - g.0.pitch).abs() + turn(g.1.body, g.0.body).abs()) * 60
                        / 1000
                        * 2600
                        + (g.1.x - g.0.x).abs() * 60
                }
            };
        let cut = (sum / (HZ * PARTS) / (25 * MM) + 1).min(12);
        let d = HZ * PARTS * cut;
        for m in 0..cut {
            for g in f.iter_mut().take(live) {
                g.x += (g.vx + g.kx) / d;
                g.z += (g.vz + g.kz) / d;
                g.body += g.turning / d;
                g.yaw += g.wy / d;
                g.pitch += g.wp / d;
                g.reach += g.wr / d;
                let (lo, hi) = (r.arms.pull_back * MM, r.arms.thrust * MM);
                if g.reach < lo || g.reach > hi {
                    g.reach = g.reach.clamp(lo, hi);
                    g.wr = 0
                }
            }
            if let Some(g) = ghost {
                let e = PARTS * cut;
                f[1] = mix(&g.0, &g.1, part * cut + m + 1, e)
            }
            keep_apart(r, f, live);
            if !(f[0].alive && f[1].alive) {
                continue;
            }
            let apart = hyp(f[0].x - f[1].x, f[0].z - f[1].z);
            if apart > 330_000 {
                continue;
            }
            guards(r, f, ghost, out);
            for round in 0..8 {
                let c = blades(r, f, pair, ghost, round == 0);
                if c > 0 {
                    touching = true;
                    clash = clash.max(c)
                }
                let mut any = c > 0;
                for by in [pair.first, 1 - pair.first] {
                    any |= bodies(r, f, by, ghost, out)
                }
                if !any {
                    break;
                }
            }
        }
        if touching && f[0].phase == SWING && f[1].phase == SWING && f[0].spent == 0 && f[1].spent == 0 {
            for g in f.iter_mut().take(live) {
                blocked(r, g, false)
            }
        }
        if touching {
            for g in f.iter_mut().take(live).filter(|g| g.phase != SWING) {
                let k = 100 - r.contact.bind_drag_pct;
                g.wy = g.wy * k / 100;
                g.wp = g.wp * k / 100
            }
        }
    }
    for (g, (x, z)) in f.iter_mut().zip(start).take(live) {
        let (dx, dz, most) = (g.x - x, g.z - z, r.mv.most_per_step * MM);
        let d = hyp(dx, dz);
        if d > most {
            g.x = x + dx * most / d;
            g.z = z + dz * most / d;
        }
    }
    if touching {
        if clash > 1500 * MM && pair.bind <= 0 {
            let (a, b) = (f[0].pose(r), f[1].pose(r));
            let (_, _, p, q) = closest(a.hand, a.tip, b.hand, b.tip);
            for g in f.iter_mut().take(live) {
                let c = &r.stamina;
                let cost = (clash * 1000 * c.clash_max / (14_000 * MM)).clamp(c.clash_min * 1000, c.clash_max * 1000);
                g.stamina = (g.stamina - cost).max(0);
                g.rest = 0
            }
            out.push(Contact {
                kind: Kind::Clash,
                by: 0,
                part: 255,
                pos: p.lerp(q, 1, 2),
                dir: (p - q).unit(),
                speed: clash,
                damage: 0,
            });
        }
        pair.bind = 6;
    } else {
        pair.bind -= 1;
        if pair.bind < 0 {
            pair.bind = 0
        }
    }
}
/// Room between a blade and the nearest part of a body.
fn gap(r: &Rules, a: &Fighter, b: &Fighter) -> i64 {
    let (p, o) = (a.pose(r), b.pose(r));
    (0..7)
        .map(|i| {
            let (s, e, rad) = b.part_with(&o, i);
            let (_, _, x, y) = closest(p.hand, p.tip, s, e);
            (x - y).length() - rad * MM
        })
        .min()
        .unwrap()
}

/// A guard in the right place goes to meet the coming blade, as a trained arm would. It decides nothing, it only makes the blades really cross.
fn meet(r: &Rules, f: &[Fighter; 2], i: usize, plan: &mut Plan) {
    let (d, a) = (&f[i], &f[1 - i]);
    if a.phase != SWING || a.spent != 0 || a.t <= r.strike.hang || !covers(r, d, a.side, a.stab) {
        return;
    }
    let (x, y) = (a.pose(r), d.pose(r));
    if (x.hand - y.hand).length() > 260_000 {
        return;
    }
    let to = x.hand.lerp(x.tip, 7, 10) - y.hand;
    let yaw = turn(atan2(to.x, to.z), d.body);
    let pitch = atan2(to.y, hyp(to.x, to.z));
    let most = r.guard.seek * 1000;
    plan.yaw += (yaw - plan.yaw).clamp(-most, most);
    plan.pitch += (pitch - plan.pitch).clamp(-most, most);
    plan.accel = r.strike.swing_accel;
    plan.top = r.strike.swing_top;
}
fn arms(r: &Rules, f: &mut Fighter, i: &Plan) {
    let s = &r.strength_pct;
    let w = &r.weapon;
    let (yaw, pitch, reach) = (i.yaw, i.pitch, i.reach);
    let fit = if f.phase == SWING { 100 } else { (s.tired + (100 - s.tired) * f.stamina / 100_000) * f.arm(r) / 100 };
    let k = i.accel * fit / 100;
    let c = cos(f.pitch).abs().max(Q * 35 / 100);
    let (ey, ep) = (((yaw - f.yaw) * c) >> 20, pitch - f.pitch);
    let e = hyp(ey, ep);
    let (a, top) = (w.accel * 1000 * k / 100, w.top_speed * 1000 * i.top / 100 * fit / 100);
    // fastest speed from which the blade can still stop at the target; gentle at the very end
    let want = ((2 * a / 1000 * e / 1000) as u64).isqrt() as i64 * 1000;
    let want = want.min(e * 14).min(top);
    let (mut wy, mut wp) = if e == 0 { (0, 0) } else { (ey * want / e, ep * want / e) };
    if f.alive {
        wy += ((f.aim_vy * c) >> 20) * s.follow / 100;
        wp += f.aim_vp * s.follow / 100;
        let h = hyp(wy, wp);
        if h > top {
            wy = wy * top / h;
            wp = wp * top / h
        }
    }
    let vy = (f.wy * c) >> 20;
    let (dy, dp) = (wy - vy, wp - f.wp);
    let (d, cap) = (hyp(dy, dp), a / (HZ * PARTS));
    let (dy, dp) = if d <= cap { (dy, dp) } else { (dy * cap / d, dp * cap / d) };
    f.wy += dy * Q / c;
    f.wp += dp;
    let ar = &r.arms;
    let goal = reach * MM;
    let er = goal - f.reach;
    let ra = ar.reach_accel * MM * k / 100;
    let want = (((2 * ra) as u128 * er.unsigned_abs() as u128).isqrt() as i64)
        .min(er.abs() * 18)
        .min(ar.reach_speed * MM * k / 100)
        * er.signum();
    f.wr = toward(f.wr, want, ra / (HZ * PARTS));
    f.lift +=
        ((i.lift - f.lift) / 18).clamp(-r.arms.lift_speed * MM / (HZ * PARTS), r.arms.lift_speed * MM / (HZ * PARTS));
    clamp_blade(r, f);
}
fn keep_apart(r: &Rules, f: &mut [Fighter; 2], live: usize) {
    let (dx, dz) = (f[0].x - f[1].x, f[0].z - f[1].z);
    let d = hyp(dx, dz);
    let g = r.mv.body_gap * MM;
    if d < g && f[0].alive && f[1].alive {
        let (nx, nz) = if d == 0 { (0, -Q) } else { (dx * Q / d, dz * Q / d) };
        let p = (g - d) / live as i64 + 1;
        f[0].x += nx * p / Q;
        f[0].z += nz * p / Q;
        if live == 2 {
            f[1].x -= nx * p / Q;
            f[1].z -= nz * p / Q
        }
    }
    for a in f.iter_mut().take(live) {
        let d = hyp(a.x, a.z);
        let l = r.mv.arena_radius * MM;
        if d > l {
            a.x = a.x * l / d;
            a.z = a.z * l / d
        }
    }
}
/// Speed of the other side's blade point when it is a ghost.
fn ghost_speed(r: &Rules, g: &Ghost, s: i64) -> V3 {
    let (a, b) = (g.0.pose(r), g.1.pose(r));
    (b.hand.lerp(b.tip, s, 65536) - a.hand.lerp(a.tip, s, 65536)).mul(HZ, 1)
}

/// A guard in the right place stops the strike, whatever the exact angle of the blades. The strike ends where it would
/// have reached the guard, before it can touch the body.
fn guards(r: &Rules, f: &mut [Fighter; 2], ghost: Option<&Ghost>, out: &mut Vec<Contact>) {
    // two strikes at the same time from sides that meet: the blades crash together and nobody is hurt
    let ready = |a: &Fighter| a.phase == SWING && a.spent == 0 && a.t > r.strike.hang;
    if ready(&f[0])
        && ready(&f[1])
        && (f[0].t - f[1].t).abs() <= r.strike.together
        && turn(f[0].side, -f[1].side).abs() <= r.guard.width * 1000
        && (gap(r, &f[0], &f[1]).min(gap(r, &f[1], &f[0])) < 2 * r.guard.reach * MM)
    {
        let (x, y) = (f[0].pose(r), f[1].pose(r));
        let (_, _, p, q) = closest(x.hand, x.tip, y.hand, y.tip);
        let way = blade_speed(r, &f[0], 50_000);
        out.push(Contact {
            kind: Kind::Clash,
            by: 0,
            part: 255,
            pos: p.lerp(q, 1, 2),
            dir: way.unit(),
            speed: way.length(),
            damage: 0,
        });
        blocked(r, &mut f[0], false);
        if ghost.is_none() {
            blocked(r, &mut f[1], false)
        } else {
            f[1].spent = 1
        }
        return;
    }
    for by in 0..2 {
        let d = 1 - by;
        let a = &f[by];
        if a.phase != SWING || a.spent != 0 || a.t <= r.strike.hang || !covers(r, &f[d], a.side, a.stab) {
            continue;
        }
        let (x, y) = (a.pose(r), f[d].pose(r));
        let (_, _, p, q) = closest(x.hand, x.tip, y.hand, y.tip);
        if (p - q).length() > (r.contact.blade_gap + 15) * MM && gap(r, a, &f[d]) > r.guard.reach * MM {
            continue;
        }
        // a client keeps seeing the same strike until the server's answer comes: it counts once
        if ghost.is_some() {
            if f[d].stopped > 0 {
                f[by].spent = 1;
                continue;
            }
            f[d].stopped = 30;
        }
        let a = &f[by];
        let way = blade_speed(r, a, 50_000);
        out.push(Contact {
            kind: Kind::Block,
            by,
            part: 255,
            pos: p.lerp(q, 1, 2),
            dir: way.unit(),
            speed: way.length(),
            damage: 0,
        });
        if ghost.is_none() || by == 0 {
            catch(r, &mut f[by])
        } else {
            f[by].spent = 1
        }
    }
}
/// Blade against blade. Returns the closing speed (at least 1) if they touch.
fn blades(r: &Rules, f: &mut [Fighter; 2], pair: &Pair, ghost: Option<&Ghost>, first: bool) -> i64 {
    let (a, b) = (f[0].pose(r), f[1].pose(r));
    let (s, t, p, q) = closest(a.hand, a.tip, b.hand, b.tip);
    let gap = r.contact.blade_gap * MM;
    let d = (p - q).length();
    if d >= gap {
        return 0;
    }
    let n = if d < MM { v(f[0].x - f[1].x, 0, f[0].z - f[1].z).unit() } else { (p - q).unit() };
    let (la, lb) = (lever(r, &f[0], s, n), lever(r, &f[1], t, n));
    let ka = la.k + body_k(r, n);
    let kb = if ghost.is_some() { 0 } else { lb.k + body_k(r, n) };
    let k = ka + kb;
    let vb = match ghost {
        Some(g) => ghost_speed(r, g, t),
        None => blade_speed(r, &f[1], t),
    };
    let near = -(blade_speed(r, &f[0], s) - vb).along(n);
    if near > 0 {
        let bounce = if first && pair.bind == 0 && near > 1500 * MM && f[0].phase != SWING && f[1].phase != SWING {
            r.contact.bounce_pct
        } else {
            0
        };
        let j = near * (100 + bounce) / 100;
        give(r, &mut f[0], &la, n, j, k, true);
        if ghost.is_none() {
            give(r, &mut f[1], &lb, n, -j, k, true)
        }
    }
    let deep = gap - d + 20;
    give(r, &mut f[0], &la, n, deep, k, false);
    if ghost.is_none() {
        give(r, &mut f[1], &lb, n, -deep, k, false)
    }
    clamp_blade(r, &mut f[0]);
    if ghost.is_none() {
        clamp_blade(r, &mut f[1])
    }
    near.max(1)
}
/// Blade of `by` against the body of the other.
fn bodies(r: &Rules, f: &mut [Fighter; 2], by: usize, ghost: Option<&Ghost>, out: &mut Vec<Contact>) -> bool {
    let other = 1 - by;
    let mut any = false;
    // closest part first, so the arm in front of the chest is hit and not the chest
    if hyp(f[0].x - f[1].x, f[0].z - f[1].z) > 230_000 {
        return false;
    }
    let p0 = f[by].pose(r);
    let theirs = f[other].pose(r);
    let mid = v(f[other].x, 120_000, f[other].z);
    if {
        let (_, _, x, y) = closest(p0.hand, p0.tip, mid, mid + v(0, 1, 0));
        hyp(x.x - y.x, x.z - y.z)
    } > 75_000
    {
        return false;
    }
    let mut pose = p0;
    for i in 0..7 {
        let (s0, e0, rad) = f[other].part_with(&theirs, i);
        let (s, _, p, q) = closest(pose.hand, pose.tip, s0, e0);
        let rad = (rad - r.contact.bite) * MM;
        let d = (p - q).length();
        if d >= rad {
            continue;
        }
        any = true;
        let n = if d < MM { v(f[by].x - f[other].x, 0, f[by].z - f[other].z).unit() } else { (p - q).unit() };
        let moving = match ghost {
            Some(ghost) if by == 1 => ghost_speed(r, ghost, s),
            _ => blade_speed(r, &f[by], s),
        };
        let body = v(f[other].vx + f[other].kx, 0, f[other].vz + f[other].kz);
        let near = -(moving - body).along(n);
        let own = moving - v(f[by].vx, 0, f[by].vz);
        let speed = near.max(own.length() / 2);
        if near > 300 * MM {
            let k = &r.strike;
            let g = &f[by];
            let real =
                g.phase == SWING && g.spent == 0 && g.t > k.hang + k.live && !covers(r, &f[other], g.side, g.stab); // anything else is only a push
            if real || speed > 1200 * MM && g.phase != SWING && g.t % 20 == 0 {
                let damage = if real { damage(r, g, &f[other], i) } else { 0 };
                out.push(Contact {
                    kind: if real { Kind::Hit } else { Kind::Slap },
                    by,
                    part: i as u8,
                    pos: q + n.mul(rad, Q),
                    dir: own.unit(),
                    speed,
                    damage,
                });
                if real {
                    f[by].spent = 1;
                    if by == 0 || ghost.is_none() {
                        let k = r.contact.bite_keep_pct;
                        f[by].wy = f[by].wy * k / 100;
                        f[by].wp = f[by].wp * k / 100
                    }
                }
            }
        }
        let l = lever(r, &f[by], s, n);
        let give_by = ghost.is_none() || by == 0;
        let give_other = ghost.is_none();
        let ka = l.k + body_k(r, n);
        let kb = body_k(r, n);
        let k = if give_by { ka } else { 0 } + if give_other { kb } else { 0 };
        if k == 0 {
            continue;
        }
        let near = -(if by == 1 && ghost.is_some() { moving } else { blade_speed(r, &f[by], s) } - body).along(n);
        if near > 0 && give_by {
            give(r, &mut f[by], &l, n, near, k, true)
        }
        if give_by {
            give(r, &mut f[by], &l, n, rad - d + 20, k, false);
            clamp_blade(r, &mut f[by])
        }
        pose = f[by].pose(r);
        if give_other {
            let b = (rad - d + 20) * kb / k;
            f[other].x -= n.x * b / Q;
            f[other].z -= n.z * b / Q
        }
    }
    any
}
