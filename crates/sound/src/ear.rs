//! Decides once a picture what the player hears, out of what stands and happens around.
//!
//! Costs nothing for machines far away: they lie in cells of 32 m, and only the cells around the
//! player are looked at. What runs beyond is one low murmur, from counts per tile of 128 m.

use crate::book::Book;
use crate::mixer::{Bed, Head, Room, Strike};
use crate::{apart, Dice, Place, RATE};
use std::collections::{BTreeMap, HashMap};
use std::sync::Arc;

const CELL: f32 = 32.0;
const TILE: f32 = 128.0;
/// As far as a single machine is heard, also one that stops.
const EARSHOT: f32 = 40.0;
/// Machines that sound by themselves.
pub const NEAREST: usize = 24;
/// Strikes are handed over this long before, so that they come exactly in time.
const AHEAD: f64 = 0.06;
/// The clock of the drawing starts again after this many seconds.
const PERIOD: f64 = 4096.0;
/// Turns of the drive shaft in a round, the same as in `ff-drawing`.
pub const TURNS: f64 = 24.0;
/// After this many seconds a stopped machine is silent.
const NAGS: f64 = 600.0;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[repr(u32)]
pub enum State {
    #[default]
    Running = 0,
    Waiting = 1,
    Blocked = 2,
    NoPower = 3,
}

/// As the drawing shows it: its phase and rounds per second are those of `ff_drawing::Row`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Machine {
    /// Place in [`Book::kinds`].
    pub kind: usize,
    pub at: Place,
    pub phase: f32,
    pub rate: f32,
    pub state: State,
}

struct Standing {
    is: Machine,
    /// When it changed its state in the player's hearing range or not; `None`: it stood so before.
    since: Option<f64>,
}

/// Somebody on foot near the player, or the player.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Walker {
    pub key: u64,
    pub at: Place,
    /// Place in [`Book::grounds`].
    pub ground: usize,
    pub in_air: bool,
    /// 0 cloth to 1 plate.
    pub armour: f32,
    /// The player, or one of the team: their steps don't turn the factory down.
    pub own: bool,
    pub friend: bool,
}

struct Walk {
    at: Place,
    /// Metres since the last step.
    went: f32,
    pace: f32,
    in_air: bool,
    seen: u64,
}

/// The surroundings, 0 to 1 each.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Air {
    pub wind: f32,
    pub trees: f32,
    pub night: f32,
    pub room: Room,
    /// The nearest place with running water.
    pub water: Option<Place>,
}

type Square = (i32, i32);

fn square(at: Place, side: f32) -> Square {
    ((at[0] / side).floor() as i32, (at[2] / side).floor() as i32)
}

/// Sounds that this file names itself.
struct Own {
    waiting: usize,
    blocked: usize,
    creak: usize,
    no_power: usize,
    murmur: usize,
    belt: usize,
    armour: usize,
    land: usize,
    wind: usize,
    leaves: usize,
    water: usize,
    crickets: usize,
    cave: usize,
    birds: usize,
    drip: usize,
}

pub struct Ear {
    book: Arc<Book>,
    own: Own,
    machines: HashMap<u64, Standing>,
    cells: HashMap<Square, Vec<u64>>,
    /// Running machines, and the sum of their places.
    tiles: BTreeMap<Square, (u32, [f64; 3])>,
    /// Metres of moving belt in squares of 8 m, by the square of the drawing that they came with.
    belts: HashMap<Square, Vec<(Place, f32)>>,
    walks: HashMap<u64, Walk>,
    head: Head,
    air: Air,
    /// The clock of the drawing, never set back.
    now: f64,
    clock: Option<f64>,
    looks: u64,
    chosen: Vec<u64>,
    next_choice: f64,
    next_bird: f64,
    dice: Dice,
    /// Samples played when the clock stood at 0.
    offset: Option<f64>,
    pub strikes: Vec<Strike>,
    pub beds: Vec<Bed>,
}

