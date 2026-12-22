//! The whole picture of a factory: told what stands where and what the simulation says, it gives
//! lists that an engine only has to copy into its instanced meshes.
//!
//! Things that stand still are grouped into batches: one model in one square of land. A batch is given
//! again only when something in it changes. Machines turn by themselves on the graphics chip, from
//! the numbers in [`Row::data`]. Goods are given for every picture.

use crate::belt::{moved, OnBelt, Path, Piece, Source};
use crate::clock::{wrapped, Cycle};
use crate::inside::{Inside, Work};
use crate::marks::{EffectKind, Model};
use crate::vec3::{Facing, Vec3};
use std::collections::{BTreeMap, BTreeSet};

/// Side of a square in metres.
pub const SQUARE: f32 = 64.0;
/// Seconds between two ticks of the simulation.
pub const TICK: f64 = 0.05;
/// Turns of the drive shaft in one cycle, so parts may turn at any multiple of an eighth.
pub const TURNS: f64 = 8.0;
/// A belt's picture repeats after this many metres.
pub const BELT_CYCLE: f32 = 4.0;
/// Metres per second of goods that move up in a machine.
const INSIDE_SPEED: f32 = 1.6;
/// A belt that starts this close to an opening gets its goods from there.
const JOINED: f32 = 0.5;
/// Metres between the legs of a belt, and from its start to the first one.
const LEGS: f32 = 3.0;
const FIRST_LEG: f32 = 1.0;
/// A belt this close to the ground needs none.
const LOW: f32 = 0.4;

/// A signal arm shows the same four states, so that nobody depends on colour.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[repr(u32)]
pub enum State {
    #[default]
    Running = 0,
    Waiting = 1,
    Blocked = 2,
    NoPower = 3,
}

#[derive(Clone, Copy, Debug)]
pub struct Machine {
    /// Place in the list of models.
    pub model: u32,
    /// The middle of the floor.
    pub at: Vec3,
    /// Clockwise from north, in radians.
    pub turn: f32,
    /// Turns of the drive shaft per second.
    pub speed: f32,
}

/// What a batch holds.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[repr(u32)]
pub enum Kind {
    Machine = 0,
    /// Pieces of 1 m along their way.
    Belt = 1,
    Fire = 2,
    Smoke = 3,
    Light = 4,
    /// Made for a belt 1 m above the ground, and stretched to its height.
    Leg = 5,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
#[repr(C)]
pub struct Key {
    pub kind: Kind,
    /// Place in the list of models; for fire, smoke and light 0.
    pub model: u32,
    /// The square: its south-west corner is this many squares east and north.
    pub east: i32,
    pub north: i32,
}

/// One copy of a model. `data` holds
/// - for a machine, leg, fire, smoke or light: phase, cycles per second, state, and when it started or
///   stopped (on the clock of [`Scene::clock`], negative when that is long ago);
/// - for a belt: phase, cycles per second, slant of its start, slant of its end.
#[derive(Clone, Copy, Debug, PartialEq)]
#[repr(C)]
pub struct Row {
    pub at: Vec3,
    pub facing: Facing,
    /// Stretches the model along its way, a leg upwards. 0 hides it.
    pub length: f32,
    pub data: [f32; 4],
}

#[derive(Clone, Debug)]
pub struct Batch {
    pub key: Key,
    /// Whether anything stands elsewhere than before; if not, only `data` changed. No rows: it is gone.
    pub moved: bool,
    pub rows: Vec<Row>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
#[repr(C)]
pub struct Good {
    pub at: Vec3,
    /// In the picture before this one, for clean edges on moving things.
    pub before: Vec3,
    pub facing: Facing,
    /// How much it glows, 0 to 1.
    pub hot: f32,
}

struct Standing {
    is: Machine,
    state: State,
    cycle: Cycle,
    switched: f32,
    settles: f64,
    raised: Option<f32>,
    inside: Inside,
    seen: u64,
}

struct Line {
    path: Path,
    model: u32,
    speed: f32,
    pieces: Vec<Piece>,
    /// Their model, and place on the ground, height and turn of each.
    legs: (u32, Vec<(Vec3, f32, f32)>),
    cycle: Cycle,
    moving: bool,
    goods: Vec<OnBelt>,
    seen: u64,
    source: Source,
    /// The [`Scene::building`] for which `source` was looked up.
    source_from: u64,
}

/// A good, at the end of the last tick.
struct Sliding {
    good: u32,
    at: Vec3,
    moved: Vec3,
    facing: Facing,
    hot: f32,
}

#[derive(Default)]
pub struct Scene {
    models: Vec<Model>,
    machines: BTreeMap<u32, Standing>,
    lines: BTreeMap<u32, Line>,
    /// Machine or belt, and which of its pieces or effects.
    batches: BTreeMap<Key, BTreeSet<(u32, u32)>>,
    /// Whether something in it stands elsewhere.
    changed: BTreeMap<Key, bool>,
    /// Machines that forget soon that they switched.
    settling: BTreeSet<u32>,
    /// The ways out of machines, by the metre they are in.
    openings: BTreeMap<[i32; 3], Vec<(u32, Vec3, f32)>>,
    /// Counts what was built and removed.
    building: u64,
    ticks: u64,
    now: f64,
    ticked: f64,
    sliding: Vec<Sliding>,
    goods: BTreeMap<u32, Vec<Good>>,
}

fn metre(p: Vec3) -> [i32; 3] {
    [p.x, p.y, p.z].map(|v| v.floor() as i32)
}

fn key(kind: Kind, model: u32, at: Vec3) -> Key {
    Key { kind, model, east: (at.x / SQUARE).floor() as i32, north: (at.z / SQUARE).floor() as i32 }
}

/// An even spread between 0 and 1, so that machines beside each other don't move in step.
fn scatter(id: u32) -> f64 {
    (id as f64 * 0.618_033_988_749_895).fract()
}

impl Scene {
    pub fn new(models: Vec<Model>) -> Self {
        Self { models, ..Default::default() }
    }

