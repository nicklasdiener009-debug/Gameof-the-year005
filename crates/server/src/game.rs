//! What is saved: the world, and for each player who they are and which commands were
//! carried out. Both change only by logged entries, so a crash never takes one without
//! the other: a command that was carried out is known by its number ever after.

use ff_api::{Command, PlayerCommand, PlayerId, Refusal, ServerCommand, TeamId};
use ff_base::{hash32, wire_enum, wire_struct, Section, Wire};
use ff_content::Content;
use ff_protocol::{Answer, Answered, Token};
use ff_save::State;
use ff_terrain::Map;
use ff_world::World;
use std::collections::BTreeMap;
use std::sync::Arc;

/// Behind all sections of the world.
const PEOPLE: u32 = 100;
const VERSION: u16 = 1;
/// So many answers of each player are kept. A client never has more commands under way.
pub const KEPT_ANSWERS: usize = 128;

wire_enum! {
    /// One entry of the action log.
    pub enum Entry {
        1 Server { command: ServerCommand },
        /// The hash of the token is kept, never the token.
        2 Join { name: String, team: TeamId, token: [u8; 32] },
        3 Act { player: PlayerId, number: u32, command: PlayerCommand },
        /// Movement has no number and no answer.
        4 Move { player: PlayerId, command: PlayerCommand },
    }
}

wire_struct! {
    pub struct Person {
        pub player: PlayerId,
        pub token: [u8; 32],
        /// Number of the last command that was carried out or refused.
        pub done: u32,
        /// The last ones, oldest first.
        pub answers: Vec<Answered>,
    }
}

pub fn token_hash(token: &Token) -> [u8; 32] {
    hash32(token.0.as_bytes())
}

pub struct Game {
    pub world: World,
    /// By name: a name is used once in a world.
    people: BTreeMap<String, Person>,
}

impl Game {
    pub fn new(content: Arc<Content>, map: Arc<Map>, seed: u64) -> Result<Self, String> {
        Ok(Self { world: World::new(content, map, seed)?, people: BTreeMap::new() })
    }

    pub fn from_sections(content: Arc<Content>, map: Arc<Map>, mut sections: Vec<Section>) -> Result<Self, String> {
        let at = sections.iter().position(|s| s.id == PEOPLE).ok_or("the list of people is missing")?;
        let list = sections.remove(at);
        if list.version != VERSION {
            return Err(format!("the list of people has the unknown version {}", list.version));
        }
        let people = Wire::from_bytes(&list.bytes).map_err(|e| format!("people: {e}"))?;
        Ok(Self { world: World::from_sections(content, map, &sections)?, people })
    }

    /// Does this name belong to somebody with another token?
    pub fn is_somebody_else(&self, name: &str, token: &[u8; 32]) -> bool {
        self.people.get(name).is_some_and(|p| p.token != *token)
    }

    pub fn person(&self, name: &str) -> Option<&Person> {
        self.people.get(name)
    }

    fn of(&mut self, player: PlayerId) -> Option<&mut Person> {
        self.people.values_mut().find(|p| p.player == player)
    }

    /// The only way to change anything.
    pub fn carry_out(&mut self, entry: &Entry) -> Result<(), Refusal> {
        match entry {
            Entry::Server { command } => self.world.apply(&Command::Server { command: command.clone() }).map(|_| ()),
            Entry::Join { name, team, token } => {
                if self.is_somebody_else(name, token) {
                    return Err(Refusal::NotYours {});
                }
                // Whoever is known stays in their team, whatever they ask for.
                let known = self.people.get(name).and_then(|p| self.world.players().get(p.player));
                let join = ServerCommand::Join { name: name.clone(), team: known.map_or(*team, |p| p.team) };
                let player = self.world.apply(&Command::Server { command: join })?.ok_or(Refusal::Invalid {})?;
                let new = Person { player, token: *token, done: 0, answers: vec![] };
                self.people.entry(name.clone()).or_insert(new);
                Ok(())
            }
            Entry::Move { player, command } => self.act(*player, command),
            Entry::Act { player, number, command } => {
                let step = self.world.step();
                let result = self.act(*player, command);
                let answer = result.map_or_else(|why| Answer::Refused { why }, |()| Answer::Done {});
                if let Some(person) = self.of(*player) {
                    person.done = *number;
                    if person.answers.len() == KEPT_ANSWERS {
                        person.answers.remove(0);
                    }
                    person.answers.push(Answered { number: *number, step, answer });
                }
                Ok(())
            }
        }
    }

    fn act(&mut self, player: PlayerId, command: &PlayerCommand) -> Result<(), Refusal> {
        self.world.apply(&Command::Player { player, command: command.clone() }).map(|_| ())
    }
}

impl Person {
    /// The answer to a command that was carried out before.
    pub fn answer(&self, number: u32) -> Option<&Answered> {
        self.answers.iter().rfind(|a| a.number == number)
    }
}

impl State for Game {
    fn step(&self) -> u64 {
        self.world.step()
    }

    fn sections(&self) -> Vec<Section> {
        let mut all = self.world.sections();
        all.push(Section { id: PEOPLE, instance: 0, version: VERSION, bytes: self.people.to_bytes() });
        all
    }

    /// Bytes that can't be read change nothing. The next hash in the log then tells that
    /// the replay differs, and the server doesn't start.
    fn apply(&mut self, bytes: &[u8]) {
        if let Ok(entry) = Entry::from_bytes(bytes) {
            let _ = self.carry_out(&entry);
            self.forget_news();
        }
    }

    fn advance(&mut self) {
        self.world.advance();
        self.forget_news();
    }
}

impl Game {
    /// A replay has nobody to tell what happened.
    fn forget_news(&mut self) {
        self.world.take_events_with_audience();
        self.world.take_changes();
    }
}
