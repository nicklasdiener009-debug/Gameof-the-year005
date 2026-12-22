//! The server's side of a duel: also fair when one of the two has a slow connection.
use crate::contact::{step, Kind, Pair};
use crate::fighter::*;
use crate::maths::*;
use crate::numbers::Rules;
use crate::strike::{blocked, covers, damage, held, wound};
use std::collections::VecDeque;

/// Steps of the past that are kept, to ask where a blade was on the defender's screen.
const KEEP: usize = 64;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum What {
    Clash,
    /// The flat of a blade, or one that was not striking. Hurts nobody.
    Slap,
    Wound,
    /// The one who was struck had already moved away on their own screen.
    Missed,
    Block,
    Parry,
    Death,
}

/// The place in `PARTS_OF_BODY`.
const CHEST: usize = 1;

/// `who` was hit, blocked or died. `None` for a clash.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Event {
    pub what: What,
    pub who: Option<usize>,
    pub part: Option<usize>,
    pub step: u32,
    pub place: V3,
    pub way: V3,
    pub damage: i64,
}

/// A blow that reached a body. What comes of it is decided when the one who was struck has seen it land.
#[derive(Clone)]
struct Blow {
    by: usize,
    part: usize,
    damage: i64,
    at: u32,
    place: V3,
    way: V3,
    side: i64,
    stab: bool,
    /// The blades met before it reached the body.
    met: bool,
    verdict: Option<Verdict>,
}

/// How things stood when the blow landed on the defender's own screen.
#[derive(Clone, Copy)]
struct Verdict {
    guarded: bool,
    parry: bool,
    near: bool,
}

#[derive(Clone)]
pub struct Duel {
    pub fighters: [Fighter; 2],
    pub pair: Pair,
    pub step: u32,
    past: VecDeque<[Fighter; 2]>,
    blows: Vec<Blow>,
    seen: [u32; 2],
    /// The least delay of each player, in steps, in this half minute and in the one before.
    /// The least and not the average, or a player could gain by being slow now and then.
    delay: [[Option<i64>; 2]; 2],
    /// When each one died. A blow that landed before still counts.
    died: [Option<u32>; 2],
}

/// Steps after which the least delay is measured anew.
const HALF_MINUTE: u32 = 1800;
/// Whoever has not said by then what they see is treated as if they saw everything at once.
const PATIENCE: u32 = 60;

impl Duel {
    pub fn new(rules: &Rules) -> Self {
        let fighters = [Fighter::new(rules, 0), Fighter::new(rules, 1)];
        Self {
            fighters,
            pair: Pair::default(),
            step: 0,
            past: VecDeque::from([fighters]),
            blows: vec![],
            seen: [0; 2],
            delay: [[None; 2]; 2],
            died: [None; 2],
        }
    }

    /// One step of 1/60 s. Whatever the inputs say, they are forced into the allowed range.
    pub fn step(&mut self, rules: &Rules, input: &[Input; 2]) -> Vec<Event> {
        let input = input.map(|i| i.clean(rules));
        self.measure(rules, &input);
        let mut contacts = vec![];
        step(rules, &mut self.fighters, &mut self.pair, &input, None, &mut contacts);
        self.step += 1;
        self.past.push_back(self.fighters);
        if self.past.len() > KEEP {
            self.past.pop_front();
        }

        let mut events = vec![];
        for c in contacts {
            let struck = 1 - c.by;
            let mut say = |what, who| {
                let part = (c.part < 7).then_some(usize::from(c.part));
                events.push(Event { what, who, part, step: self.step, place: c.pos, way: c.dir, damage: 0 });
            };
            match c.kind {
                Kind::Clash => say(What::Clash, None),
                Kind::Slap => say(What::Slap, Some(struck)),
                Kind::Hit | Kind::Block => {
                    let met = c.kind == Kind::Block;
                    let by = &self.fighters[c.by];
                    let part = if met { CHEST } else { usize::from(c.part) };
                    let damage = if met { damage(rules, by, &self.fighters[struck], part) } else { c.damage };
                    self.blows.push(Blow {
                        by: c.by,
                        part,
                        damage,
                        at: self.step,
                        place: c.pos,
                        way: c.dir,
                        side: by.side,
                        stab: by.stab,
                        met,
                        verdict: None,
                    });
                }
            }
        }
        self.judge(rules, &mut events);
        events
    }

    /// The usual delay of a player, in steps. One who has not said yet what they see counts as the slowest there is.
    pub fn delay(&self, rules: &Rules, who: usize) -> i64 {
        let most = rules.net.wait_cap_steps - rules.net.jitter_steps;
        self.delay[who].iter().flatten().min().map_or(most, |least| most.min(*least))
    }