    /// The clock that phases, speeds and switching times belong to; the material needs it.
    pub fn clock(&self) -> f32 {
        wrapped(self.now) as f32
    }

    /// The number of a model, or `None` if there is none of this name yet.
    pub fn model(&self, name: &str) -> Option<u32> {
        self.models.iter().position(|m| m.name == name).map(|i| i as u32)
    }

    /// Something that has this number already is replaced.
    pub fn build_machine(&mut self, id: u32, is: Machine) {
        self.build(id, is, Cycle::new(scatter(id), is.speed as f64 / TURNS));
    }

    /// A floor, wall, stair or door: like a machine, but every part of it rests at its beginning.
    pub fn build_structure(&mut self, id: u32, model: u32, at: Vec3, turn: f32) {
        self.build(id, Machine { model, at, turn, speed: 0.0 }, Cycle::default());
    }

    fn build(&mut self, id: u32, is: Machine, cycle: Cycle) {
        self.remove(id);
        for at in self.places(id, &is) {
            self.batches.entry(at.0).or_default().insert((id, at.1));
            self.changed.insert(at.0, true);
        }
        for way in self.models.get(is.model as usize).iter().flat_map(|m| &m.ways.out) {
            let (at, hot) = way.end();
            let at = is.at + at.turned(is.turn);
            self.openings.entry(metre(at)).or_default().push((id, at, hot));
        }
        self.building += 1;
        let state = State::Running;
        let inside = Inside::default();
        let new = Standing { is, state, cycle, switched: -1.0, settles: 0.0, raised: Some(0.0), inside, seen: 0 };
        self.machines.insert(id, new);
    }

    /// A belt or lift, laid from copies of `model`. Without any length nothing is built.
    pub fn build_line(&mut self, id: u32, model: u32, points: &[Vec3], speed: f32) {
        self.remove(id);
        let Some(path) = Path::new(points) else { return };
        let pieces = path.pieces();
        for (i, p) in pieces.iter().enumerate() {
            let key = key(Kind::Belt, model, p.at);
            self.batches.entry(key).or_default().insert((id, i as u32));
            self.changed.insert(key, true);
        }
        let new = Line {
            path,
            model,
            speed,
            pieces,
            legs: (0, vec![]),
            cycle: Cycle::default(),
            moving: false,
            goods: vec![],
            seen: 0,
            source: Source::default(),
            source_from: u64::MAX,
        };
        self.lines.insert(id, new);
    }

