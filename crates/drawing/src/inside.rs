//! Goods on their way through a machine: from the belt to the place where they change, and out again
//! as the product. Nothing appears or vanishes in the open.
//!
//! The simulation only counts what lies in a machine's stores and how far its work is. The places
//! follow from that and from the marks in the model.

use crate::vec3::Vec3;
use std::collections::VecDeque;

/// Metres between goods that queue.
const GAP: f32 = 0.4;
/// Share of the work after which the goods change, if the model doesn't say.
const CHANGE: f32 = 0.5;
/// A model may let its goods drop this far onto the belt.
const LARGEST_DROP: f32 = 0.3;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Stop {
    pub at: Vec3,
    /// Part of the work that is done when a good passes here.
    pub share: Option<f32>,
    pub hot: f32,
}

#[derive(Clone, Copy, Debug)]
struct Step {
    at: Vec3,
    /// Metres from the start of the way.
    far: f32,
    share: f32,
    hot: f32,
}

/// From an opening to the place where goods change, or back.
#[derive(Clone, Debug, Default)]
pub struct Way {
    stops: Vec<Step>,
    /// Metres from the start where goods wait for their turn.
    wait: f32,
}

impl Way {
    /// `wait` counts in `marks`.
    pub fn inwards(port: Vec3, marks: &[Stop], wait: Option<usize>, hot: bool) -> Self {
        let mut stops = vec![Stop { at: port, share: None, hot: 0.0 }];
        let mut wait = wait.map_or(0, |w| w + 1);
        if marks.is_empty() {
            let middle = Vec3::new(0.0, port.y, 0.0);
            stops.push(Stop { at: port.lerp(middle, 0.5), share: None, hot: 0.0 });
            stops.push(Stop { at: middle, share: None, hot: if hot { 1.0 } else { 0.0 } });
            wait = 1;
        } else {
            stops.extend(marks);
        }
        stops[wait].share = Some(0.0);
        let last = stops.len() - 1;
        stops[last].share = stops[last].share.or(Some(CHANGE));
        Self::new(&stops, wait)
    }

    pub fn outwards(port: Vec3, marks: &[Stop], change: f32, hot: bool) -> Self {
        let mut stops = marks.to_vec();
        if stops.is_empty() {
            let hot = if hot { 1.0 } else { 0.0 };
            stops.push(Stop { at: Vec3::new(0.0, port.y, 0.0), share: None, hot });
        }
        stops[0].share = stops[0].share.or(Some(change));
        let last = stops[stops.len() - 1];
        // From a ledge above the belt the good falls the last bit; see `belt`.
        let height = last.at.y.clamp(port.y, port.y + LARGEST_DROP);
        stops.push(Stop { at: Vec3::new(port.x, height, port.z), share: Some(1.0), hot: last.hot * 0.85 });
        Self::new(&stops, 0)
    }

    fn new(stops: &[Stop], wait: usize) -> Self {
        let mut far = 0.0;
        let mut out: Vec<Step> = vec![];
        for (i, s) in stops.iter().enumerate() {
            far += out.last().map_or(0.0, |b| (s.at - b.at).length());
            let share = s.share.unwrap_or_else(|| {
                // Evenly between the stops around it that know theirs.
                let before = out.last().map_or(0.0, |b| b.share);
                let next = stops[i..].iter().position(|s| s.share.is_some()).unwrap_or(1);
                let goal = stops[i..].iter().find_map(|s| s.share).unwrap_or(1.0);
                before + (goal - before) / (next + 1) as f32
            });
            // Damaged numbers must not make goods run backwards.
            let share = if i <= wait { 0.0 } else { share.clamp(out.last().map_or(0.0, |b| b.share), 1.0) };
            out.push(Step { at: s.at, far, share, hot: s.hot.clamp(0.0, 1.0) });
        }
        Self { wait: out[wait].far, stops: out }
    }

    pub fn length(&self) -> f32 {
        self.stops[self.stops.len() - 1].far
    }

    /// Part of the work that is done when goods get to the end.
    pub fn end_share(&self) -> f32 {
        self.stops[self.stops.len() - 1].share
    }

    pub(crate) fn places(&self) -> impl Iterator<Item = Vec3> + '_ {
        self.stops.iter().map(|s| s.at)
    }

    pub fn start(&self) -> Vec3 {
        self.stops[0].at
    }

    pub fn end(&self) -> (Vec3, f32) {
        let last = self.stops[self.stops.len() - 1];
        (last.at, last.hot)
    }

    /// Place, direction and heat, some metres from the start.
    pub(crate) fn at(&self, far: f32) -> (Vec3, Vec3, f32) {
        let i = self.stops[1..self.stops.len() - 1].iter().take_while(|s| s.far <= far).count();
        let (a, b) = (self.stops[i], self.stops[i + 1]);
        let part = ((far - a.far) / (b.far - a.far).max(1e-6)).clamp(0.0, 1.0);
        (a.at.lerp(b.at, part), b.at - a.at, a.hot + (b.hot - a.hot) * part)
    }

    /// Metres from the start after this part of the work.
    fn far(&self, progress: f32) -> f32 {
        let i = self.stops[1..self.stops.len() - 1].iter().take_while(|s| s.share <= progress).count();
        let (a, b) = (self.stops[i], self.stops[i + 1]);
        let part = ((progress - a.share) / (b.share - a.share).max(1e-6)).clamp(0.0, 1.0);
        a.far + (b.far - a.far) * part
    }
}