impl Ear {
    pub fn new(book: Arc<Book>) -> Result<Self, String> {
        let own = Own {
            waiting: book.need("waiting")?,
            blocked: book.need("blocked")?,
            creak: book.need("creak")?,
            no_power: book.need("no_power")?,
            murmur: book.need("murmur")?,
            belt: book.need("belt")?,
            armour: book.need("armour")?,
            land: book.need("land")?,
            wind: book.need("wind")?,
            leaves: book.need("leaves")?,
            water: book.need("water")?,
            crickets: book.need("crickets")?,
            cave: book.need("cave")?,
            birds: book.need("bird")?,
            drip: book.need("drip")?,
        };
        Ok(Self {
            book,
            own,
            machines: HashMap::new(),
            cells: HashMap::new(),
            tiles: BTreeMap::new(),
            belts: HashMap::new(),
            walks: HashMap::new(),
            head: Head::default(),
            air: Air::default(),
            now: 0.0,
            clock: None,
            looks: 0,
            chosen: vec![],
            next_choice: 0.0,
            next_bird: 4.0,
            dice: Dice(12),
            offset: None,
            strikes: vec![],
            beds: vec![],
        })
    }

    pub fn book(&self) -> &Arc<Book> {
        &self.book
    }

    /// Something new, something changed, or `None`: it is gone.
    pub fn machine(&mut self, key: u64, is: Option<Machine>) {
        let is = is.filter(|m| m.kind < self.book.kinds.len());
        let before = self.machines.get(&key).map(|m| (m.is, m.since));
        if let Some((old, _)) = before {
            self.count(&old, -1);
            if is.is_none_or(|new| square(new.at, CELL) != square(old.at, CELL)) {
                let cell = square(old.at, CELL);
                if let Some(keys) = self.cells.get_mut(&cell) {
                    keys.retain(|k| *k != key);
                    if keys.is_empty() {
                        self.cells.remove(&cell);
                    }
                }
            }
        }
        let Some(is) = is else {
            self.machines.remove(&key);
            return;
        };
        self.count(&is, 1);
        if before.is_none_or(|(old, _)| square(old.at, CELL) != square(is.at, CELL)) {
            self.cells.entry(square(is.at, CELL)).or_default().push(key);
        }
        let since = match before {
            Some((old, since)) if old.state == is.state => since,
            Some(_) => Some(self.now),
            None => None,
        };
        self.machines.insert(key, Standing { is, since });
    }

    fn count(&mut self, m: &Machine, by: i32) {
        if m.state != State::Running {
            return;
        }
        let tile = self.tiles.entry(square(m.at, TILE)).or_default();
        tile.0 = tile.0.wrapping_add_signed(by);
        (0..3).for_each(|n| tile.1[n] += f64::from(m.at[n]) * f64::from(by));
        if tile.0 == 0 {
            self.tiles.remove(&square(m.at, TILE));
        }
    }

    /// The moving belts in one square of the drawing: the place of every metre.
    pub fn belts(&mut self, of: Square, metres: impl IntoIterator<Item = Place>) {
        let mut parts: BTreeMap<Square, ([f32; 3], f32)> = BTreeMap::new();
        for at in metres {
            let p = parts.entry(square(at, 8.0)).or_default();
            (0..3).for_each(|n| p.0[n] += at[n]);
            p.1 += 1.0;
        }
        if parts.is_empty() {
            self.belts.remove(&of);
        } else {
            self.belts.insert(of, parts.into_values().map(|(sum, n)| (sum.map(|s| s / n), n)).collect());
        }
    }

    pub fn head(&mut self, head: Head) {
        self.head = head;
    }

    pub fn air(&mut self, air: Air) {
        self.air = air;
    }

    /// Something that just happened. `strength`: 0 to 1, but no limit.
    pub fn happen(&mut self, sound: usize, at: Option<Place>, strength: f32) {
        let Some(s) = self.book.sounds.get(sound) else { return };
        let takes = s.takes.len();
        let new = Strike {
            sound,
            take: self.dice.next() as usize % takes,
            when: 0,
            at,
            gain: strength,
            pitch: self.dice.between(0.96, 1.04),
            reach: 1.0,
            warns: true,
        };
        self.strikes.push(new);
    }

