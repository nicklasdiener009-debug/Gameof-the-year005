//! A fight as bytes, for saves, hashes and for starting a client. Nothing is left out: a fight that was saved and read
//! goes on exactly as if it had never stopped.
//!
//! Bytes may come from a damaged file. What no fight can lead to is refused, so that going on never fails.
use crate::contact::{Pairs, BOUND, STOPPED};
use crate::fight::{Blow, Fight, Player, Verdict, KEEP, MOST_FIGHTERS};
use crate::fighter::{within, Fighter, Input};
use crate::maths::{v, Q, V3};
use ff_base::{Bad, Reader, Wire};

/// A strike gives one blow, and that waits for less time than two strikes take. So this is more than ever wait.
const MOST_BLOWS: usize = 8;
/// Further than any place of a fight, in 1/100 mm.
const FAR: i64 = 100_000_000;

impl Wire for Input {
    fn put(&self, out: &mut Vec<u8>) {
        self.seen.put(out);
        [self.yaw, self.pitch, self.face].iter().for_each(|n| n.put(out));
        self.reach.put(out);
        self.buttons.put(out);
        self.left.put(out);
        self.forward.put(out);
    }
    /// Any values are fine here: a fight forces them into the allowed range.
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self {
            seen: Wire::get(r)?,
            yaw: Wire::get(r)?,
            pitch: Wire::get(r)?,
            face: Wire::get(r)?,
            reach: Wire::get(r)?,
            buttons: Wire::get(r)?,
            left: Wire::get(r)?,
            forward: Wire::get(r)?,
        })
    }
}

fn put_place(p: V3, out: &mut Vec<u8>) {
    [p.x, p.y, p.z].iter().for_each(|n| n.put(out));
}
fn get_place(r: &mut Reader, far: i64) -> Result<V3, Bad> {
    Ok(v(within(r, -far, far)?, within(r, -far, far)?, within(r, -far, far)?))
}
/// A number below `end`.
fn below(r: &mut Reader, end: usize) -> Result<usize, Bad> {
    let n = u32::get(r)? as usize;
    if n < end {
        Ok(n)
    } else {
        Err(Bad::Value)
    }
}
/// A step that has been.
fn been(r: &mut Reader, now: u32) -> Result<u32, Bad> {
    let step = u32::get(r)?;
    if step <= now {
        Ok(step)
    } else {
        Err(Bad::Value)
    }
}
fn been_or_not(r: &mut Reader, now: u32) -> Result<Option<u32>, Bad> {
    Ok(if bool::get(r)? { Some(been(r, now)?) } else { None })
}

impl Blow {
    fn put(&self, out: &mut Vec<u8>) {
        [self.by, self.on, self.part].iter().for_each(|n| (*n as u32).put(out));
        self.damage.put(out);
        self.at.put(out);
        put_place(self.place, out);
        put_place(self.way, out);
        self.stood.0.put(out);
        self.stood.1.put(out);
        self.side.put(out);
        [self.stab, self.met, self.reaches, self.verdict.is_some()].iter().for_each(|b| b.put(out));
        if let Some(v) = self.verdict {
            [v.guarded, v.parry, v.near].iter().for_each(|b| b.put(out));
        }
    }
    fn get(r: &mut Reader, fighters: usize, now: u32) -> Result<Self, Bad> {
        let (by, on) = (below(r, fighters)?, below(r, fighters)?);
        if by == on {
            return Err(Bad::Value);
        }
        Ok(Self {
            by,
            on,
            part: below(r, 7)?,
            damage: within(r, 0, 1_000_000)?,
            at: been(r, now)?,
            place: get_place(r, FAR)?,
            way: get_place(r, 2 * Q)?,
            stood: (within(r, -FAR, FAR)?, within(r, -FAR, FAR)?),
            side: within(r, -180_000, 180_000)?,
            stab: bool::get(r)?,
            met: bool::get(r)?,
            reaches: bool::get(r)?,
            verdict: if bool::get(r)? {
                Some(Verdict { guarded: bool::get(r)?, parry: bool::get(r)?, near: bool::get(r)? })
            } else {
                None
            },
        })
    }
}