/// The openings of a model for goods, in the order of their numbers.
#[derive(Clone, Debug, Default)]
pub struct Ways {
    pub into: Vec<Way>,
    pub out: Vec<Way>,
}

/// What lies at one opening, and what one piece of work takes from it or adds to it.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Store {
    pub good: u16,
    pub count: u32,
    pub per_work: u32,
}

/// What the simulation knows about a machine.
#[derive(Clone, Debug, Default)]
pub struct Work {
    pub busy: bool,
    /// Part of the present piece of work that is done.
    pub progress: f32,
    pub takes: Vec<Store>,
    pub gives: Vec<Store>,
}

#[derive(Clone, Copy, Debug)]
struct Item {
    good: u16,
    far: f32,
    /// Where it lay when the work began.
    from: f32,
    before: Option<Vec3>,
}

impl Item {
    fn new(good: u16, far: f32) -> Self {
        Self { good, far, from: far, before: None }
    }
}

/// A good inside a machine, as seen from the machine.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Carried {
    pub good: u16,
    pub at: Vec3,
    /// The direction it moves in; any length.
    pub forward: Vec3,
    /// What it moved during the last tick.
    pub moved: Vec3,
    pub hot: f32,
}

#[derive(Debug, Default)]
struct Line {
    /// The one that leaves first is in front.
    queue: VecDeque<Item>,
    /// Being worked on.
    charge: Vec<Item>,
    /// The last ones in the queue that belong to work that is not finished.
    fresh: usize,
}

/// The goods in one machine near the player.
#[derive(Debug, Default)]
pub struct Inside {
    into: Vec<Line>,
    out: Vec<Line>,
    busy: bool,
    progress: f32,
    known: bool,
    pub carried: Vec<Carried>,
}

/// Where the good that is `nth` in the queue stands. Large stores get heaped closer together.
fn place_in_queue(front: f32, nth: usize, count: usize) -> f32 {
    let gap = GAP.min(front / count.max(1) as f32);
    front - nth as f32 * gap
}

impl Inside {
    /// `step`: metres that goods move by themselves in a tick.
    pub fn tick(&mut self, ways: &Ways, work: &Work, step: f32) {
        let began = work.busy && (!self.busy || work.progress < self.progress);
        self.into.resize_with(ways.into.len(), Line::default);
        self.out.resize_with(ways.out.len(), Line::default);
        for ((line, way), store) in self.into.iter_mut().zip(&ways.into).zip(&work.takes) {
            line.take(way, store, work, began, self.known, step);
        }
        for ((line, way), store) in self.out.iter_mut().zip(&ways.out).zip(&work.gives) {
            line.give(way, store, work, began, self.known, step);
        }
        (self.busy, self.progress, self.known) = (work.busy, work.progress, true);

        self.carried.clear();
        let into = self.into.iter_mut().zip(&ways.into);
        for (line, way) in into.chain(self.out.iter_mut().zip(&ways.out)) {
            for item in line.queue.iter_mut().chain(&mut line.charge) {
                let (at, forward, hot) = way.at(item.far);
                let moved = item.before.map_or(Vec3::ZERO, |b| at - b);
                item.before = Some(at);
                self.carried.push(Carried { good: item.good, at, forward, moved, hot });
            }
        }
    }
}

impl Line {
    fn take(&mut self, way: &Way, store: &Store, work: &Work, began: bool, known: bool, step: f32) {
        let count = store.count as usize;
        if began {
            self.charge.clear();
            for _ in 0..store.per_work {
                self.charge.extend(self.queue.pop_front().map(|i| Item { from: i.far, ..i }));
            }
        }
        self.queue.truncate(count);
        for n in self.queue.len()..count {
            let far = if known { 0.0 } else { place_in_queue(way.wait, n, count) };
            self.queue.push_back(Item::new(store.good, far));
        }
        for (n, item) in self.queue.iter_mut().enumerate() {
            item.far = item.far.max((item.far + step).min(place_in_queue(way.wait, n, count)));
        }
        if !work.busy || work.progress >= way.end_share() {
            self.charge.clear();
        }
        for item in &mut self.charge {
            // From where it lay it catches up with the marked places.
            let part = (work.progress / way.end_share().max(1e-6)).clamp(0.0, 1.0);
            let marked = way.far(work.progress);
            item.far = item.far.max(marked - (way.wait - item.from) * (1.0 - part));
        }
    }

