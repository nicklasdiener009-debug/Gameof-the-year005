//! Lifts: a tower between two openings at different heights, with trays on a chain that goes round in it.
//!
//! In the simulation a lift is a belt that rises. Its line may be slanted, but goods are lifted straight up. So what is
//! drawn is another way between the same ends: over a belt at the lower height to the foot, up on a tray, over the wheel
//! in the head and out. It is longer, so everything on it is faster by as much, and goods come and go when the
//! simulation says so. In between each takes the next free tray.
//!
//! Ways are measured by the chain. Between whole metres there is always a tray, so it is told once for the whole tower.

use crate::belt::{OnBelt, Path, Piece, BELT_CYCLE};
use crate::marks::Model;
use crate::vec3::{Facing, Vec3};

/// The openings of foot and head are so high above their floor, and so far from the middle of the tower.
const OPENING: f32 = 1.0;
/// Height of the foot.
const FOOT: f32 = 2.0;
/// The chain has run so far, in metres, when a tray stands level with the comb on which goods wait for it.
const LEVEL: f32 = 0.36;
/// Goods closer than this on the chain share a tray, each so far to its side.
const SHARE: f32 = 0.5;
const ASIDE: f32 = 0.2;
/// Goods that queue behind the trays are not closer than this.
const QUEUE: f32 = 0.35;