    /// Everybody on foot who may be heard, for this picture.
    pub fn walkers(&mut self, all: &[Walker], seconds: f32) {
        for w in all {
            let old = self.walks.get(&w.key);
            let (from, went, fell) = old.map_or((w.at, 0.0, false), |o| (o.at, o.went, o.in_air && !w.in_air));
            let moved = apart([w.at[0], 0.0, w.at[2]], [from[0], 0.0, from[2]]);
            let fast = if seconds > 0.0 { moved / seconds } else { 0.0 };
            // Somebody who is suddenly elsewhere didn't walk there.
            let (moved, fast) = if fast > 15.0 { (0.0, 0.0) } else { (moved, fast) };
            let pace = old.map_or(fast, |o| o.pace + (fast - o.pace) * (seconds * 8.0).min(1.0));
            let mut went = if w.in_air { 0.0 } else { went + moved };
            // Longer steps when running.
            let stride = 0.55 + 0.14 * pace;
            if went >= stride {
                went %= stride;
                self.step(w, pace, 1.0);
            }
            if fell {
                self.step(w, 6.0, 1.3);
                let sound = self.own.land;
                self.foot(w, sound, 0.8, 1.0);
            }
            self.walks.insert(w.key, Walk { at: w.at, went, pace, in_air: w.in_air, seen: self.looks });
        }
        let looks = self.looks;
        self.walks.retain(|_, w| w.seen == looks);
    }

    fn step(&mut self, w: &Walker, pace: f32, more: f32) {
        let Some(&(_, sound, carries)) = self.book.grounds.get(w.ground) else { return };
        // Walking is heard at 12 m, running at 30 m, plate half as far again.
        let run = ((pace - 1.6) / 4.0).clamp(0.0, 1.0);
        let gain = (0.45 + 0.55 * run) * more;
        let reach = (12.0 + 18.0 * run) / 30.0 * (1.0 + 0.5 * w.armour) * carries;
        self.foot(w, sound, gain, reach);
        if w.armour > 0.1 {
            let sound = self.own.armour;
            self.foot(w, sound, gain * w.armour, reach);
        }
    }

    fn foot(&mut self, w: &Walker, sound: usize, gain: f32, reach: f32) {
        self.happen(sound, (!w.own).then_some(w.at), if w.own { gain * 0.5 } else { gain });
        if let Some(s) = self.strikes.last_mut() {
            (s.reach, s.warns) = (reach, !w.own && !w.friend);
        }
    }

    /// Decides. `clock`: seconds on the clock of the drawing, starting again after 4096; `played`:
    /// samples that the mixer has played. Then `strikes` and `beds` are for the mixer.
    pub fn look(&mut self, clock: f64, played: u64) {
        let passed = self.clock.map_or(0.0, |c| (clock - c).rem_euclid(PERIOD));
        // After a long pause nothing is made up for.
        let passed = if passed > 2.0 { 0.0 } else { passed };
        let first = self.clock.is_none() || passed == 0.0;
        self.clock = Some(clock);
        self.looks += 1;
        self.now += passed;

        // The sound card has a clock of its own, and hands out its samples in parts.
        let seen = played as f64 - self.now * RATE as f64;
        let offset = match self.offset {
            Some(o) if (o - seen).abs() < 0.1 * RATE as f64 => o + (seen - o) * 0.01,
            _ => seen,
        };
        self.offset = Some(offset);

        if self.now >= self.next_choice || first {
            self.next_choice = self.now + 0.1;
            self.choose();
            self.lay_beds();
        }
        if !first {
            self.beats(clock, passed);
        }
        self.surprises();
    }