    /// What each player has seen, and how slow their connections are.
    fn measure(&mut self, rules: &Rules, input: &[Input; 2]) {
        let next = i64::from(self.step) + 1;
        for (who, i) in input.iter().enumerate() {
            // nobody has seen the future, and nobody sees the past again
            let mut seen = i64::from(i.seen).min(next).max(i64::from(self.seen[who]));
            if seen == 0 && self.step >= PATIENCE {
                seen = next;
            }
            if self.step.is_multiple_of(HALF_MINUTE) && self.step > 0 {
                self.delay[who] = [None, self.delay[who][0]];
            }
            if seen > 0 {
                let least = &mut self.delay[who][0];
                *least = Some(least.map_or(next - seen, |old| old.min(next - seen)));
                // a player who suddenly claims to see less than usual gains nothing by it
                seen = seen.max(next - self.delay(rules, who) - rules.net.jitter_steps);
            }
            self.seen[who] = seen as u32;
        }
    }

    /// What follows from a blow starts for both at the same step: after the longer of the two delays. By then every
    /// screen has shown it, so all blows are settled in the order in which they landed.
    fn judge(&mut self, rules: &Rules, events: &mut Vec<Event>) {
        let longer = self.delay(rules, 0).max(self.delay(rules, 1));
        let wait = longer + rules.net.jitter_steps;
        let mut blows = std::mem::take(&mut self.blows);
        blows.sort_by_key(|b| b.at);
        for mut b in blows {
            let struck = 1 - b.by;
            let waited = i64::from(self.step - b.at);
            let late = waited >= rules.net.wait_cap_steps;
            let d = &self.fighters[struck];
            let guarded = covers(rules, d, b.side, b.stab);
            let parry = guarded && d.beat > 0;
            let seen = i64::from(self.seen[struck]) - i64::from(b.at);
            // the one with the faster connection gets a share of the extra time too, or a faked delay would pay
            let extra = (longer - self.delay(rules, struck)) * rules.net.share_pct / 100;
            if let Some(verdict) = &mut b.verdict {
                // that time can only help: a guard that held may be lowered again
                if seen <= extra {
                    verdict.guarded |= guarded;
                    verdict.parry |= parry;
                }
            } else if seen >= 0 || late {
                b.verdict = Some(Verdict { guarded, parry, near: self.near(rules, &b) });
                self.fighters[struck].locked = (wait - waited).max(0);
            }
            let Some(verdict) = b.verdict.filter(|_| waited >= wait) else {
                self.blows.push(b);
                continue;
            };
            let event = |what, damage| Event {
                what,
                who: Some(struck),
                part: Some(b.part),
                step: b.at,
                place: b.place,
                way: b.way,
                damage,
            };
            // a blow that landed before its owner died still counts, and so does nothing on the dead
            let in_time = |died: Option<u32>| died.is_none_or(|at| b.at <= at);
            if !in_time(self.died[b.by]) || !self.fighters[struck].alive {
                continue;
            }
            if verdict.guarded || b.met {
                blocked(rules, &mut self.fighters[b.by], verdict.parry);
            }
            if verdict.guarded {
                held(rules, &mut self.fighters[struck], verdict.parry);
                let what = if verdict.parry { What::Parry } else { What::Block };
                events.push(Event { part: None, ..event(what, 0) });
            } else if !verdict.near {
                events.push(event(What::Missed, 0));
            } else {
                events.push(event(What::Wound, b.damage));
                if wound(rules, &mut self.fighters[struck], b.part, b.damage, b.way) {
                    self.died[struck] = Some(b.at);
                    events.push(event(What::Death, 0));
                }
            }
        }
    }

    /// Did the one who was struck stay within reach of the blade, as they saw it? Only their own steps since the blow
    /// landed count, never how the blow itself shoved them.
    fn near(&self, rules: &Rules, b: &Blow) -> bool {
        let old = |step: u32| self.past.get(self.past.len().checked_sub(1 + self.step.checked_sub(step)? as usize)?);
        let Some(landed) = old(b.at) else { return true };
        let mut body = landed[1 - b.by];
        for then in (b.at + 1..=self.step).filter_map(old) {
            body.x += then[1 - b.by].vx / HZ;
            body.z += then[1 - b.by].vz / HZ;
        }
        if b.met {
            // it was stopped at a guard that is gone on the defender's screen: would it have gone on to the body?
            let blade = landed[b.by].pose(rules);
            return (0..7).any(|i| {
                let (from, to, radius) = body.part(rules, i);
                let (_, _, x, y) = closest(blade.hand, blade.hand, from, to);
                (x - y).length() < (rules.weapon.length + rules.arms.cut + radius + rules.net.evade_gap) * MM
            });
        }
        (b.at.saturating_sub(2)..=b.at + 1).filter_map(old).any(|then| {
            let blade = then[b.by].pose(rules);
            (0..7).any(|i| {
                let (from, to, radius) = body.part(rules, i);
                let (_, _, x, y) = closest(blade.hand, blade.tip, from, to);
                (x - y).length() < (radius + rules.net.evade_gap) * MM
            })
        })
    }
}
