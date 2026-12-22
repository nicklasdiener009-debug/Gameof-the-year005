//! Walking to a place with nothing but the keys a person has.

use ff_api::{Axis, PlayerCommand};
use ff_client_core::Client;
use std::time::Duration;

/// No nearer after this long means that something is in the way.
const PATIENCE: Duration = Duration::from_millis(700);
/// How long to go around it, a bit longer each time.
const AROUND: Duration = Duration::from_millis(900);

#[derive(Default)]
pub struct Legs {
    goal: Option<([f64; 2], f64)>,
    nearest: f64,
    lost: Duration,
    around: Duration,
    tries: u32,
}

impl Legs {
    pub fn to(x: f64, z: f64, near: f64) -> Self {
        Self { goal: Some(([x, z], near)), nearest: f64::MAX, ..Self::default() }
    }

    pub fn arrived(&self) -> bool {
        self.goal.is_none()
    }

    pub fn step(&mut self, client: &mut Client, passed: Duration) {
        let me = client.me();
        let still = PlayerCommand::Move {
            right: Axis::new(0),
            forward: Axis::new(0),
            turn: me.turn,
            jump: false,
            sprint: false,
        };
        let Some(([x, z], near)) = self.goal else {
            client.send(still);
            return;
        };
        let (dx, dz) = (x - f64::from(me.pos.x), z - f64::from(me.pos.z));
        let far = dx.hypot(dz);
        if far <= near {
            *self = Self::default();
            client.send(still);
            return;
        }
        if far < self.nearest - 100.0 {
            (self.nearest, self.lost, self.tries) = (far, Duration::ZERO, 0);
        } else if self.around.is_zero() {
            self.lost += passed;
        }
        // The way back from the last detour has to be walked first.
        if self.around.is_zero() && self.lost > PATIENCE + AROUND * self.tries {
            self.tries += 1;
            self.around = AROUND * self.tries;
            self.lost = Duration::ZERO;
        }
        // Clockwise from north, 65536 for a whole turn.
        let straight = dx.atan2(dz) / std::f64::consts::TAU * 65536.0;
        let side = match (self.around.is_zero(), self.tries % 2) {
            (true, _) => 0.0,
            (_, 1) => 16384.0,
            _ => -16384.0,
        };
        self.around = self.around.saturating_sub(passed);
        let turn = (straight + side).rem_euclid(65536.0) as u16;
        let jump = !self.around.is_zero() && me.on_ground;
        client.send(PlayerCommand::Move { right: Axis::new(0), forward: Axis::new(127), turn, jump, sprint: true });
    }
}
