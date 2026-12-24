//! The music: a small band that plays from a score, `data/music.json`, on recorded instruments.
//!
//! At home there is a piece now and then and nothing between them. Danger starts a drone and a slow
//! heartbeat at the next bar line, a raid adds drums and low strings to them. The main menu and
//! expeditions have pieces of their own; short cues mark a finished stage and the end of a raid.
//! Every piece, but no cue, ends with
//! the call of the great clock: twelve strokes, of which the twelfth is only heard in the fifth stage.
//!
//! Everything is read and worked out by [`Band::new`]. After that nothing waits or takes memory.

mod hall;
mod player;
mod score;

use crate::Dice;
use hall::Hall;
pub use player::VOICES;
use player::{Layer, Player};
use score::{Piece, Score};

/// Output samples between two looks at the score.
const PART: usize = 32;
/// The most pieces in the score.
const PIECES: usize = 32;
/// Of everything the score says.
const QUIET: f32 = 0.45;
const PARTS: f32 = crate::RATE as f32 / PART as f32;

/// What the music goes by.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Mood {
    /// 0 at home, 0.5 in raid hours or danger, 1 while a raid is under way.
    pub tension: f32,
    /// 0 by day to 1 by night.
    pub night: f32,
    /// 1 to 5. Each adds an instrument.
    pub stage: u8,
    /// 0 wild, 1 Greatwood, 2 Tar Marsh, 3 Iron Hills, 4 Stonevale, 5 Dyers' Meadow. On an
    /// expedition: 0 the abbey, 1 the salt mine, 2 the king's road.
    pub region: u8,
    /// A fight is on: players need their ears.
    pub silent: bool,
    /// 0 the world, 1 the main menu, 2 an expedition.
    pub scene: u8,
    /// 1 a stage is finished, 2 a raid is won, 3 a raid is lost, 4 home with what was found, 5 not
    /// home, 6 the great clock runs, 7 something rare is ours. Played once when it changes to
    /// that, so set it back to 0 before the same cue can come again.
    pub cue: u8,
}

impl Default for Mood {
    fn default() -> Self {
        Self { tension: 0.0, night: 0.0, stage: 1, region: 0, silent: false, scene: 0, cue: 0 }
    }
}

/// What is playing, for tests and for the log.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Heard {
    /// Its place in the score.
    pub piece: Option<usize>,
    pub raid: bool,
    /// The cue that plays, as in [`Mood::cue`]; 0: none.
    pub cue: u8,
    /// The order of its sections, by its place in the score.
    pub form: usize,
    /// Notes that sound now.
    pub voices: usize,
    /// Notes since the start, and those that found no free voice.
    pub notes: u64,
    pub missed: u64,
    /// The last stroke of the great clock in this piece, 1 to 12.
    pub stroke: u8,
}

/// One piece on its way.
#[derive(Clone, Copy)]
struct Going {
    piece: usize,
    form: usize,
    /// Place in the form; one past its end is the call of the clock.
    place: usize,
    beat: f64,
    next: usize,
    /// For each part: 0 it rests, 1 it plays, 2 it plays the other way.
    picks: [u8; score::PARTS],
    pace: f32,
}

/// Moves to its goal at an even pace.
#[derive(Clone, Copy)]
struct Fade {
    is: f32,
    goal: f32,
    pace: f32,
}

impl Fade {
    fn new(is: f32) -> Self {
        Self { is, goal: is, pace: 0.0 }
    }

    fn to(&mut self, goal: f32, seconds: f32) {
        (self.goal, self.pace) = (goal, 1.0 / (seconds * PARTS));
    }

    fn step(&mut self) -> f32 {
        self.is += (self.goal - self.is).clamp(-self.pace, self.pace);
        self.is
    }
}

pub struct Band {
    score: Score,
    player: Player,
    hall: Hall,
    dice: Dice,
    mood: Mood,
    home: Option<Going>,
    raid: Option<Going>,
    cue: Option<Going>,
    /// A cue that waits until it can be heard.
    asked: u8,
    /// The home piece, danger, raid; and everything, for a fight.
    fades: [Fade; 3],
    open: Fade,
    /// Parts played, and the part at which the next piece may start.
    now: u64,
    wait: u64,
    /// For each piece the order in which it was played last.
    last: [Option<usize>; PIECES],
    /// For each piece the part at which it began last; 0: never.
    played: [u64; PIECES],
    /// What was worked out and not handed out yet.
    ready: [[f32; 2]; PART],
    used: usize,
    heard: Heard,
}