    /// Puts legs under a belt, again after the ground changed. `ground` gives the height of what is
    /// below a place, or `None` where no leg may stand.
    pub fn stand_line(&mut self, id: u32, model: u32, ground: impl Fn(Vec3) -> Option<f32>) {
        self.take_legs(id);
        let Some(l) = self.lines.get_mut(&id) else { return };
        let mut far = FIRST_LEG.min(l.path.length() / 2.0);
        while far < l.path.length() {
            let (at, way) = l.path.at(far);
            far += LEGS;
            let facing = Facing::along(way);
            // What is nearly upright is a lift, which stands by itself.
            if facing.rise.abs() > std::f32::consts::FRAC_PI_4 {
                continue;
            }
            if let Some(height) = ground(at).map(|g| at.y - g).filter(|&h| h > LOW) {
                l.legs.1.push((at - Vec3::up(height), height, facing.turn));
            }
        }
        l.legs.0 = model;
        for (i, leg) in l.legs.1.iter().enumerate() {
            let key = key(Kind::Leg, model, leg.0);
            self.batches.entry(key).or_default().insert((id, i as u32));
            self.changed.insert(key, true);
        }
    }

    fn take_legs(&mut self, id: u32) {
        let Some(l) = self.lines.get_mut(&id) else { return };
        let (model, legs) = std::mem::take(&mut l.legs);
        for (i, leg) in legs.iter().enumerate() {
            self.leave(key(Kind::Leg, model, leg.0), (id, i as u32));
        }
    }

    pub fn remove(&mut self, id: u32) {
        self.take_legs(id);
        if let Some(m) = self.machines.remove(&id) {
            for (key, n) in self.places(id, &m.is) {
                self.leave(key, (id, n));
            }
            self.openings.retain(|_, o| {
                o.retain(|o| o.0 != id);
                !o.is_empty()
            });
            self.settling.remove(&id);
            self.building += 1;
        }
        if let Some(l) = self.lines.remove(&id) {
            for (i, p) in l.pieces.iter().enumerate() {
                self.leave(key(Kind::Belt, l.model, p.at), (id, i as u32));
            }
        }
    }

    fn leave(&mut self, key: Key, member: (u32, u32)) {
        if let Some(b) = self.batches.get_mut(&key) {
            b.remove(&member);
            if b.is_empty() {
                self.batches.remove(&key);
            }
        }
        self.changed.insert(key, true);
    }

    /// The batches a machine is in: itself, then its fires, smoke and lights by their number.
    fn places(&self, _id: u32, is: &Machine) -> Vec<(Key, u32)> {
        let mut out = vec![(key(Kind::Machine, is.model, is.at), 0)];
        for (n, &(kind, at)) in self.models.get(is.model as usize).iter().flat_map(|m| m.effects.iter().enumerate()) {
            let kind = match kind {
                EffectKind::Fire => Kind::Fire,
                EffectKind::Smoke => Kind::Smoke,
                EffectKind::Light => Kind::Light,
            };
            out.push((key(kind, 0, is.at + at.turned(is.turn)), n as u32));
        }
        out
    }

    fn data_changed(&mut self, id: u32, elsewhere: bool) {
        let Some(m) = self.machines.get(&id) else { return };
        for (key, _) in self.places(id, &m.is) {
            *self.changed.entry(key).or_default() |= elsewhere;
        }
    }

    /// Holds a machine this many metres above its place while it is put down or taken away. `None`
    /// hides it.
    pub fn raise(&mut self, id: u32, by: Option<f32>) {
        if let Some(m) = self.machines.get_mut(&id).filter(|m| m.raised != by) {
            m.raised = by;
            self.data_changed(id, true);
        }
    }

    /// Ends the last tick. After this comes one call for everything near the player, then [`Self::frame`].
    pub fn tick(&mut self, now: f64) {
        (self.now, self.ticked) = (now, now);
        self.ticks += 1;
        self.sliding.clear();
        let settled: Vec<u32> =
            self.settling.iter().copied().filter(|id| self.machines.get(id).is_none_or(|m| m.settles <= now)).collect();
        for id in settled {
            self.settling.remove(&id);
            if let Some(m) = self.machines.get_mut(&id) {
                m.switched = -1.0;
                self.data_changed(id, false);
            }
        }
    }

