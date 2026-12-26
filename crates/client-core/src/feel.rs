//! How keys turn into movement and blows: a body that takes a moment to get going, to stop and to turn round, and taps
//! that come a moment too early and still count. It only shapes the wishes of this player before they go out. The rules
//! never see it, so it gives nobody anything that keys could not do. The same at any number of frames a second.

use ff_api::{Axis, PlayerCommand};
use std::f64::consts::TAU;

const WALK_MM_S: f64 = ff_players::WALK_MM_S as f64;
const SPRINT_MM_S: f64 = ff_players::SPRINT_MM_S as f64;
const CREEP_MM_S: f64 = ff_players::CREEP_MM_S as f64;

/// Millimetres a second, gained in a second: full walking speed in 0.09 s, and to a stand a little sooner.
const START: f64 = 45_000.0;
const STOP: f64 = 60_000.0;
/// In the air there is nothing to push off from: a jump keeps most of its way, but can still be steered.
const IN_AIR: f64 = 14_000.0;
/// So many seconds before it can be done a jump or a blow may be asked for.
const JUMP_EARLY: f64 = 0.12;
const BLOW_EARLY: f64 = 0.25;

const STRIKE: u8 = 1;
const GUARD: u8 = 2;
const ASIDE: u8 = 4;

/// What the body does in this frame.
#[derive(Clone, Copy, Debug, Default)]
pub struct Now {
    pub on_ground: bool,
    /// In a saddle or behind a cart: these have a weight of their own.
    pub rides: bool,
    /// The own weapon winds up, or the own body steps aside: what was asked for has begun.
    pub winds_up: bool,
    pub steps_aside: bool,
}

#[derive(Debug, Default)]
pub struct Feel {
    /// The last wish of the keys to walk or to fight.
    wish: Option<PlayerCommand>,
    /// To the east and north, in millimetres a second.
    speed: [f64; 2],
    jump: Early,
    strike: Early,
    /// The strike that was asked for is a thrust.
    thrust: bool,
    aside: Early,
}

/// A key that went down, and how much longer that counts.
#[derive(Debug, Default)]
struct Early {
    down: bool,
    left: f64,
}

impl Early {
    fn press(&mut self, down: bool, counts: f64) {
        if down && !self.down {
            self.left = counts;
        }
        self.down = down;
    }

    fn pass(&mut self, seconds: f64) {
        self.left = (self.left - seconds).max(0.0);
    }

    fn holds(&self) -> bool {
        self.down || self.left > 0.0
    }
}

/// Full keys in both directions are no faster than one.
fn full_speed(right: Axis, forward: Axis, turn: u16, most: f64) -> [f64; 2] {
    let (right, forward) = (f64::from(right.get()), f64::from(forward.get()));
    let (sin, cos) = (f64::from(turn) / 65536.0 * TAU).sin_cos();
    let part = most / right.hypot(forward).max(127.0);
    [(forward * sin + right * cos) * part, (forward * cos - right * sin) * part]
}

impl Feel {
    /// What the keys ask for. Gives false for a wish that isn't walking or fighting.
    pub fn take(&mut self, wish: &PlayerCommand) -> bool {
        match *wish {
            PlayerCommand::Move { jump, .. } => {
                self.jump.press(jump, JUMP_EARLY);
                (self.strike, self.aside) = Default::default();
            }
            PlayerCommand::Fight { buttons, reach, .. } => {
                if buttons & STRIKE != 0 {
                    self.thrust = reach > 0;
                }
                // With the guard up the same button beats a blade away, where the moment is the whole art.
                let guards = buttons & GUARD != 0;
                self.strike.press(buttons & STRIKE != 0, if guards { 0.0 } else { BLOW_EARLY });
                if guards {
                    self.strike.left = 0.0;
                }
                self.aside.press(buttons & ASIDE != 0, BLOW_EARLY);
                self.jump = Early::default();
            }
            // Nobody jumps or strikes bent low.
            PlayerCommand::Creep { .. } => (self.jump, self.strike, self.aside) = Default::default(),
            _ => return false,
        }
        self.wish = Some(wish.clone());
        true
    }