impl Band {
    /// Reads the score and the instruments.
    pub fn new() -> Result<Self, String> {
        let score = Score::new()?;
        if score.pieces.len() > PIECES {
            return Err(format!("music: more than {PIECES} pieces"));
        }
        let mut band = Self {
            player: Player::new()?,
            score,
            hall: Hall::new(),
            dice: Dice(31),
            mood: Mood::default(),
            home: None,
            raid: None,
            cue: None,
            asked: 0,
            fades: [Fade::new(1.0), Fade::new(0.0), Fade::new(0.0)],
            open: Fade::new(1.0),
            now: 0,
            wait: 0,
            last: [None; PIECES],
            played: [0; PIECES],
            ready: [[0.0; 2]; PART],
            used: PART,
            heard: Heard::default(),
        };
        band.wait = band.rest(band.score.first_rest);
        Ok(band)
    }

    pub fn mood(&mut self, mood: Mood) {
        if mood.cue != self.mood.cue && (1..=self.score.cues.len()).contains(&usize::from(mood.cue)) {
            self.asked = mood.cue;
        }
        let elsewhere = mood.scene != self.mood.scene;
        self.mood = mood;
        if elsewhere {
            let [first, _] = self.score.scene(mood.scene);
            self.wait = self.rest(first);
            if let Some(home) = self.home {
                let stays = self.score.pieces[home.piece].scene == mood.scene;
                self.fades[0].to(if stays { 1.0 } else { 0.0 }, 2.0);
            }
        }
    }

    pub fn heard(&self) -> Heard {
        Heard { voices: self.player.sounding(), missed: self.player.missed, ..self.heard }
    }

    /// The name of a piece of [`Heard`].
    pub fn name(&self, piece: usize) -> &str {
        self.score.pieces.get(piece).map_or("", |p| &p.name)
    }

    /// Starts the next piece at once instead of after its pause.
    pub fn hurry(&mut self) {
        self.wait = self.now;
    }

    /// Adds left and right in turn, at 48,000 samples a second.
    pub fn add(&mut self, out: &mut [f32], gain: f32) {
        for pair in out.chunks_exact_mut(2) {
            if self.used == PART {
                self.part();
                self.used = 0;
            }
            let [left, right] = self.ready[self.used];
            pair[0] += left * gain;
            pair[1] += right * gain;
            self.used += 1;
        }
    }

    fn rest(&mut self, [least, most]: [f32; 2]) -> u64 {
        self.now + (self.dice.between(least, most) * PARTS) as u64
    }