    fn give(&mut self, way: &Way, store: &Store, work: &Work, began: bool, known: bool, step: f32) {
        let count = store.count as usize;
        if began || !work.busy {
            self.fresh = 0;
        }
        // What left the store lies on the belt now.
        while self.queue.len() - self.fresh > count {
            self.queue.pop_front();
        }
        for n in self.queue.len() - self.fresh..count {
            let far = if known { 0.0 } else { place_in_queue(way.length(), n, count) };
            self.queue.insert(n, Item::new(store.good, far));
        }
        let goal = way.far(work.progress);
        let made = work.busy && work.progress >= way.stops[0].share;
        while made && self.fresh < store.per_work as usize && goal >= self.fresh as f32 * GAP {
            self.queue.push_back(Item::new(store.good, 0.0));
            self.fresh += 1;
        }
        let (all, stored) = (self.queue.len(), self.queue.len() - self.fresh);
        for (n, item) in self.queue.iter_mut().enumerate() {
            let free = place_in_queue(way.length(), n, all);
            let wanted = if n < stored { item.far + step } else { goal - (n - stored) as f32 * GAP };
            item.far = item.far.max(wanted.min(free));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ways() -> Ways {
        let into = Way::inwards(Vec3::new(0.0, 1.0, 2.5), &[], None, true);
        let out = Way::outwards(Vec3::new(0.0, 1.0, -2.5), &[], into.end_share(), true);
        Ways { into: vec![into], out: vec![out] }
    }

    fn work(progress: Option<f32>, takes: u32, gives: u32) -> Work {
        Work {
            busy: progress.is_some(),
            progress: progress.unwrap_or(0.0),
            takes: vec![Store { good: 1, count: takes, per_work: 1 }],
            gives: vec![Store { good: 2, count: gives, per_work: 1 }],
        }
    }

    /// Runs a whole machine and looks at every good in every tick.
    #[test]
    fn goods_never_jump_and_only_change_in_the_middle() {
        let ways = ways();
        let mut inside = Inside::default();
        inside.tick(&ways, &work(None, 0, 0), 0.06);
        let mut story = vec![];
        story.extend((0..40).map(|_| work(None, 1, 0)));
        story.extend((0..40).map(|t| work(Some(t as f32 / 40.0), 1, 0)));
        story.extend((0..40).map(|t| work(Some(t as f32 / 40.0), 0, 1)));
        story.extend((0..40).map(|_| work(None, 0, 1)));
        let mut seen: Vec<Carried> = vec![];
        for (t, w) in story.iter().enumerate() {
            inside.tick(&ways, w, 0.06);
            for c in &inside.carried {
                assert!(c.moved.length() < 0.2, "tick {t}: {c:?}");
                let new = !seen.iter().any(|s| s.good == c.good && (s.at + c.moved - c.at).length() < 1e-4);
                let start = if c.good == 1 { 2.5 } else { 0.0 };
                assert!(!new || (c.at.z - start).abs() < 0.2, "tick {t} from nowhere: {c:?}");
            }
            for s in seen.iter().filter(|s| s.good == 1) {
                let still = inside.carried.iter().any(|c| c.good == 1 && (c.at - c.moved - s.at).length() < 1e-4);
                assert!(still || s.at.z.abs() < 0.2, "tick {t} vanished: {s:?}");
            }
            seen = inside.carried.clone();
        }
        // One finished good waits at the way out, because no belt took it.
        assert!(seen.iter().any(|c| c.good == 2 && (c.at.z + 2.5).abs() < 1e-3));
    }

    #[test]
    fn a_full_store_is_a_queue_and_a_very_full_one_a_heap() {
        let ways = ways();
        for count in [3, 40] {
            let mut inside = Inside::default();
            inside.tick(&ways, &work(None, count, 0), 0.06);
            assert_eq!(inside.carried.len(), count as usize);
            assert!(inside.carried.iter().all(|c| (1.2..=2.51).contains(&c.at.z)));
        }
    }

    #[test]
    fn marks_decide_when_a_good_is_where() {
        let stop = |z: f32, share| Stop { at: Vec3::new(0.0, 1.0, z), share, hot: 0.0 };
        let marks = [stop(2.0, None), stop(1.0, None), stop(0.0, Some(0.8))];
        let way = Way::inwards(Vec3::new(0.0, 1.0, 2.5), &marks, Some(0), false);
        assert_eq!((way.wait, way.length(), way.end_share()), (0.5, 2.5, 0.8));
        assert!((way.far(0.4) - 1.5).abs() < 1e-5);
        assert!((way.far(1.0) - 2.5).abs() < 1e-5);
    }

    #[test]
    fn goods_from_a_ledge_end_above_the_belt() {
        let ledge = Stop { at: Vec3::new(0.0, 1.15, 0.0), share: None, hot: 0.0 };
        let way = Way::outwards(Vec3::new(0.0, 1.0, 2.0), &[ledge], 0.5, false);
        assert!((way.end().0.y - 1.15).abs() < 1e-6);
    }
}