    pub fn machine_state(&mut self, id: u32, state: State) {
        let now = self.now;
        let Some(m) = self.machines.get_mut(&id).filter(|m| m.state != state) else { return };
        if (m.state == State::Running) != (state == State::Running) {
            let speed = if state == State::Running { m.is.speed as f64 / TURNS } else { 0.0 };
            m.cycle = m.cycle.with_rate(now, speed);
            m.switched = wrapped(now) as f32;
            // By then every movement that starts with a switch is over.
            m.settles = now + 10.0;
            self.settling.insert(id);
        }
        m.state = state;
        self.data_changed(id, false);
    }

    /// How a machine moves right now, so that its sound can keep step with it.
    pub fn machine_cycle(&self, id: u32) -> Option<Cycle> {
        self.machines.get(&id).map(|m| m.cycle)
    }

    /// The work in a machine near the player, once per tick.
    pub fn machine_work(&mut self, id: u32, work: &Work) {
        let Some(m) = self.machines.get_mut(&id) else { return };
        let Some(model) = self.models.get(m.is.model as usize) else { return };
        if m.seen + 1 != self.ticks {
            m.inside = Inside::default();
        }
        m.seen = self.ticks;
        m.inside.tick(&model.ways, work, INSIDE_SPEED * TICK as f32);
        for c in &m.inside.carried {
            self.sliding.push(Sliding {
                good: c.good as u32,
                at: m.is.at + c.at.turned(m.is.turn),
                moved: c.moved.turned(m.is.turn),
                facing: Facing::carried(c.forward.turned(m.is.turn)),
                hot: c.hot,
            });
        }
    }

    /// Whether a belt runs. This also matters for belts far away.
    pub fn line_state(&mut self, id: u32, moving: bool) {
        let now = self.now;
        let Some(l) = self.lines.get_mut(&id).filter(|l| l.moving != moving) else { return };
        l.moving = moving;
        l.cycle = l.cycle.with_rate(now, if moving { (l.speed / BELT_CYCLE) as f64 } else { 0.0 });
        for p in &l.pieces {
            self.changed.entry(key(Kind::Belt, l.model, p.at)).or_default();
        }
    }

    /// The goods on a belt near the player, from its end to its start, once per tick.
    pub fn line_goods(&mut self, id: u32, goods: &[OnBelt]) {
        let Some(l) = self.lines.get_mut(&id) else { return };
        if l.source_from != self.building {
            l.source_from = self.building;
            l.source = source(&self.openings, l.path.start());
        }
        if l.seen + 1 != self.ticks {
            l.goods.clear();
        }
        l.seen = self.ticks;
        for (g, moved) in goods.iter().zip(moved(&l.goods, goods, l.speed * TICK as f32)) {
            let ((at, way), (was, _)) = (l.path.at(g.at), l.path.at(g.at - moved));
            // Nothing may hang in the air on a stopped belt.
            let falls = moved > 0.0 || g.at <= 0.0;
            let above = |far| Vec3::up(if falls { l.source.above(far) } else { 0.0 });
            let at = at + above(g.at);
            let moved = at - (was + above(g.at - moved));
            let hot = l.source.heat(g.at);
            self.sliding.push(Sliding { good: g.good, at, moved, facing: Facing::carried(way), hot });
        }
        l.goods.clear();
        l.goods.extend_from_slice(goods);
    }

    /// All goods for a picture at `now`. They are shown one tick late, so their way is known.
    pub fn frame(&mut self, now: f64) -> &BTreeMap<u32, Vec<Good>> {
        let since = (now - self.now).clamp(0.0, TICK);
        self.now = now;
        let left = (1.0 - (now - self.ticked) / TICK).clamp(0.0, 1.0) as f32;
        self.goods.values_mut().for_each(Vec::clear);
        for s in &self.sliding {
            let at = s.at - s.moved * left;
            let before = at - s.moved * (since / TICK) as f32;
            self.goods.entry(s.good).or_default().push(Good { at, before, facing: s.facing, hot: s.hot });
        }
        &self.goods
    }

    /// Every batch that is not the same as at the last call.
    pub fn changes(&mut self) -> Vec<Batch> {
        let changed = std::mem::take(&mut self.changed);
        let rows = |key: &Key| {
            let members = self.batches.get(key).into_iter().flatten();
            members.filter_map(|&(id, n)| self.row(key.kind, id, n as usize)).collect()
        };
        changed.into_iter().map(|(key, moved)| Batch { key, moved, rows: rows(&key) }).collect()
    }