    fn part(&mut self) {
        self.now += 1;
        let danger = if self.mood.tension >= 0.75 { 2 } else { usize::from(self.mood.tension >= 0.25) };
        if self.mood.silent {
            self.open.to(0.0, 1.0);
        } else {
            self.open.to(1.0, 3.0);
        }

        // Danger comes in on a bar line of the piece that plays.
        let line = self.home.is_none_or(|g| at_bar(&g, &self.score.pieces[g.piece]));
        if danger > 0 && self.raid.is_none() && line {
            self.raid = Some(begin(&self.score.raid, 0, None, &self.mood, 1.0, &mut self.dice));
            self.fades[0].to(0.0, 2.5);
        }
        if let Some(raid) = &self.raid {
            if at_bar(raid, &self.score.raid) {
                self.fades[1].to(if danger > 0 { 1.0 } else { 0.0 }, 4.0);
                self.fades[2].to(if danger > 1 { 1.0 } else { 0.0 }, 2.5);
            }
        }
        if self.asked > 0 && !self.mood.silent {
            let n = usize::from(self.asked - 1);
            self.player.stop(Layer::Cue);
            self.cue = Some(begin(&self.score.cues[n], n, None, &self.mood, 1.0, &mut self.dice));
            (self.heard.cue, self.asked) = (self.asked, 0);
            // It takes the place of the piece that plays.
            self.fades[0].to(0.0, 1.0);
        }
        let free = self.raid.is_none() && self.home.is_none() && self.cue.is_none();
        if danger == 0 && free && self.now >= self.wait && !self.mood.silent {
            self.choose();
        }

        let open = self.open.step();
        for fade in &mut self.fades {
            fade.step();
        }
        if self.home.is_some() && (self.fades[0].is <= 0.0 || open <= 0.0) {
            // After a change of scene the wait is set already.
            if self.home.is_some_and(|h| self.score.pieces[h.piece].scene == self.mood.scene) {
                self.wait = self.now + (self.score.rest_after_fight * PARTS) as u64;
            }
            self.home = None;
            self.player.stop(Layer::Home);
        }
        let quiet = self.fades[1].is <= 0.0 && self.fades[1].goal <= 0.0 && self.fades[2].is <= 0.0;
        if quiet && danger == 0 && self.raid.is_some_and(|r| r.beat > 1.0) {
            self.raid = None;
            self.wait = self.now + (self.score.rest_after_raid * PARTS) as u64;
            self.player.stop(Layer::Danger);
            self.player.stop(Layer::Raid);
        }

        if let Some(mut going) = self.home.take() {
            let piece = &self.score.pieces[going.piece];
            let piece_scene = piece.scene;
            let on = advance(&mut going, piece, &self.mood, &mut self.player, &mut self.dice, &mut self.heard);
            self.home = on.then_some(going);
            if !on {
                let [_, between] = self.score.scene(piece_scene);
                self.wait = self.rest(between);
            }
        }
        if let Some(mut going) = self.cue.take() {
            let piece = &self.score.cues[going.piece];
            if advance(&mut going, piece, &self.mood, &mut self.player, &mut self.dice, &mut self.heard) {
                self.cue = Some(going);
            } else {
                self.heard.cue = 0;
                if self.mood.scene == 0 {
                    self.wait = self.wait.max(self.now + (self.score.rest_after_fight * PARTS) as u64);
                }
            }
        }
        if let Some(mut going) = self.raid.take() {
            advance(&mut going, &self.score.raid, &self.mood, &mut self.player, &mut self.dice, &mut self.heard);
            self.raid = Some(going);
        }
        self.heard.piece = self.home.map(|g| g.piece);
        self.heard.raid = self.raid.is_some();

        self.ready = [[0.0; 2]; PART];
        let mut far = [0.0; PART];
        // Below the factory and the voices of the world.
        let [home, danger, raid] = self.fades.map(|f| f.is * open * QUIET);
        let gains = [home, danger, raid, open * QUIET];
        self.player.add(gains, &mut self.ready, &mut far);
        self.hall.add(&far, &mut self.ready);
    }

    fn choose(&mut self) {
        let mood = self.mood;
        // At night every second piece is the one that belongs to the night.
        let mut night = mood.scene == 0 && mood.night > 0.5 && self.dice.share() < 0.5;
        let pieces = &self.score.pieces;
        // Not two of the night in a row.
        let newest = self.played.iter().max().copied().filter(|&at| at > 0);
        night &= !pieces.iter().zip(self.played).any(|(p, at)| p.night && Some(at) == newest);
        let fits = |p: &Piece| {
            p.scene == mood.scene
                && (mood.scene == 1 || if night { p.night } else { !p.night && p.region == mood.region })
        };
        // Of those that fit, the one that was not heard for the longest.
        let longest = (0..pieces.len()).filter(|&n| fits(&pieces[n])).min_by_key(|&n| self.played.get(n));
        let found = longest.or_else(|| pieces.iter().position(|p| p.scene == mood.scene && !p.night));
        let Some(piece) = found else { return };
        // Slower in the dark.
        let pace = if mood.scene == 0 && mood.night > 0.5 && !night { 0.9 } else { 1.0 };
        self.heard.stroke = 0;
        self.fades[0] = Fade::new(1.0);
        let last = self.last.get(piece).copied().flatten();
        let going = begin(&self.score.pieces[piece], piece, last, &mood, pace, &mut self.dice);
        if let Some(last) = self.last.get_mut(piece) {
            *last = Some(going.form);
        }
        if let Some(at) = self.played.get_mut(piece) {
            *at = self.now;
        }
        self.heard.form = going.form;
        self.home = Some(going);
    }
}

fn at_bar(going: &Going, piece: &Piece) -> bool {
    let step = f64::from(piece.tempo / 60.0 / PARTS);
    going.beat % f64::from(piece.bar) < step
}

/// In another order than the `last` one.
fn begin(piece: &Piece, index: usize, last: Option<usize>, mood: &Mood, pace: f32, dice: &mut Dice) -> Going {
    let mut form = dice.next() as usize % piece.forms.len();
    if Some(form) == last {
        form = (form + 1) % piece.forms.len();
    }
    let mut going = Going { piece: index, form, place: 0, beat: 0.0, next: 0, picks: [0; score::PARTS], pace };
    pick(&mut going, piece, mood, dice);
    going
}