    /// The wish that goes out for a frame of `seconds`.
    pub fn shape(&mut self, now: Now, seconds: f64) -> Option<PlayerCommand> {
        let mut wish = self.wish.clone()?;
        if now.winds_up {
            self.strike.left = 0.0;
        }
        if now.steps_aside {
            self.aside.left = 0.0;
        }
        match &mut wish {
            PlayerCommand::Fight { buttons, reach, right, forward, turn, .. } => {
                // The rules of fighting give legs their own weight.
                self.speed = full_speed(*right, *forward, *turn, WALK_MM_S);
                if self.strike.holds() && self.thrust {
                    *reach = 1;
                }
                *buttons |= if self.strike.holds() { STRIKE } else { 0 } | if self.aside.holds() { ASIDE } else { 0 };
            }
            PlayerCommand::Move { right, forward, turn, jump, sprint } => {
                *jump = self.jump.holds();
                let to = full_speed(*right, *forward, *turn, if *sprint { SPRINT_MM_S } else { WALK_MM_S });
                if now.rides || self.go(to, now.on_ground, seconds) {
                    self.speed = to;
                } else {
                    let [east, north] = self.speed;
                    let (sin, cos) = (f64::from(*turn) / 65536.0 * TAU).sin_cos();
                    *sprint = east.hypot(north) > WALK_MM_S;
                    let part = 127.0 / if *sprint { SPRINT_MM_S } else { WALK_MM_S };
                    let axis = |speed: f64| Axis::new((speed * part).round().clamp(-127.0, 127.0) as i8);
                    (*right, *forward) = (axis(east * cos - north * sin), axis(east * sin + north * cos));
                }
            }
            // So slow that nobody has to get going.
            PlayerCommand::Creep { right, forward, turn } => {
                self.speed = full_speed(*right, *forward, *turn, CREEP_MM_S);
            }
            _ => {}
        }
        for key in [&mut self.jump, &mut self.strike, &mut self.aside] {
            key.pass(seconds);
        }
        Some(wish)
    }