/// The models of a lift.
#[derive(Clone, Copy, Debug)]
pub struct Parts<'a> {
    pub tower: u32,
    pub foot: (u32, &'a Model),
    pub head: (u32, &'a Model),
    /// For the way to its foot.
    pub belt: u32,
}

/// One copy of a model in it.
#[derive(Clone, Copy, Debug)]
pub struct Copy {
    pub model: u32,
    pub at: Vec3,
    pub facing: Facing,
    pub length: f32,
    /// For a piece of the belt before its foot: metres from the beginning of that, and the slants of its ends.
    belt: Option<(f32, [f32; 2])>,
}

/// Where a good is drawn: how far on the way, and how far to the side.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
struct Seat {
    far: f32,
    aside: f32,
}

#[derive(Clone, Debug)]
pub struct Lift {
    pub copies: Vec<Copy>,
    /// The belt at its foot, as goods go.
    pub run: Option<Path>,
    /// Metres by the chain, and the place there, as goods go.
    way: Vec<(f32, Vec3)>,
    /// Where goods wait for a tray.
    wait: f32,
    /// Where they leave it. From here on they lie one behind the other.
    leave: f32,
    /// A place on the way at which a tray is when the chain begins its round.
    tray: f32,
    /// Way of the chain for a metre of the simulation; below 0 when goods go down.
    pub pace: f32,
    /// As goods go through the tower.
    facing: Facing,
    seats: Vec<Seat>,
}

/// A good at the end of a tick.
#[derive(Clone, Copy, Debug)]
pub struct Lifted {
    pub at: Vec3,
    pub moved: Vec3,
    pub facing: Facing,
}

impl Lift {
    /// `None` when the models have no way for goods.
    pub fn new(points: &[Vec3], parts: Parts) -> Option<Self> {
        let whole = Path::new(points)?.length();
        let mut points = points.to_vec();
        let down = points[points.len() - 1].y < points[0].y;
        if down {
            points.reverse();
        }
        let (into, out) = (parts.foot.1.ways.into.first()?, parts.head.1.ways.out.first()?);
        let (low, last) = (points[0].y, points[points.len() - 1]);
        // Seen from above.
        let mut plan: Vec<Vec3> = vec![];
        for p in points.iter().map(|p| Vec3::new(p.x, low, p.z)) {
            if plan.last().is_none_or(|&b: &Vec3| (p - b).length() > 0.05) {
                plan.push(p);
            }
        }
        let n = plan.len();
        let step = if n > 1 { plan[n - 1] - plan[n - 2] } else { Vec3::ZERO };
        let along = if n > 1 { step * (1.0 / step.length()) } else { Vec3::new(0.0, 0.0, 1.0) };
        let turn = Facing::along(along).turn;
        let foot = Vec3::new(last.x, low - OPENING, last.z) - along * OPENING;
        let head = Vec3::new(foot.x, last.y - OPENING, foot.z);

        let mut run = plan;
        run.truncate((n - 1).max(1));
        // Too close below its end there is no room for its opening, and goods go straight to the comb.
        let mut stops: Vec<Vec3> = into.places().map(|p| foot + p.turned(turn)).collect();
        if step.length() < 2.0 * OPENING - 0.05 {
            stops.drain(..stops.len().saturating_sub(2));
        }
        let beginning = run[0];
        run.push(stops[0]);
        let belt = Path::new(&run).filter(|p| step.length() > 2.0 * OPENING - 0.05 && p.length() > 0.05);

        let rise = head.y - foot.y - FOOT;
        let count = rise.round().max(if rise > 0.05 { 1.0 } else { 0.0 });
        let mut way = vec![(0.0, beginning)];
        let go = |way: &mut Vec<(f32, Vec3)>, to: Vec3| {
            let (far, at) = way[way.len() - 1];
            if (to - at).length() > 1e-3 {
                way.push((far + (to - at).length(), to));
            }
        };
        run[1..].iter().chain(&stops[1..]).for_each(|&p| go(&mut way, p));
        let comb = way[way.len() - 2].0;
        // The chain counts whole metres in the tower, also where its pieces are stretched a little.
        let mut over = out.places().map(|p| head + p.turned(turn));
        if let Some(first) = over.next() {
            way.push((way[way.len() - 1].0 + count, first));
        }
        over.for_each(|p| go(&mut way, p));
        let total = way[way.len() - 1].0;

        // The last place before its opening at which goods are level.
        let last_comb = way.iter().rev().take_while(|w| (w.1.y - last.y).abs() < 1e-3).last().map_or(total, |w| w.0);

        let level = Facing { turn, rise: 0.0 };
        let copy = |model, at, facing, length| Copy { model, at, facing, length, belt: None };
        let mut copies = vec![copy(parts.foot.0, foot, level, 1.0), copy(parts.head.0, head, level, 1.0)];
        let up = Facing { turn, rise: std::f32::consts::FRAC_PI_2 };
        let long = rise / count.max(1.0);
        copies.extend((0..count as u32).map(|i| copy(parts.tower, foot + Vec3::up(FOOT + long * i as f32), up, long)));

        let mut lift = Self {
            copies,
            run: belt,
            way,
            wait: comb,
            leave: last_comb,
            tray: comb - LEVEL,
            // At the latest a tray comes after a metre.
            pace: (total + 1.0) / whole,
            facing: level,
            seats: vec![],
        };
        if down {
            lift.way = lift.way.iter().rev().map(|w| (total - w.0, w.1)).collect();
            lift.run = lift.run.and_then(|p| Path::new(&p.places().rev().collect::<Vec<_>>()));
            (lift.wait, lift.leave) = (total - last_comb, total - comb);
            (lift.tray, lift.pace) = (total - lift.tray, -lift.pace);
            lift.facing.turn += std::f32::consts::PI;
        }
        let pieces = lift.run.iter().flat_map(Path::pieces);
        let pieces: Vec<Copy> = pieces
            .map(|Piece { at, facing, length, far, slant }| Copy {
                model: parts.belt,
                at,
                facing,
                length,
                belt: Some((far, slant)),
            })
            .collect();
        lift.copies.extend(pieces);
        Some(lift)
    }

    /// The numbers of a copy, from the round of the chain and its speed.
    pub fn data(&self, copy: &Copy, phase: f32, rate: f32) -> [f32; 4] {
        let sign = self.pace.signum();
        match copy.belt {
            Some((far, slant)) => [(sign * phase - far / BELT_CYCLE).rem_euclid(1.0), sign * rate, slant[0], slant[1]],
            None => [phase.rem_euclid(1.0), rate, 0.0, 0.0],
        }
    }

    fn length(&self) -> f32 {
        self.way[self.way.len() - 1].0
    }

    fn at(&self, far: f32) -> (Vec3, Vec3) {
        let i = self.way.partition_point(|w| w.0 < far).clamp(1, self.way.len() - 1);
        let ((from, a), (to, b)) = (self.way[i - 1], self.way[i]);
        (a.lerp(b, ((far - from) / (to - from).max(1e-6)).clamp(0.0, 1.0)), b - a)
    }

    fn shown(&self, seat: Seat) -> (Vec3, Facing) {
        let (at, way) = self.at(seat.far);
        let run = self.run.as_ref().map_or(0.0, Path::length);
        let facing = if seat.far < run { Facing::carried(way) } else { self.facing };
        (at + Vec3::new(seat.aside, 0.0, 0.0).turned(facing.turn), facing)
    }

    /// The goods at the end of a tick, from its end to its start. `left` went since the last one, `moved` is what each
    /// moved in the simulation, `chain` how far the chain is in its round, and `ran` its way in this tick.
    pub fn tick(&mut self, goods: &[OnBelt], moved: &[f32], left: usize, chain: f32, ran: f32) -> Vec<Lifted> {
        let (total, pace, ran) = (self.length(), self.pace.abs(), ran.abs());
        let tray = self.tray + chain * self.pace.signum();
        let before = |place: f32| tray + (place - tray).floor();
        let old = std::mem::take(&mut self.seats);
        let mut seats: Vec<Seat> = Vec::with_capacity(goods.len());
        for (n, (g, moved)) in goods.iter().zip(moved).enumerate() {
            let goal = g.at * pace;
            let far = match old.get(n + left).map(|s| s.far) {
                // Seen for the first time.
                None if goal <= self.wait => goal,
                None => before(goal).max(self.wait),
                Some(far) if *moved <= 0.0 => far,
                Some(far) if far < self.wait => goal.min(self.wait).max(far),
                Some(far) if far > self.leave => far + (goal - far).clamp(0.0, 1.5 * ran),
                Some(far) => {
                    // The tray it is on, or the next one if it fell behind.
                    let near = tray + (far + ran - tray).round();
                    let mine = if far == self.wait || (goal - 0.5 - near).abs() > 1.0 { before(goal) } else { near };
                    far + (mine - far).clamp(0.0, 2.5 * ran)
                }
            };
            let first = seats.last().map_or(total, |s| s.far - QUEUE);
            let far = if far > self.leave { far.min(first.max(self.leave)) } else { far };
            seats.push(Seat { far: far.max(old.get(n + left).map_or(0.0, |s| s.far)).min(total), aside: 0.0 });
        }
        for n in 1..seats.len() {
            let apart = (seats[n - 1].far - seats[n].far).abs();
            let aside = ASIDE * (1.0 - apart / SHARE).max(0.0);
            // The next belt takes it from the middle.
            seats[n - 1].aside -= aside * ((total - seats[n - 1].far) / SHARE).min(1.0);
            seats[n].aside += aside;
        }
        for (n, seat) in seats.iter_mut().enumerate() {
            let was = old.get(n + left).map_or(0.0, |s| s.aside);
            seat.aside = seat.aside.clamp(was - ran, was + ran);
        }
        let out = seats.iter().zip(goods).zip(moved).enumerate().map(|(n, ((seat, g), &moved))| {
            let (at, facing) = self.shown(*seat);
            // Whoever is new came from the belt before it.
            let new = Seat { far: (g.at - moved) * pace, aside: 0.0 };
            let was = old.get(n + left).copied().or((moved > 0.0 && g.at <= moved).then_some(new));
            Lifted { at, moved: was.map_or(Vec3::ZERO, |w| at - self.shown(w).0), facing }
        });
        let out = out.collect();
        self.seats = seats;
        out
    }

    pub fn forget(&mut self) {
        self.seats.clear();
    }
}