/// Which parts play in this section, and how. A section that comes again sounds different.
fn pick(going: &mut Going, piece: &Piece, mood: &Mood, dice: &mut Dice) {
    let section = piece.section(going.form, going.place);
    let again =
        piece.forms[going.form].iter().take(going.place).any(|&s| Some(s) == piece.index(going.form, going.place));
    going.picks = [0; score::PARTS];
    for (n, part) in section.parts.iter().enumerate() {
        let plays = part.stage <= mood.stage && dice.share() < part.chance;
        let other = part.or.is_some() && dice.share() < if again { 0.65 } else { 0.2 };
        going.picks[n] = u8::from(plays) + u8::from(plays && other);
    }
    // Of the parts that stand for one another, one is played.
    let mut n = 0;
    while n < section.parts.len() {
        let group = section.parts[n].twins.max(1);
        let one = dice.next() as usize % group;
        let plays = going.picks[n];
        (0..group).for_each(|t| going.picks[n + t] = if t == one { plays } else { 0 });
        n += group;
    }
}

/// One part of the piece further. `false`: it has ended.
fn advance(
    going: &mut Going,
    piece: &Piece,
    mood: &Mood,
    player: &mut Player,
    dice: &mut Dice,
    heard: &mut Heard,
) -> bool {
    let section = piece.section(going.form, going.place);
    // The last bar takes its time.
    let slow = if section.breathes && going.beat > f64::from(section.beats - piece.bar) { 0.94 } else { 1.0 };
    let step = f64::from(section.tempo * going.pace * slow / 60.0 / PARTS);
    let to = going.beat + step;
    while let Some(e) = section.events.get(going.next).filter(|e| f64::from(e.at) < to) {
        going.next += 1;
        let part = &section.parts[usize::from(e.part)];
        let pick = going.picks[usize::from(e.part)];
        if pick == 0 {
            continue;
        }
        let (instrument, up) = part.or.filter(|_| pick == 2).unwrap_or((part.play, 0));
        let from = ((f64::from(e.at) - going.beat) / step).max(0.0) * PART as f64;
        // Nobody plays exactly in time or equally loud. The clock does.
        let human = if e.stroke > 0 { 0.0 } else { dice.share() * part.loose };
        let mut late = from as f32 + human * crate::RATE as f32;
        let loud = e.loud * if e.stroke > 0 { 1.0 } else { dice.between(0.86, 1.08) };
        let seconds = e.lasts * 60.0 / (section.tempo * going.pace);
        let note = (i32::from(e.note) + up) as f32;
        if e.grace > 0 && dice.share() < 0.22 {
            let grace = (i32::from(e.grace) + up) as f32;
            player.start(part.layer, instrument, grace, 0.09, loud * 0.7, late, false);
            late += 0.085 * crate::RATE as f32;
        }
        player.start(part.layer, instrument, note, seconds, loud, late, part.or.is_some());
        heard.notes += 1;
        if e.stroke > 0 {
            heard.stroke = e.stroke;
        }
    }
    going.beat = to;
    if to >= f64::from(section.beats) {
        going.beat -= f64::from(section.beats);
        (going.next, going.place) = (0, going.place + 1);
        if going.place >= piece.places(going.form) {
            if !piece.endless {
                return false;
            }
            // Another order, that doesn't begin with what was just heard.
            let last = piece.index(going.form, going.place - 1);
            going.place = 0;
            going.form = (going.form + 1 + dice.next() as usize % (piece.forms.len() - 1).max(1)) % piece.forms.len();
            if piece.index(going.form, 0) == last {
                going.place = 1;
            }
        }
        pick(going, piece, mood, dice);
    }
    true
}

#[cfg(test)]
mod tests {
    use super::*;
    use player::Take;

    fn score() -> Score {
        Score::new().unwrap()
    }