    fn row(&self, kind: Kind, id: u32, n: usize) -> Option<Row> {
        if kind == Kind::Belt {
            let l = self.lines.get(&id)?;
            let p = l.pieces.get(n)?;
            let phase = (l.cycle.phase - p.far / BELT_CYCLE).rem_euclid(1.0);
            let data = [phase, l.cycle.rate, p.slant[0], p.slant[1]];
            return Some(Row { at: p.at, facing: p.facing, length: p.length, data });
        }
        if kind == Kind::Leg {
            let &(at, length, turn) = self.lines.get(&id)?.legs.1.get(n)?;
            return Some(Row { at, facing: Facing { turn, rise: 0.0 }, length, data: [0.0, 0.0, 0.0, -1.0] });
        }
        let m = self.machines.get(&id)?;
        let from = match kind {
            Kind::Machine => Vec3::ZERO,
            _ => self.models.get(m.is.model as usize)?.effects.get(n)?.1,
        };
        Some(Row {
            at: m.is.at + from.turned(m.is.turn) + Vec3::up(m.raised.unwrap_or(0.0)),
            facing: Facing { turn: m.is.turn, rise: 0.0 },
            length: if m.raised.is_some() { 1.0 } else { 0.0 },
            data: [m.cycle.phase, m.cycle.rate, m.state as u32 as f32, m.switched],
        })
    }
}

fn source(openings: &BTreeMap<[i32; 3], Vec<(u32, Vec3, f32)>>, start: Vec3) -> Source {
    let [x, y, z] = metre(start);
    let around = (-1..=1).flat_map(|i| (-1..=1).flat_map(move |j| (-1..=1).map(move |k| [x + i, y + j, z + k])));
    let near = around.filter_map(|m| openings.get(&m)).flatten().filter(|o| (o.1 - start).length() < JOINED);
    let nearest = near.min_by(|a, b| (a.1 - start).length().total_cmp(&(b.1 - start).length()));
    nearest.map_or(Source::default(), |o| Source { drop: (o.1.y - start.y).max(0.0), hot: o.2 })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::inside::Store;

    const HEARTH: &str = "model hearth
port_belt_in_1 0 1 -2.5
way_in_1_1 0 1 -1 wait
way_in_1_2 0 1.1 0 at 0.4 hot 1
port_belt_out_1 0 1 2.5
way_out_1_1 0 1.1 0 hot 1
way_out_1_2 0 1.1 2 hot 0.9
fire_1 0 1.1 0
model belt
";

    fn scene() -> Scene {
        let mut s = Scene::new(crate::marks::read(HEARTH).expect("readable"));
        s.build_machine(1, Machine { model: 0, at: Vec3::new(10.0, 0.0, 10.0), turn: 0.0, speed: 0.5 });
        s.build_line(2, 1, &[Vec3::new(10.0, 1.0, 12.5), Vec3::new(10.0, 1.0, 22.5)], 1.2);
        s
    }

    #[test]
    fn a_batch_comes_once_and_again_when_it_changes() {
        let mut s = scene();
        let all = s.changes();
        assert_eq!(all.iter().map(|b| b.rows.len()).collect::<Vec<_>>(), [1, 10, 1]);
        assert!(s.changes().is_empty());

        s.tick(0.05);
        s.machine_state(1, State::Blocked);
        s.machine_state(1, State::Blocked);
        let some = s.changes();
        assert_eq!(some.len(), 2);
        assert!(some.iter().all(|b| !b.moved && b.rows[0].data[2] == 2.0 && b.rows[0].data[3] >= 0.0));
        s.tick(11.0);
        assert!(s.changes().iter().all(|b| b.rows[0].data[3] == -1.0));

        s.remove(1);
        s.remove(2);
        let gone = s.changes();
        assert!(gone.len() == 3 && gone.iter().all(|b| b.moved && b.rows.is_empty()));
        assert!(s.batches.is_empty() && s.openings.is_empty());
    }

    #[test]
    fn a_belt_stands_on_the_ground_until_it_is_removed() {
        let mut s = scene();
        s.changes();
        // The ground falls away, and something is in the way from 18 to 20 m.
        s.stand_line(2, 4, |p| (!(18.0..20.0).contains(&p.z)).then_some((13.0 - p.z) * 0.1));
        let legs = s.changes();
        assert_eq!(legs.len(), 1);
        assert_eq!((legs[0].key.kind, legs[0].key.model), (Kind::Leg, 4));
        let found: Vec<_> = legs[0].rows.iter().map(|r| (r.at.z, r.length)).collect();
        assert_eq!(found.iter().map(|f| f.0).collect::<Vec<_>>(), [13.5, 16.5]);
        for r in &legs[0].rows {
            assert!((r.at.y + r.length - 1.0).abs() < 1e-5, "{r:?}");
        }
        s.stand_line(2, 4, |_| Some(0.7));
        assert!(s.changes().iter().all(|b| b.rows.is_empty()), "too low for legs");
        s.stand_line(2, 4, |_| Some(0.0));
        assert_eq!(s.changes()[0].rows.len(), 3);
        s.remove(2);
        assert!(s.changes().iter().all(|b| b.rows.is_empty()));
    }

    #[test]
    fn walls_stand_still_and_share_a_batch() {
        let mut s = Scene::new(crate::marks::read("model missing\nmodel timber_wall\n").expect("readable"));
        assert_eq!((s.model("timber_wall"), s.model("timber_door")), (Some(1), None));
        for i in 0..4 {
            s.build_structure(i, 1, Vec3::new(4.0 * i as f32, 0.0, 0.0), 0.0);
        }
        let all = s.changes();
        assert_eq!((all.len(), all[0].key.model, all[0].rows.len()), (1, 1, 4));
        assert!(all[0].rows.iter().all(|r| r.data == [0.0, 0.0, 0.0, -1.0]));
        s.tick(60.0);
        assert!(s.changes().is_empty(), "they cost nothing once they stand");
        s.remove(2);
        assert_eq!(s.changes()[0].rows.len(), 3);
    }

    #[test]
    fn building_twice_with_one_number_replaces() {
        let mut s = scene();
        s.build_machine(1, Machine { model: 0, at: Vec3::new(-10.0, 0.0, 10.0), turn: 0.0, speed: 0.5 });
        assert_eq!(s.changes().iter().filter(|b| b.key.kind == Kind::Machine).map(|b| b.rows.len()).sum::<usize>(), 1);
    }

    #[test]
    fn a_belt_does_not_jump_when_it_stops() {
        let mut s = scene();
        s.line_state(2, true);
        s.tick(7.35);
        let phase = |s: &mut Scene, now: f64| {
            let batches = s.changes();
            let d = batches.iter().find(|b| b.key.kind == Kind::Belt).expect("the belt").rows[3].data;
            (d[0] as f64 + d[1] as f64 * now).rem_euclid(1.0)
        };
        let before = phase(&mut s, 7.35);
        s.line_state(2, false);
        assert!((phase(&mut s, 7.35) - before).abs() < 1e-3);
    }

    /// Ore goes in, a hot bar comes out and rides away; in no picture does anything jump.
    #[test]
    fn a_bar_rides_out_of_the_machine_onto_the_belt() {
        let mut s = scene();
        let (mut last, mut far): (Option<Good>, f32) = (None, 0.0);
        for t in 1..200 {
            let now = t as f64 * TICK;
            s.tick(now);
            let progress = t as f32 / 80.0;
            let store = |good, count| vec![Store { good, count, per_work: 1 }];
            let work = Work { busy: t < 80, progress: progress.min(1.0), takes: store(1, 0), gives: store(2, 0) };
            s.machine_work(1, &work);
            if t >= 80 {
                s.line_goods(2, &[OnBelt { good: 2, at: (t - 80) as f32 * 0.06 }]);
            }
            for part in 0..3 {
                let bars = s.frame(now + part as f64 * TICK / 3.0).get(&2).cloned().unwrap_or_default();
                assert!(bars.len() <= 1, "tick {t}: {bars:?}");
                if let (Some(a), Some(b)) = (last, bars.first()) {
                    assert!((a.at - b.at).length() < 0.12, "tick {t}: {a:?} {b:?}");
                    far += (a.at - b.at).length();
                }
                assert!(last.is_none() || !bars.is_empty(), "tick {t}: it vanished");
                last = bars.first().copied().or(last);
            }
        }
        let last = last.expect("a bar");
        assert!(far > 8.0 && last.at.z > 18.0 && last.at.y == 1.0 && last.hot < 0.3, "{far} {last:?}");
    }
}
