//! Fights on the wire: what somebody with a sword in the hand wants, and what they see of the others.

use crate::kinds::split;
use crate::{ServerMessage, LARGEST_LOSSY};
use ff_api::{Axis, PlayerCommand, PlayerId, TeamId};
use ff_base::{wire_struct, Pos};
use ff_combat::Fighter;

/// The parts of a body that can be hurt.
pub const PARTS: usize = ff_combat::PARTS_OF_BODY.len();
/// Room for the own fighter and what stands beside it. A test holds the largest one there can be against it.
pub(crate) const OWN_BYTES: usize = 420;
const MOST_BLADES: usize = 32;

wire_struct! {
    /// The input of one step with a sword in the hand; see `PlayerCommand::Fight`. Takes the place of the `Move` of
    /// that step, and has its number.
    #[derive(Copy)]
    pub struct Swing {
        pub number: u32,
        pub seen: u64,
        pub yaw: i32,
        pub pitch: i32,
        pub turn: u16,
        pub reach: i8,
        pub buttons: u8,
        /// -127 to 127, relative to the view.
        pub right: i8,
        pub forward: i8,
    }
}

impl Swing {
    /// Nothing else can come from the real client. What a fighter can really do is decided by the fight.
    pub(crate) fn possible(&self) -> bool {
        let angle = |a: i32| (-180_000..=180_000).contains(&a);
        angle(self.yaw)
            && angle(self.pitch)
            && (-1..=1).contains(&self.reach)
            && self.buttons < 8
            && self.right > i8::MIN
            && self.forward > i8::MIN
    }

    /// What the simulation gets. Somebody without a sword in the hand walks: the client can't know at which step the
    /// server has put it away.
    pub fn command(&self, armed: bool) -> PlayerCommand {
        let Self { seen, yaw, pitch, turn, reach, buttons, right, forward, .. } = *self;
        let (right, forward) = (Axis::new(right), Axis::new(forward));
        if armed {
            PlayerCommand::Fight { seen, yaw, pitch, turn, reach, buttons, right, forward }
        } else {
            PlayerCommand::Move { right, forward, turn, jump: false, sprint: false }
        }
    }
}

wire_struct! {
    /// The own fighter with everything that is needed to go on from there, as `ff_combat` counts: from `middle`, and
    /// x to the left.
    #[derive(Copy)]
    pub struct OwnFighter {
        pub middle: Pos,
        pub fighter: Fighter,
    }
}

wire_struct! {
    /// Somebody else with a sword in the hand: as much as can be seen of them. How tired or hurt they are is not told.
    #[derive(Copy)]
    pub struct Blade {
        pub player: PlayerId,
        pub team: TeamId,
        /// The feet.
        pub pos: Pos,
        /// Where the body faces.
        pub turn: u16,
        /// Millimetres per second, to the east and to the north.
        pub going: (i16, i16),
        /// Where the blade points as seen from the body, in 1/100 degree, `yaw` to the right, and how much that
        /// changes in a second.
        pub yaw: i16,
        pub pitch: i16,
        pub yaw_speed: i32,
        pub pitch_speed: i32,
        /// How much further out and higher the hands are, in millimetres.
        pub reach: i16,
        pub lift: i16,
        pub doing: Doing,
        /// The steps since that began.
        pub since: u16,
        /// From where on the clock a strike comes or a guard covers, in degrees: 0 above, 90 right, -90 left.
        pub side: i16,
    }
}

ff_base::wire_enum! {
    /// What somebody does with their blade.
    #[derive(Copy)]
    pub enum Doing {
        0 Nothing {},
        /// Draws back for a strike that comes after `steps` in all.
        1 WindsUp { stab: bool, steps: u8 },
        2 Strikes { stab: bool },
        /// Takes the blade back.
        3 Recovers {},
        /// Beaten back or exhausted.
        4 Reels {},
        5 Guards {},
        6 StepsAside {},
        /// Lies on the ground.
        7 Lies {},
    }
}

impl ServerMessage {
    /// As many messages as the blades need, the own fighter only in the first. None if there is nothing to tell.
    pub fn fighters(
        step: u64,
        your_move: u32,
        mut you: Option<OwnFighter>,
        list: Vec<Blade>,
    ) -> impl Iterator<Item = Self> {
        let mut pieces = split(list, MOST_BLADES, LARGEST_LOSSY - OWN_BYTES);
        if pieces.is_empty() && you.is_some() {
            pieces.push(Vec::new());
        }
        pieces.into_iter().map(move |list| Self::Fighters { step, your_move, you: you.take(), list })
    }
}

pub(crate) fn fits(list: &[Blade]) -> bool {
    list.len() <= MOST_BLADES
}
