//! Movement, bags, interaction, riding.

use ff_api::{Box3, Ground, PlayerId, Refusal, Solids, Stack, TeamId};
use ff_base::{Bad, Pos, Reader};
use ff_content::{Amounts, Content, ItemId, RecipeId};

/// Slots with one kind of item each, up to its stack size.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Bag {}

impl Bag {
    pub fn new(_slots: u16) -> Self {
        todo!()
    }
    pub fn count(&self, _item: ItemId) -> u32 {
        todo!()
    }
    pub fn slots(&self) -> &[Option<Stack>] {
        todo!()
    }
    /// True when all of it fits at once.
    pub fn fits(&self, _content: &Content, _items: &[Stack]) -> bool {
        todo!()
    }
    /// Puts in all or nothing.
    pub fn add(&mut self, _content: &Content, _items: &[Stack]) -> Result<(), Refusal> {
        todo!()
    }
    /// Takes out all or nothing. An item may be named more than once.
    pub fn take(&mut self, _items: &Amounts) -> Result<(), Refusal> {
        todo!()
    }
}

/// What a player holds down. Stays until the next `Move`.
#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Input {
    pub right: i8,
    pub forward: i8,
    pub turn: u16,
    pub jump: bool,
    pub sprint: bool,
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Player {
    pub name: String,
    pub team: TeamId,
    /// The middle between the feet.
    pub pos: Pos,
    pub input: Input,
    /// False when the connection is gone. The body stays and stands still.
    pub here: bool,
    pub bag: Bag,
}

/// Something finished in this step.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Done {
    Mined { player: PlayerId, item: ItemId, amount: u32 },
    Crafted { player: PlayerId, item: ItemId, amount: u32 },
}

/// Size of a body: a square of 600 mm, 1800 mm high.
pub fn body(pos: Pos) -> Box3 {
    Box3::standing(pos, Pos::new(600, 1800, 600), 0)
}

#[derive(Clone)]
pub struct Players {}

impl Players {
    pub fn new() -> Self {
        todo!()
    }

    /// A new player, or the same one again when the name is known in this team.
    /// Refused while a player of that name is here, or when the team has 4 members.
    pub fn join(&mut self, _name: &str, _team: TeamId, _start: Pos) -> Result<PlayerId, Refusal> {
        todo!()
    }
    pub fn leave(&mut self, _player: PlayerId) -> Result<(), Refusal> {
        todo!()
    }
    pub fn get(&self, _player: PlayerId) -> Option<&Player> {
        todo!()
    }
    pub fn all(&self) -> impl Iterator<Item = (PlayerId, &Player)> {
        std::iter::empty()
    }
    pub fn bag_mut(&mut self, _player: PlayerId) -> Option<&mut Bag> {
        todo!()
    }
    pub fn set_input(&mut self, _player: PlayerId, _input: Input) -> Result<(), Refusal> {
        todo!()
    }

    /// Starts gathering by hand: 1 item a second (starting value) until the player walks
    /// or does something else. The world has checked the reach.
    pub fn mine(&mut self, _player: PlayerId, _item: ItemId) -> Result<(), Refusal> {
        todo!()
    }

    /// Queues a recipe to make by hand. Inputs leave the bag when each one starts;
    /// outputs come in when it ends, and wait if the bag is full.
    pub fn craft(
        &mut self,
        _content: &Content,
        _player: PlayerId,
        _recipe: RecipeId,
        _times: u16,
    ) -> Result<(), Refusal> {
        todo!()
    }

    /// One step (1/60 s): walking, falling, jumping, gathering, crafting.
    pub fn step(&mut self, _content: &Content, _ground: &dyn Ground, _solids: &dyn Solids) -> Vec<Done> {
        todo!()
    }

    pub fn write(&self, _out: &mut Vec<u8>) {
        todo!()
    }
    /// Bytes may come from a damaged file: they are checked and never cause a panic.
    pub fn read(_content: &Content, _r: &mut Reader) -> Result<Self, Bad> {
        todo!()
    }
}

impl Default for Players {
    fn default() -> Self {
        Self::new()
    }
}