    /// The machines that sound by themselves: the loudest, stopped ones before others.
    fn choose(&mut self) {
        let at = self.head.at;
        let (low, high) = (
            square([at[0] - EARSHOT, 0.0, at[2] - EARSHOT], CELL),
            square([at[0] + EARSHOT, 0.0, at[2] + EARSHOT], CELL),
        );
        let mut all: Vec<(f32, u64)> = vec![];
        for east in low.0..=high.0 {
            for north in low.1..=high.1 {
                for key in self.cells.get(&(east, north)).into_iter().flatten() {
                    let m = &self.machines[key];
                    let mut away = apart(m.is.at, at);
                    if away > EARSHOT {
                        continue;
                    }
                    if m.is.state != State::Running {
                        away *= if m.since.is_some_and(|s| self.now - s < NAGS) { 0.5 } else { 4.0 };
                    }
                    // Who sounds already stays, or two at the edge would take turns.
                    if self.chosen.contains(key) {
                        away *= 0.8;
                    }
                    all.push((away, *key));
                }
            }
        }
        all.sort_unstable_by(|a, b| a.0.total_cmp(&b.0).then(a.1.cmp(&b.1)));
        all.truncate(NEAREST);
        self.chosen = all.into_iter().map(|a| a.1).collect();
    }

    /// The strikes from the last look to this one, a little ahead.
    fn beats(&mut self, clock: f64, passed: f64) {
        let offset = self.offset.unwrap_or_default();
        let (from, to) = (self.now - passed + AHEAD, self.now + AHEAD);
        let sample = |when: f64| (offset + when * RATE as f64).max(0.0) as u64;
        for &key in &self.chosen {
            let Some(Standing { is, since }) = self.machines.get(&key) else { continue };
            let mut dice = Dice(key);
            let pitch =
                self.book.scale.get(dice.next() as usize % self.book.scale.len().max(1)).copied().unwrap_or(1.0);
            let mut add = |sound: usize, when: f64, gain: f32, pitch: f32| {
                let takes = self.book.sounds[sound].takes.len();
                let take = Dice(key ^ sample(when)).next() as usize % takes;
                let at = Some(is.at);
                let warns = false;
                self.strikes.push(Strike { sound, take, when: sample(when), at, gain, pitch, reach: 1.0, warns });
            };
            if is.state == State::Running {
                let turns = f64::from(is.rate) * TURNS;
                if turns <= 0.0 {
                    continue;
                }
                // Where the shaft stands at the start of this part, as in the picture.
                let round = f64::from(is.phase) + f64::from(is.rate) * (clock + AHEAD - passed).rem_euclid(PERIOD);
                let stands = round.rem_euclid(1.0) * TURNS;
                for b in &self.book.kinds[is.kind].beats {
                    let every = f64::from(b.every);
                    let mut ahead = (f64::from(b.first) - stands).rem_euclid(every);
                    while ahead < turns * passed {
                        // Quick work strikes a little lighter.
                        add(b.sound, from + ahead / turns, b.gain, pitch);
                        ahead += every;
                    }
                }
                continue;
            }
            let Some(since) = *since else { continue };
            let mut once = |sound: usize, late: f64, gain: f32| {
                let when = since + AHEAD + late;
                if (from..to).contains(&when) {
                    add(sound, when, gain, 1.0);
                }
            };
            let again = |first: f64, every: f64| {
                let n = ((from - since - AHEAD - first) / every).ceil().max(0.0);
                Some(first + n * every).filter(|late| *late < NAGS)
            };
            match is.state {
                State::Waiting => {
                    if let Some(late) = again(1.5, 1.5) {
                        once(self.own.waiting, late, 1.0);
                    }
                }
                State::Blocked => {
                    once(self.own.blocked, 0.0, 1.0);
                    if let Some(late) = again(4.0, 4.0) {
                        once(self.own.creak, late, 1.0);
                    }
                }
                _ => once(self.own.no_power, 0.0, 1.0),
            }
        }
    }