    /// Brings the speed nearer to `to`. True once it is there.
    fn go(&mut self, to: [f64; 2], on_ground: bool, seconds: f64) -> bool {
        let off = [to[0] - self.speed[0], to[1] - self.speed[1]];
        let far = off[0].hypot(off[1]);
        let most = if !on_ground {
            IN_AIR
        } else if to[0].hypot(to[1]) < self.speed[0].hypot(self.speed[1]) {
            STOP
        } else {
            START
        } * seconds;
        if far <= most {
            return true;
        }
        self.speed = [self.speed[0] + off[0] / far * most, self.speed[1] + off[1] / far * most];
        false
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const GROUND: Now = Now { on_ground: true, rides: false, winds_up: false, steps_aside: false };

    fn keys(right: i8, forward: i8, turn: u16, jump: bool, sprint: bool) -> PlayerCommand {
        PlayerCommand::Move { right: Axis::new(right), forward: Axis::new(forward), turn, jump, sprint }
    }

    fn fight(buttons: u8) -> PlayerCommand {
        let axis = Axis::new(0);
        PlayerCommand::Fight { seen: 0, yaw: 0, pitch: 0, turn: 0, reach: 0, buttons, right: axis, forward: axis }
    }

    /// Speed to the east and north in mm/s, as the rules of walking read a wish.
    fn speed(wish: &PlayerCommand) -> [f64; 2] {
        let PlayerCommand::Move { right, forward, turn, sprint, .. } = *wish else { panic!("{wish:?}") };
        full_speed(right, forward, turn, if sprint { SPRINT_MM_S } else { WALK_MM_S })
    }

    fn jumps(wish: Option<PlayerCommand>) -> bool {
        matches!(wish, Some(PlayerCommand::Move { jump: true, .. }))
    }

    fn strikes(wish: Option<PlayerCommand>) -> bool {
        matches!(wish, Some(PlayerCommand::Fight { buttons, .. }) if buttons & STRIKE != 0)
    }

    /// The keys to crouch win over those held before, and go out as they are.
    #[test]
    fn who_crouches_walks_no_more() {
        let mut feel = Feel::default();
        assert!(feel.take(&keys(0, 127, 0, true, true)));
        feel.shape(GROUND, 0.01);
        let low = PlayerCommand::Creep { right: Axis::new(0), forward: Axis::new(127), turn: 0 };
        assert!(feel.take(&low));
        assert_eq!(feel.shape(GROUND, 0.01), Some(low.clone()));
        assert_eq!(feel.shape(GROUND, 0.01), Some(low));
        feel.take(&keys(0, 127, 0, false, false));
        assert!(matches!(feel.shape(GROUND, 0.01), Some(PlayerCommand::Move { jump: false, .. })));
    }

    #[test]
    fn full_speed_comes_quickly_and_is_exact() {
        for rate in [30.0, 60.0, 144.0] {
            let mut feel = Feel::default();
            for wanted in
                [keys(0, 127, 9000, false, false), keys(127, 0, 9000, false, true), keys(0, 0, 0, false, false)]
            {
                feel.take(&wanted);
                let mut time = 0.0;
                while feel.shape(GROUND, 1.0 / rate).unwrap() != wanted {
                    time += 1.0 / rate;
                    assert!(time < 0.2, "{wanted:?} takes too long at {rate}");
                }
            }
        }
    }

    #[test]
    fn on_the_way_it_never_goes_faster_than_the_keys_allow_and_never_jumps() {
        let mut feel = Feel::default();
        let mut before = [0.0, 0.0];
        for frame in 0..400_u32 {
            let turn = (frame * 700) as u16;
            let way = if frame / 40 % 2 == 0 { 127 } else { -127 };
            feel.take(&keys(way, 127, turn, false, frame / 90 % 2 == 0));
            let now = speed(&feel.shape(Now { on_ground: frame % 50 > 20, ..GROUND }, 1.0 / 60.0).unwrap());
            assert!(now[0].hypot(now[1]) <= SPRINT_MM_S + 1.0);
            let change = (now[0] - before[0]).hypot(now[1] - before[1]);
            assert!(change <= STOP / 60.0 + 100.0, "{change} in frame {frame}");
            before = now;
        }
    }

    #[test]
    fn a_jump_keeps_its_way() {
        let mut feel = Feel::default();
        feel.take(&keys(0, 127, 0, false, true));
        (0..30).for_each(|_| drop(feel.shape(GROUND, 1.0 / 60.0)));
        feel.take(&keys(0, 0, 0, false, false));
        let air = Now { on_ground: false, ..GROUND };
        let after = (0..12).map(|_| speed(&feel.shape(air, 1.0 / 60.0).unwrap())).last().unwrap();
        assert!((3500.0..5000.0).contains(&after[1]), "{after:?}");
    }

    #[test]
    fn an_early_jump_counts_once_and_not_for_ever() {
        let mut feel = Feel::default();
        feel.take(&keys(0, 0, 0, true, false));
        assert!(jumps(feel.shape(GROUND, 0.05)));
        feel.take(&keys(0, 0, 0, false, false));
        assert!(jumps(feel.shape(GROUND, 0.05)));
        assert!(jumps(feel.shape(GROUND, 0.05)));
        assert!(!jumps(feel.shape(GROUND, 0.05)));
    }

    #[test]
    fn an_early_strike_waits_until_it_begins() {
        let mut feel = Feel::default();
        feel.take(&fight(STRIKE));
        assert!(strikes(feel.shape(GROUND, 0.05)));
        feel.take(&fight(0));
        assert!(strikes(feel.shape(GROUND, 0.05)));
        assert!(!strikes(feel.shape(Now { winds_up: true, ..GROUND }, 0.05)), "it would be held on and on");
        assert!(!strikes(feel.shape(GROUND, 0.05)));
    }

    #[test]
    fn the_guard_calls_an_early_strike_off_and_a_parry_is_never_longer_than_the_key() {
        let mut feel = Feel::default();
        feel.take(&fight(STRIKE));
        feel.take(&fight(GUARD));
        assert!(!strikes(feel.shape(GROUND, 0.01)));
        feel.take(&fight(GUARD | STRIKE));
        assert!(strikes(feel.shape(GROUND, 0.01)));
        feel.take(&fight(GUARD));
        assert!(!strikes(feel.shape(GROUND, 0.01)));
    }
}
