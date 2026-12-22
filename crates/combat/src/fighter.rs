//! One fighter: what is known about it, and where its blade and body are.
use crate::maths::*;
use crate::numbers::Rules;

pub const HZ: i64 = 60;
pub const PARTS: i64 = 4;
pub const POWER: u8 = 1;
pub const BRACE: u8 = 2;
pub const DODGE: u8 = 4;
/// What a client may send for one step. `seen` = the enemy step its screen showed.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Input {
    pub seen: u32,
    pub yaw: i32,
    pub pitch: i32,
    pub face: i32,
    pub reach: i8,
    pub buttons: u8,
    pub left: i8,
    pub forward: i8,
}
impl Input {
    /// Anything a client sends is forced into the allowed range here.
    pub fn clean(mut self, r: &Rules) -> Input {
        let l = &r.limits;
        self.yaw = self.yaw.clamp(-(l.yaw * 1000) as i32, (l.yaw * 1000) as i32);
        self.pitch = self.pitch.clamp((l.pitch_low * 1000) as i32, (l.pitch_high * 1000) as i32);
        self.face = (self.face as i64).rem_euclid(TURN) as i32;
        self.reach = self.reach.clamp(-1, 1);
        self.buttons &= 7;
        self.left = self.left.clamp(-100, 100);
        self.forward = self.forward.clamp(-100, 100);
        self
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Fighter {
    pub x: i64,
    pub z: i64,
    pub vx: i64,
    pub vz: i64,
    pub kx: i64,
    pub kz: i64, // place, own speed, knock speed (u, u/s)
    pub body: i64,
    pub turning: i64, // facing, turn speed
    pub yaw: i64,
    pub pitch: i64,
    pub wy: i64,
    pub wp: i64, // blade direction from the body, and speeds
    pub aim_y: i64,
    pub aim_p: i64,
    pub aim_vy: i64,
    pub aim_vp: i64, // where the hand wants the blade, and how fast that place moves
    pub reach: i64,
    pub wr: i64,
    pub lift: i64, // hands further out, and higher
    pub stamina: i64,
    pub rest: i64,        // 1/1000 points; steps without effort
    pub health: [i64; 7], // 1/100 points
    pub dodge: i64,
    pub dodge_x: i64,
    pub dodge_z: i64, // >0 dodging, <0 resting
    pub spent: i64,   // 1: this strike has already met something
    pub phase: i64,
    pub t: i64,
    pub side: i64,
    pub stab: bool, // part of the strike, steps in it, where it comes from
    pub from: [i64; 4],
    pub at_commit: [i64; 2], // hand path: start place and speed; the wish when it was committed
    pub guard: i64,
    pub guard_side: i64,
    pub quick: i64,
    pub life: i64,
    pub stopped: i64, // steps the guard is up (<0: just let go); short wind-up left; life
    /// What a stopped strike leads to starts for both sides at the same step: `lag` steps after the blades met, the
    /// longer of the two delays, set by the server. Until then `fate` waits here and `due` counts down.
    pub fate: i64,
    pub due: i64,
    pub lag: i64,
    pub braced: bool,
    pub power: bool,
    pub alive: bool,
}
/// Fates: thrown back, laid open after a parry, own guard broken, free for a quick answer, free again.
pub const BACK: i64 = 1;
pub const LAID_OPEN: i64 = 2;
pub const BROKEN: i64 = 3;
pub const ANSWER: i64 = 4;
pub const READY: i64 = 5;
pub const FREE: i64 = 0;
pub const WIND: i64 = 1;
pub const SWING: i64 = 2;
pub const RECOVER: i64 = 3;
pub const OPEN: i64 = 4;
/// Where on the clock a blade direction lies: 0 above, 90 left, -90 right, 180 below. None in the middle.
pub fn side_of(yaw: i64, pitch: i64) -> Option<i64> {
    let y = pitch - 30_000;
    if hyp(yaw, y) < 10_000 {
        None
    } else {
        Some(atan2(yaw, y))
    }
}
impl Fighter {
    pub fn later(&mut self, r: &Rules, fate: i64, wait: i64) {
        self.fate = fate;
        self.due = wait;
        if wait <= 0 {
            self.arrive(r)
        }
    }
    /// The waiting result takes effect.
    pub(crate) fn arrive(&mut self, r: &Rules) {
        match self.fate {
            BACK => {
                self.enter(RECOVER);
                self.spent = 1
            }
            LAID_OPEN => {
                self.enter(OPEN);
                self.t = r.strike.broken - r.strike.open;
                self.spent = 1
            }
            BROKEN => self.enter(OPEN),
            ANSWER => {
                self.quick = r.guard.answer;
                if self.phase == WIND {
                    self.spent = self.spent.max(-r.strike.wind_answer)
                }
            }
            _ => {}
        }
        self.fate = 0;
        self.due = 0;
    }
    pub(crate) fn enter(&mut self, phase: i64) {
        self.phase = phase;
        self.t = 0;
        self.from = [self.aim_y, self.aim_p, self.aim_vy / HZ, self.aim_vp / HZ];
        if phase != FREE {
            self.guard = self.guard.min(0)
        }
    }
    /// Can be hurt more: beaten back, exhausted, or after a heavy miss.
    pub fn is_open(&self) -> bool {
        self.phase == OPEN || self.phase == RECOVER && self.spent == 0
    }
    /// Between two places on a round path: starts with the speed the hand has, arrives with speed `tv` (per step).
    pub(crate) fn path(&self, to: [i64; 2], tv: [i64; 2], n: i64) -> [i64; 2] {
        let n = n.max(1);
        let u = (self.t.min(n) << 12) / n;
        let (u2, u3) = ((u * u) >> 12, (((u * u) >> 12) * u) >> 12);
        let one = 4096;
        [0, 1].map(|k| {
            (self.from[k] * (2 * u3 - 3 * u2 + one)
                + self.from[k + 2] * n * (u3 - 2 * u2 + u)
                + to[k] * (3 * u2 - 2 * u3)
                + tv[k] * n * (u3 - u2))
                >> 12
        })
    }
}
pub struct Pose {
    pub hand: V3,
    pub tip: V3,
    pub hand_dir: V3,
}
impl Fighter {
    pub fn new(r: &Rules, who: usize) -> Fighter {
        let s = if who == 0 { -1 } else { 1 };
        let mut f = Fighter {
            z: s * r.mv.start_gap * MM / 2,
            body: if who == 0 { 0 } else { 180_000 },
            pitch: 50_000,
            aim_p: 50_000,
            stamina: 100_000,
            alive: true,
            life: r.life * 1000,
            ..Default::default()
        };
        for i in 0..7 {
            f.health[i] = r.health[i] * 100
        }
        f
    }
    pub fn pose_at(&self, r: &Rules, yaw: i64, pitch: i64) -> Pose {
        let a = &r.arms;
        let hd =
            dir(self.body + yaw * a.hand_yaw_pct / 100, pitch * a.hand_pitch_pct / 100 + a.hand_pitch_offset * 1000);
        let hand = v(self.x, a.shoulder_height * MM + self.lift, self.z) + hd.mul(a.hand_distance * MM + self.reach, Q);
        Pose { hand, tip: hand + dir(self.body + yaw, pitch).mul(r.weapon.length * MM, Q), hand_dir: hd }
    }
    pub fn pose(&self, r: &Rules) -> Pose {
        self.pose_at(r, self.yaw, self.pitch)
    }
    pub fn tip_speed(&self) -> i64 {
        hyp((self.wy * cos(self.pitch)) >> 20, self.wp) / 1000 * 1745 * 13 / 10
    }
    pub fn arm(&self, r: &Rules) -> i64 {
        let m = (self.health[3] * 100 / (r.health[3] * 100)).min(self.health[4] * 100 / (r.health[4] * 100)).max(0);
        r.strength_pct.arm_hurt + (100 - r.strength_pct.arm_hurt) * m / 100
    }
    pub fn leg(&self, r: &Rules) -> i64 {
        let m = (self.health[5] * 100 / (r.health[5] * 100)).min(self.health[6] * 100 / (r.health[6] * 100)).max(0);
        r.strength_pct.leg_hurt + (100 - r.strength_pct.leg_hurt) * m / 100
    }
    fn local(&self, left: i64, up: i64, front: i64) -> V3 {
        let (s, c) = (sin(self.body), cos(self.body));
        v(
            self.x + ((left * MM * c + front * MM * s) >> 20),
            up * MM,
            self.z + ((-left * MM * s + front * MM * c) >> 20),
        )
    }
    /// Seven hit parts: start, end, radius in mm.
    pub fn part(&self, r: &Rules, i: usize) -> (V3, V3, i64) {
        self.part_with(&self.pose(r), i)
    }
    pub(crate) fn part_with(&self, pose: &Pose, i: usize) -> (V3, V3, i64) {
        match i {
            0 => (self.local(0, 1610, 30), self.local(0, 1720, 30), 105),
            1 => (self.local(0, 1200, 0), self.local(0, 1420, 0), 165),
            2 => (self.local(0, 960, 0), self.local(0, 1130, 0), 150),
            3 => {
                let d = (pose.hand - pose.tip).unit();
                let s = self.local(190, 1420, 0);
                (s, s.lerp(pose.hand + d.mul(160 * MM, Q), 4, 5), 50)
            }
            4 => {
                let s = self.local(-190, 1420, 0);
                (s, s.lerp(pose.hand, 4, 5), 50)
            }
            5 => (self.local(100, 880, 0), self.local(130, 90, 170), 75),
            _ => (self.local(-100, 880, 0), self.local(-140, 90, -150), 75),
        }
    }
}

pub fn mix(a: &Fighter, b: &Fighter, n: i64, d: i64) -> Fighter {
    let l = |p: i64, q: i64| p + (q - p) * n / d;
    let mut f = *b;
    f.x = l(a.x, b.x);
    f.z = l(a.z, b.z);
    f.body = a.body + turn(b.body, a.body) * n / d;
    f.yaw = l(a.yaw, b.yaw);
    f.pitch = l(a.pitch, b.pitch);
    f.reach = l(a.reach, b.reach);
    f.lift = l(a.lift, b.lift);
    f.aim_y = l(a.aim_y, b.aim_y);
    f.aim_p = l(a.aim_p, b.aim_p);
    f
}
pub fn blend(a: &Fighter, b: &Fighter, n: i64, d: i64) -> Fighter {
    let mut f = mix(a, b, n, d);
    if a.alive {
        f.alive = if n >= d { b.alive } else { a.alive }
    }
    f
}