    /// Where a tune lands on the first and third beat, it belongs to the chord, or it would sound wrong.
    #[test]
    fn tunes_fit_their_chords() {
        let score = score();
        for piece in score.pieces.into_iter().chain(score.cues) {
            for section in piece.sections.iter().filter(|s| !s.chords.is_empty()) {
                for (n, part) in section.parts.iter().enumerate() {
                    let (mut fit, mut all) = (0, 0);
                    // Drones and drums stay where they are.
                    let moves = |e: &&score::Event| usize::from(e.part) == n && e.lasts < section.beats;
                    for e in section.events.iter().filter(moves).filter(|_| part.loose > 0.01) {
                        if e.at % piece.bar == 0.0 || piece.bar == 4.0 && e.at % 4.0 == 2.0 {
                            let chord = &section.chords[(e.at / piece.bar) as usize];
                            all += 1;
                            fit += usize::from(chord.contains(&(i32::from(e.note) % 12)));
                        }
                    }
                    assert!(fit * 100 >= all * 90, "{}: part {n}, {fit} of {all}", piece.name);
                }
            }
        }
    }

    /// Every note, also played the other way, lies near a recorded one.
    #[test]
    fn instruments_reach_their_notes() {
        let player = Player::new().unwrap();
        let score = score();
        for piece in score.pieces.iter().chain(&score.cues).chain([&score.raid]) {
            for section in &piece.sections {
                assert!(section.parts.len() <= score::PARTS);
                for e in &section.events {
                    let part = &section.parts[usize::from(e.part)];
                    for (instrument, up) in [Some((part.play, 0)), part.or].into_iter().flatten() {
                        let i = &player.instruments[instrument];
                        let note = (i32::from(e.note) + up) as f32;
                        let far = |t: &Take| if note > t.note { (note - t.note) * 1.6 } else { t.note - note };
                        let least = i.takes.iter().map(far).fold(99.0, f32::min);
                        // A drone and a bell may be slowed down far.
                        assert!(
                            least <= if ["pipe", "bell"].contains(&i.name.as_str()) { 20.0 } else { 12.0 },
                            "{}: {} can't play {note}",
                            piece.name,
                            i.name
                        );
                    }
                }
            }
        }
    }

    /// Cents from its note: where the first harmonics lie, the loud ones counted more.
    fn off(x: &[f32], rate: f32, note: f32) -> f32 {
        let strength = |f: f32| {
            let (w, length) = (std::f32::consts::TAU * f / rate, x.len() as f32);
            let (mut sin, mut cos) = (0.0, 0.0);
            for (i, x) in x.iter().enumerate() {
                let i = i as f32;
                let x = x * (0.5 - 0.5 * (std::f32::consts::TAU * i / length).cos());
                sin += x * (w * i).sin();
                cos += x * (w * i).cos();
            }
            (sin * sin + cos * cos).sqrt()
        };
        let (mut sum, mut weights) = (0.0, 0.0);
        for k in 1..=4 {
            let looks = (-10..=10).map(|n| n as f32 * 6.0);
            let looks = looks.map(|c| (strength(k as f32 * 440.0 * 2f32.powf((note - 69.0 + c / 100.0) / 12.0)), c));
            let (loud, cents) = looks.max_by(|a, b| a.0.total_cmp(&b.0)).unwrap();
            (sum, weights) = (sum + loud * cents, weights + loud);
        }
        sum / weights
    }

    #[test]
    fn instruments_are_in_tune() {
        let mut wrong = vec![];
        let player = Player::new().unwrap();
        for i in player.instruments.iter().filter(|i| !i.name.contains("drum") && i.name != "bell") {
            let tape = &player.tapes[i.tape];
            for t in &i.takes {
                // Past the start, where a string is still settling.
                let from = t.from + t.again.unwrap_or(2400);
                let x = &tape.samples[from..(from + 24_000).min(t.from + t.length)];
                let best = off(x, tape.rate, t.note);
                if best.abs() > 8.0 {
                    wrong.push(format!("{} {}: {best} cents off", i.name, t.note));
                }
            }
        }
        assert!(wrong.is_empty(), "{wrong:?}");
    }

    /// No jump where a held note goes back.
    #[test]
    fn loops_dont_click() {
        let player = Player::new().unwrap();
        for i in &player.instruments {
            for t in i.takes.iter().filter(|t| t.again.is_some()) {
                let x = &player.tapes[i.tape].samples[t.from..t.from + t.length];
                let again = t.again.unwrap();
                let usual =
                    x[again..].windows(2).map(|w| (w[1] - w[0]).powi(2)).sum::<f32>() / (t.length - again) as f32;
                let jump = (x[again] - x[t.length - 1]).abs();
                assert!(jump < 4.0 * usual.sqrt() + 0.002, "{} {}: {jump}", i.name, t.note);
            }
        }
    }
}
