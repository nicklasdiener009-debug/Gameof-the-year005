use crate::kinds::{messages, rising, split, HEAD};
use crate::{LARGEST_LOSSY, LONGEST_NAME_BYTES, MOST_POINTS};
use ff_api::{Axis, PlayerCommand, SiteId, TeamId};
use ff_base::{wire_struct, Bad, Reader, Wire};

/// Commands in one message.
pub const MOST_COMMANDS: usize = 64;
/// Movement inputs in one message: one lost packet does no harm.
pub const LAST_MOVES: usize = 6;
const LONGEST_TOKEN: usize = 512;

messages! {
    /// From client to server. Nothing in here is believed, it is only what somebody wants.
    pub enum ClientMessage {
        /// The first after the opening. The server decides whether name, team and token
        /// belong together.
        1 Hello { name: String, team: TeamId, token: Token } Reliable 1024;
        /// Wishes, each with its number. The numbers of a player rise by one, across all
        /// connections: the first new one comes after `Welcome::done`. Whoever comes back
        /// repeats everything that was not answered, with the same numbers. A number that
        /// was carried out before gets its old answer and is not carried out again.
        /// `PlayerCommand::Move` is refused here: it goes through `Moves`.
        2 Commands { list: Vec<(u32, PlayerCommand)> } Reliable 32 * 1024;
        /// The last few movement inputs, oldest first. See `MoveInbox`.
        3 Moves { list: Vec<Move> } Lossy 128;
        /// "My copy of this site differs."
        4 RequestSite { site: SiteId } Reliable 8;
        /// `id` comes back in the `Pong`.
        5 Ping { id: u64 } Lossy 16;
        /// I leave.
        6 Bye {} Reliable 1;
    }
}

wire_struct! {
    /// The movement input of one step.
    #[derive(Copy)]
    pub struct Move {
        /// Rises by one with each step, from 1 on each connection.
        pub number: u32,
        /// -127 to 127, relative to the view.
        pub right: i8,
        pub forward: i8,
        pub turn: u16,
        pub jump: bool,
        pub sprint: bool,
    }
}

impl Move {
    /// What the simulation gets.
    pub fn command(&self) -> PlayerCommand {
        let Self { right, forward, turn, jump, sprint, .. } = *self;
        PlayerCommand::Move { right: Axis::new(right), forward: Axis::new(forward), turn, jump, sprint }
    }
}

/// Proves who somebody is. Never shown in a log.
#[derive(Clone, PartialEq, Eq)]
pub struct Token(pub String);

impl std::fmt::Debug for Token {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Token(hidden)")
    }
}

impl Wire for Token {
    fn put(&self, out: &mut Vec<u8>) {
        self.0.put(out);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self(String::get(r)?))
    }
}

impl ClientMessage {
    /// As many messages as the commands need, in order.
    pub fn commands(list: Vec<(u32, PlayerCommand)>) -> impl Iterator<Item = Self> {
        split(list, MOST_COMMANDS, 32 * 1024 - HEAD).into_iter().map(|list| Self::Commands { list })
    }

    pub(crate) fn fits(&self) -> bool {
        match self {
            Self::Hello { name, token, .. } => name.len() <= LONGEST_NAME_BYTES && token.0.len() <= LONGEST_TOKEN,
            Self::Commands { list } => {
                list.len() <= MOST_COMMANDS
                    && rising(list.iter().map(|(number, _)| *number))
                    && list.iter().all(|(_, command)| match command {
                        PlayerCommand::Move { .. } => false,
                        // Its two ends come on top of `via`.
                        PlayerCommand::PlaceLine { via, .. } => via.len() + 2 <= MOST_POINTS,
                        _ => true,
                    })
            }
            Self::Moves { list } => {
                (1..=LAST_MOVES).contains(&list.len())
                    && rising(list.iter().map(|m| m.number))
                    && list.iter().all(|m| m.right > i8::MIN && m.forward > i8::MIN)
            }
            Self::RequestSite { .. } | Self::Ping { .. } | Self::Bye {} => true,
        }
    }
}

const _: () = assert!(128 <= LARGEST_LOSSY);
