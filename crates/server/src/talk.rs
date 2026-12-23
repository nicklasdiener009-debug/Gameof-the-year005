//! Chat and pointing. Both only pass through the server, to the team of who sent them: they
//! are no part of the world, so they are in no log and no save.

use crate::game::Game;
use ff_api::PlayerId;
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_protocol::ServerMessage;

/// So many lines and places may come at once, then one a second.
const AT_ONCE: u64 = 5;
/// Nobody points at what is farther from them than this.
const FARTHEST_MM: u64 = 500_000;

#[derive(Default)]
pub struct Talk {
    /// The step up to which what was sent is paid for.
    paid_to: u64,
}

impl Talk {
    fn may(&mut self, now: u64) -> bool {
        let from = self.paid_to.max(now);
        if from >= now + AT_ONCE * STEPS_PER_SECOND {
            return false;
        }
        self.paid_to = from + STEPS_PER_SECOND;
        true
    }

    /// `None`: nothing to tell anybody.
    pub fn said(&mut self, game: &Game, player: PlayerId, name: &str, text: &str) -> Option<ServerMessage> {
        let text: String = text.chars().filter(|c| shows(*c)).collect();
        let text = text.trim();
        (!text.is_empty() && self.may(game.world.step())).then(|| ServerMessage::Said {
            player,
            name: name.into(),
            text: text.into(),
        })
    }

    pub fn pointed(&mut self, game: &Game, player: PlayerId, name: &str, pos: Pos) -> Option<ServerMessage> {
        let at = game.world.players().get(player)?.pos;
        (at.within(pos, FARTHEST_MM) && self.may(game.world.step())).then(|| ServerMessage::Pointed {
            player,
            name: name.into(),
            pos,
        })
    }
}

/// No line breaks, and no signs that turn the writing around or can't be seen.
fn shows(c: char) -> bool {
    !(c.is_control()
        || matches!(c, '\u{200b}'..='\u{200f}' | '\u{2028}'..='\u{202e}' | '\u{2060}'..='\u{206f}' | '\u{feff}'))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_few_lines_at_once_and_then_one_a_second() {
        let mut talk = Talk::default();
        assert_eq!((0..20).filter(|_| talk.may(1000)).count(), 5);
        assert!(talk.may(1000 + STEPS_PER_SECOND));
        assert!(!talk.may(1000 + STEPS_PER_SECOND));
    }
}
