//! See README.md. Whole numbers only, like the real thing.

mod body;
mod land;
mod plan;

pub use body::{Body, Input};
pub use ff_building::Shape;
pub use land::Land;

use ff_api::{Box3, EntityId, PlayerCommand, Refusal, TeamId};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_content::{Amounts, Content, ItemId};
use std::collections::BTreeMap;

include!(concat!(env!("OUT_DIR"), "/files.rs"));

#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Note {
    Built { entity: EntityId, shape: Shape },
    Gone { entity: EntityId },
    Refused { why: Refusal },
}

/// The content of the game, with floors and stairs added as long as it has none.
pub fn content() -> Result<Content, String> {
    let mut files: BTreeMap<String, Vec<u8>> = FILES.iter().map(|(n, b)| (n.to_string(), b.to_vec())).collect();
    let bare = Content::from_files(&files)?;
    if bare.find_structure("plank_floor").is_some() {
        return Ok(bare);
    }
    let extra = include_str!("../extra.json");
    // One list per kind: cut out by the names of the two lists.
    let (structures, unlocks) = extra.split_once("\"unlocks\":").ok_or("extra.json: no unlocks")?;
    let list = |s: &str| s[s.find('[').unwrap_or(0)..=s.rfind(']').unwrap_or(0)].as_bytes().to_vec();
    files.insert("structures/standin.json".into(), list(structures));
    files.insert("unlocks/standin.json".into(), list(unlocks));
    Content::from_files(&files)
}

pub struct Local {
    pub content: Content,
    pub land: Land,
    pub body: Body,
    /// Where the body was one step earlier, to draw in between.
    pub before: Pos,
    pub step: u64,
    pub bag: BTreeMap<ItemId, u32>,
    pub(crate) built: BTreeMap<EntityId, Shape>,
    next: u32,
    late_us: u64,
    input: Input,
    waiting: Vec<PlayerCommand>,
    notes: Vec<Note>,
}

impl Local {
    pub fn new(content: Content) -> Self {
        let land = Land;
        let body = Body::at(Pos::new(0, land.height(0, 0), 0));
        let mut bag = BTreeMap::new();
        for cost in content
            .machines
            .iter()
            .map(|m| &m.build_cost)
            .chain(content.transports.iter().map(|t| &t.build_cost))
            .chain(content.structures.iter().map(|s| &s.build_cost))
        {
            bag.extend(cost.iter().map(|(item, _)| (*item, 5000)));
        }
        Self {
            content,
            land,
            before: body.pos,
            body,
            step: 0,
            bag,
            built: BTreeMap::new(),
            next: 1,
            late_us: 0,
            input: Input::default(),
            waiting: vec![],
            notes: vec![],
        }
    }

    /// Queues a wish; it is carried out at the start of the next step.
    pub fn send(&mut self, command: PlayerCommand) {
        match command {
            PlayerCommand::Move { right, forward, turn, jump, sprint } => {
                // A short tap on jump must not get lost between two steps.
                let jump = jump || (self.input.jump && self.waiting.is_empty() && !self.input.seen);
                self.input = Input { right, forward, turn, jump, sprint, seen: false };
            }
            other => self.waiting.push(other),
        }
    }

    /// Lets time pass. Gives how far we are on the way to the next step, 0 to 999.
    pub fn update(&mut self, microseconds: u64) -> u32 {
        const STEP_US: u64 = 1_000_000;
        // After a long pause it does not try to catch up on everything.
        self.late_us = (self.late_us + microseconds * STEPS_PER_SECOND).min(STEP_US * 15);
        while self.late_us >= STEP_US {
            self.late_us -= STEP_US;
            self.advance();
        }
        (self.late_us * 1000 / STEP_US) as u32
    }

    pub fn advance(&mut self) {
        self.step += 1;
        for command in std::mem::take(&mut self.waiting) {
            if let Err(why) = self.run(command) {
                self.notes.push(Note::Refused { why });
            }
        }
        self.before = self.body.pos;
        let mut body = self.body.clone();
        body.step(&self.input, &self.land, &*self);
        self.body = body;
        self.input.seen = true;
        self.input.jump = false;
    }

    /// What happened since the last call.
    pub fn notes(&mut self) -> Vec<Note> {
        std::mem::take(&mut self.notes)
    }

    /// Would this succeed right now, and what would it cost?
    pub fn can(&self, command: &PlayerCommand) -> Result<Amounts, Refusal> {
        let cost = match command {
            PlayerCommand::Remove { entity } => {
                let shape = self.built.get(entity).ok_or(Refusal::NoSuchThing {})?;
                self.reach(&plan::bounds(&self.content, shape))?;
                return Ok(vec![]);
            }
            _ => self.plan(command)?.1,
        };
        let short = cost.iter().any(|(item, n)| self.bag.get(item).copied().unwrap_or(0) < *n);
        if short {
            Err(Refusal::NotEnoughItems {})
        } else {
            Ok(cost)
        }
    }

    fn run(&mut self, command: PlayerCommand) -> Result<(), Refusal> {
        let cost = self.can(&command)?;
        if let PlayerCommand::Remove { entity } = command {
            let mut gone = vec![entity];
            gone.extend(self.built.iter().filter_map(|(e, s)| match s {
                Shape::Line { from, to, .. } if from.entity == entity || to.entity == entity => Some(*e),
                _ => None,
            }));
            for entity in gone {
                if let Some(shape) = self.built.remove(&entity) {
                    for (item, n) in plan::cost(&self.content, &shape) {
                        *self.bag.entry(item).or_default() += n;
                    }
                    self.notes.push(Note::Gone { entity });
                }
            }
            return Ok(());
        }
        let (shape, _) = self.plan(&command)?;
        for (item, n) in cost {
            *self.bag.entry(item).or_default() -= n;
        }
        let entity = EntityId(self.next);
        self.next += 1;
        self.built.insert(entity, shape.clone());
        self.notes.push(Note::Built { entity, shape });
        Ok(())
    }

    fn reach(&self, b: &Box3) -> Result<(), Refusal> {
        let eye = self.body.pos.plus(Pos::new(0, 1600, 0));
        if b.distance(eye) > 14_000 {
            Err(Refusal::TooFar {})
        } else {
            Ok(())
        }
    }

    pub fn team(&self) -> TeamId {
        TeamId(1)
    }
}