impl Player {
    fn put(&self, out: &mut Vec<u8>) {
        self.seen.put(out);
        self.delay.iter().for_each(|d| d.put(out));
        self.since.put(out);
        self.died.put(out);
        self.left.put(out);
    }
    fn get(r: &mut Reader, now: u32) -> Result<Self, Bad> {
        // nobody has seen more than the step that comes next
        let seen = been(r, now.saturating_add(1))?;
        let mut delay = [None; 2];
        for d in &mut delay {
            if bool::get(r)? {
                *d = Some(within(r, 0, i64::from(u32::MAX))?);
            }
        }
        Ok(Self { seen, delay, since: been(r, now)?, died: been_or_not(r, now)?, left: been_or_not(r, now)? })
    }
}

impl Pairs {
    fn put(&self, out: &mut Vec<u8>) {
        (self.first as u32).put(out);
        (self.bound.len() as u32).put(out);
        for ((a, b), steps) in &self.bound {
            (*a as u32).put(out);
            (*b as u32).put(out);
            steps.put(out);
        }
        (self.stopped.len() as u32).put(out);
        for (who, steps) in &self.stopped {
            (*who as u32).put(out);
            steps.put(out);
        }
    }
    fn get(r: &mut Reader, fighters: usize) -> Result<Self, Bad> {
        let mut pairs = Self { first: below(r, 2)?, ..Self::default() };
        for _ in 0..u32::get(r)? {
            let key = (below(r, fighters)?, below(r, fighters)?);
            // in order and each once, so that a fight has exactly one form as bytes
            if key.0 >= key.1 || pairs.bound.last_key_value().is_some_and(|(last, _)| *last >= key) {
                return Err(Bad::Value);
            }
            pairs.bound.insert(key, within(r, 1, BOUND)?);
        }
        for _ in 0..u32::get(r)? {
            let who = below(r, fighters)?;
            if pairs.stopped.last_key_value().is_some_and(|(last, _)| *last >= who) {
                return Err(Bad::Value);
            }
            pairs.stopped.insert(who, within(r, 1, STOPPED)?);
        }
        Ok(pairs)
    }
}

fn get_fighters(r: &mut Reader, most: usize) -> Result<Vec<Fighter>, Bad> {
    let count = r.length()?;
    if count > most {
        return Err(Bad::Value);
    }
    (0..count).map(|_| Fighter::get(r)).collect()
}

/// More than a year without a stop. Later steps are refused, so that counting on never runs over.
const LAST_STEP: u32 = u32::MAX / 2;

impl Wire for Fight {
    fn put(&self, out: &mut Vec<u8>) {
        self.step.put(out);
        self.fighters.put(out);
        self.players.iter().for_each(|p| p.put(out));
        self.pairs.put(out);
        (self.blows.len() as u32).put(out);
        self.blows.iter().for_each(|b| b.put(out));
        (self.past.len() as u32).put(out);
        self.past.iter().for_each(|f| f.put(out));
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let step = been(r, LAST_STEP)?;
        let fighters = get_fighters(r, MOST_FIGHTERS)?;
        let count = fighters.len();
        let players = (0..count).map(|_| Player::get(r, step)).collect::<Result<_, _>>()?;
        let pairs = Pairs::get(r, count)?;
        let waiting = below(r, MOST_BLOWS * count + 1)?;
        let blows = (0..waiting).map(|_| Blow::get(r, count, step)).collect::<Result<_, _>>()?;
        let kept = below(r, KEEP + 1)?;
        let past = (0..kept).map(|_| get_fighters(r, count)).collect::<Result<_, _>>()?;
        Ok(Self { fighters, pairs, step, past, blows, players })
    }
}