    /// Machines of one kind share a bed, that comes from the middle of them; it grows with their
    /// number, but less than they do.
    fn lay_beds(&mut self) {
        self.beds.clear();
        let head = self.head.at;
        let mut sums: BTreeMap<usize, (f32, Place, f32)> = BTreeMap::new();
        let mut add = |sound: usize, at: Place, much: f32, pitch: f32| {
            let near = (much / apart(at, head).max(2.5).powi(2)).max(1e-9);
            let s = sums.entry(sound).or_default();
            s.0 += near;
            (0..3).for_each(|n| s.1[n] += at[n] * near);
            s.2 += pitch * near;
        };
        for key in &self.chosen {
            let m = &self.machines[key].is;
            if let (State::Running, Some(bed)) = (m.state, self.book.kinds[m.kind].bed) {
                add(bed, m.at, 1.0, 1.0);
            }
        }
        let (e, n) = square(head, 64.0);
        for east in e - 1..=e + 1 {
            for north in n - 1..=n + 1 {
                for (at, metres) in self.belts.get(&(east, north)).into_iter().flatten() {
                    if apart(*at, head) < 24.0 {
                        add(self.own.belt, *at, metres / 8.0, 1.0);
                    }
                }
            }
        }
        for (sound, (near, places, pitch)) in sums {
            let at = places.map(|p| p / near);
            // As loud as all of them where they stand: the mixer takes the distance off again.
            let alone = 1.0 / apart(at, head).max(2.5).powi(2);
            let gain = (near / alone).sqrt().min(3.0);
            self.beds.push(Bed { sound, at: Some(at), gain, pitch: pitch / near });
        }

        // Everything that runs beyond, heard as one.
        let (mut loud, mut from) = (0.0, [0.0; 3]);
        for (count, places) in self.tiles.values() {
            let at = places.map(|p| (p / f64::from(*count)) as f32);
            let away = apart(at, head).max(30.0);
            let part = (*count as f32) * (30.0 / away).powi(2);
            if away < 400.0 {
                loud += part;
                (0..3).for_each(|n| from[n] += at[n] * part);
            }
        }
        if loud > 0.0 {
            let at = from.map(|f| f / loud);
            // Its place gives only the direction.
            let away = apart(at, head).max(1.0);
            let near = std::array::from_fn(|n| head[n] + (at[n] - head[n]) * (2.0 / away).min(1.0));
            let gain = (loud / 40.0).sqrt().min(1.0);
            self.beds.push(Bed { sound: self.own.murmur, at: Some(near), gain, pitch: 1.0 });
        }

        let Air { wind, trees, night, room, water } = self.air;
        let open = if room == Room::Open { 1.0 } else { 0.15 };
        let breath = 0.75 + 0.25 * (self.now * 0.21).sin() as f32 * (self.now * 0.083).cos() as f32;
        let mut lay = |sound, at, gain: f32, pitch| {
            if gain > 0.01 {
                self.beds.push(Bed { sound, at, gain, pitch });
            }
        };
        lay(self.own.wind, None, wind * open * breath, 0.9 + 0.2 * wind);
        lay(self.own.leaves, None, trees * (0.2 + 0.8 * wind) * open * breath, 1.0);
        lay(self.own.crickets, None, night * (1.0 - wind) * open, 1.0);
        lay(self.own.cave, None, if room == Room::Cave { 1.0 } else { 0.0 }, 1.0);
        if let Some(at) = water {
            lay(self.own.water, Some(at), 1.0, 1.0);
        }
    }

    /// Birds by day where trees stand, drops in a cave.
    fn surprises(&mut self) {
        if self.now < self.next_bird {
            return;
        }
        let Air { wind, trees, night, room, .. } = self.air;
        self.next_bird = self.now + f64::from(self.dice.between(1.5, 7.0));
        let (sound, chance) = match room {
            Room::Cave => (self.own.drip, 1.0),
            Room::Open => (self.own.birds, trees * (1.0 - night) * (1.0 - 0.6 * wind)),
            Room::Hall => return,
        };
        if self.dice.share() < chance {
            let (turn, away) = (self.dice.between(0.0, std::f32::consts::TAU), self.dice.between(8.0, 30.0));
            let at = [
                self.head.at[0] + away * turn.sin(),
                self.head.at[1] + self.dice.between(3.0, 9.0),
                self.head.at[2] + away * turn.cos(),
            ];
            let gain = self.dice.between(0.4, 1.0);
            self.happen(sound, Some(at), gain);
        }
    }
}
