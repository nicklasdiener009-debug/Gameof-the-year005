//! The server's side of a duel: also fair when one of the two has a slow connection.
use crate::contact::{step, Kind, Pair};
use crate::fighter::*;
use crate::maths::*;
use crate::numbers::Rules;
use crate::strike::{blocked, covers, held, wound};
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
    /// The guard when it landed on the defender's screen: whether it held, and whether that was a parry.
    seen: Option<(bool, bool)>,
}

#[derive(Clone)]
pub struct Duel {
    pub fighters: [Fighter; 2],
    pub pair: Pair,
    pub step: u32,
    past: VecDeque<[Fighter; 2]>,
    blows: Vec<Blow>,
    seen: [u32; 2],
    /// How many hundredths of a step each player sees a strike late, smoothed.
    late: [i64; 2],
}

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
            late: [0; 2],
        }
    }

    /// One step of 1/60 s. Whatever the inputs say, they are forced into the allowed range.
    pub fn step(&mut self, rules: &Rules, input: &[Input; 2]) -> Vec<Event> {
        let mut input = input.map(|i| i.clean(rules));
        for (i, seen) in input.iter_mut().zip(&mut self.seen) {
            // nobody has seen the future, and nobody sees the past again
            *seen = i.seen.min(self.step + 1).max(*seen);
            i.seen = *seen;
        }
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
                Kind::Hit => self.blows.push(Blow {
                    by: c.by,
                    part: usize::from(c.part),
                    damage: c.damage,
                    at: self.step,
                    place: c.pos,
                    way: c.dir,
                    side: self.fighters[c.by].side,
                    stab: self.fighters[c.by].stab,
                    seen: None,
                }),
                Kind::Block => {
                    // the timing counts as the defender saw it
                    let late = i64::from(self.step.saturating_sub(input[struck].seen)).min(rules.net.wait_cap_steps);
                    let d = &mut self.fighters[struck];
                    let parry = d.alive && d.guard > 0 && d.guard + late <= rules.guard.parry;
                    if parry {
                        // `step` took it for an ordinary block: undo that
                        d.stamina += rules.guard.cost * 1000;
                        if d.phase == OPEN {
                            d.phase = FREE;
                        }
                        held(rules, d, true);
                        let a = &mut self.fighters[c.by];
                        (a.wy, a.wp) = (-a.wy * 4, -a.wp * 4);
                        blocked(rules, a, true);
                    }
                    say(if parry { What::Parry } else { What::Block }, Some(struck));
                }
            }
        }
        self.judge(rules, &input, &mut events);
        events
    }

    /// What follows from a blow starts for both at the same step: after the longer of the two delays.
    fn measure(&mut self, rules: &Rules, input: &[Input; 2]) {
        for (who, late) in self.late.iter_mut().enumerate() {
            let other = &self.fighters[1 - who];
            if other.phase == SWING && other.t > rules.strike.hang {
                let now = i64::from((self.step + 1).saturating_sub(input[who].seen).min(60)) * 100;
                *late += (now - *late) / 16;
            }
        }
        let lag = ((self.late[0].max(self.late[1]) + 99) / 100).clamp(0, rules.net.wait_cap_steps);
        for f in self.fighters.iter_mut().filter(|f| f.fate == 0) {
            f.lag = lag;
        }
    }

    fn judge(&mut self, rules: &Rules, input: &[Input; 2], events: &mut Vec<Event>) {
        // blows that land at the same moment both count, whoever comes first in the list
        let stood = [self.fighters[0].alive, self.fighters[1].alive];
        let mut fell = [u32::MAX; 2];
        let mut blows = std::mem::take(&mut self.blows);
        blows.sort_by_key(|b| b.at);
        for mut b in blows {
            let struck = 1 - b.by;
            let landed = input[struck].seen >= b.at;
            let d = &self.fighters[struck];
            if landed && b.seen.is_none() {
                b.seen = Some((covers(rules, d, b.side, b.stab), d.guard <= rules.guard.parry));
            }
            let waited = i64::from(self.step - b.at);
            if waited < d.lag || !landed && waited < rules.net.wait_cap_steps {
                self.blows.push(b);
                continue;
            }
            let event = |what, damage| Event {
                what,
                who: Some(struck),
                part: Some(b.part),
                step: b.at,
                place: b.place,
                way: b.way,
                damage,
            };
            if let Some((true, parry)) = b.seen {
                // both have already waited
                let lag = self.fighters[0].lag;
                self.fighters.iter_mut().for_each(|f| f.lag = 0);
                if self.fighters[b.by].alive {
                    blocked(rules, &mut self.fighters[b.by], parry);
                }
                held(rules, &mut self.fighters[struck], parry);
                self.fighters.iter_mut().for_each(|f| f.lag = lag);
                events.push(Event { part: None, ..event(if parry { What::Parry } else { What::Block }, 0) });
            } else if landed && !self.near(rules, &b) {
                events.push(event(What::Missed, 0));
            } else if self.fighters[struck].alive && stood[b.by] && fell[b.by] >= b.at {
                let dead = wound(rules, &mut self.fighters[struck], b.part, b.damage, b.way);
                events.push(event(What::Wound, b.damage));
                if dead {
                    fell[struck] = b.at;
                    events.push(event(What::Death, 0));
                }
            }
        }
    }

    /// Is the body still where the blade passed on the defender's screen?
    fn near(&self, rules: &Rules, b: &Blow) -> bool {
        let body = &self.fighters[1 - b.by];
        let gap = (b.at.saturating_sub(2)..=b.at + 1)
            .filter_map(|s| self.past.get(self.past.len().checked_sub(1 + self.step.checked_sub(s)? as usize)?))
            .map(|old| {
                let blade = old[b.by].pose(rules);
                (0..7).fold(i64::MAX, |least, i| {
                    let (from, to, radius) = body.part(rules, i);
                    let (_, _, x, y) = closest(blade.hand, blade.tip, from, to);
                    least.min((x - y).length() - radius * MM)
                })
            })
            .min();
        gap.is_none_or(|gap| gap < rules.net.evade_gap * MM)
    }
}
