//! Placement, collision of buildings and walls. What walls eat is in the raids crate.
//!
//! Building happens in two halves: `plan_*` checks everything and says what it costs,
//! `commit` carries out a plan and can't fail. Between the two the world takes the
//! payment, so a wall is either paid and standing or neither.

use ff_api::{Box3, BuildKind, EntityId, Ground, PortRef, Refusal, SiteId, Solids, TeamId};
use ff_base::{Bad, Pos, Reader};
use ff_content::{Amounts, Content, Port, TransportId};

/// Something built, as others may see it.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Shape {
    Block {
        kind: BuildKind,
        pos: Pos,
        turn: u8,
    },
    /// Belt, lift or shaft: all its points, from the first port to the second.
    Line {
        kind: TransportId,
        from: PortRef,
        to: PortRef,
        points: Vec<Pos>,
    },
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Built {
    pub team: TeamId,
    pub site: SiteId,
    pub shape: Shape,
}

/// A checked wish. Valid only until the next change to the buildings.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Plan {
    pub cost: Amounts,
    pub built: Built,
    /// Length of a line in millimetres, 0 for blocks.
    pub length_mm: u32,
}

#[derive(Clone)]
pub struct Building {}

impl Building {
    pub fn new() -> Self {
        todo!()
    }

    /// `bodies` are the players, who must not be built in.
    pub fn plan_block(
        &self,
        _content: &Content,
        _ground: &dyn Ground,
        _bodies: &[Box3],
        _team: TeamId,
        _site: SiteId,
        _kind: &BuildKind,
        _pos: Pos,
        _turn: u8,
    ) -> Result<Plan, Refusal> {
        todo!()
    }

    /// Ports must fit the kind of line and each other; both ends in one site. Whether a
    /// port is still free is the factory's business.
    pub fn plan_line(
        &self,
        _content: &Content,
        _ground: &dyn Ground,
        _team: TeamId,
        _kind: TransportId,
        _from: PortRef,
        _to: PortRef,
        _via: &[Pos],
    ) -> Result<Plan, Refusal> {
        todo!()
    }

    pub fn commit(&mut self, _entity: EntityId, _plan: Plan) {
        todo!()
    }

    /// What goes when `entity` goes: itself first, then the lines that hang on it.
    pub fn removal(&self, _entity: EntityId) -> Vec<EntityId> {
        todo!()
    }

    /// Takes out one thing and says what it once cost.
    pub fn remove(&mut self, _content: &Content, _entity: EntityId) -> Option<Amounts> {
        todo!()
    }

    pub fn get(&self, _entity: EntityId) -> Option<&Built> {
        todo!()
    }

    pub fn all(&self) -> impl Iterator<Item = (EntityId, &Built)> {
        std::iter::empty()
    }

    /// A port with its place in the world and the direction it looks.
    pub fn port(&self, _content: &Content, _port: PortRef) -> Option<Port> {
        todo!()
    }

    /// From a place to the nearest part of something built, in millimetres.
    pub fn distance(&self, _content: &Content, _entity: EntityId, _from: Pos) -> Option<u64> {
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

impl Default for Building {
    fn default() -> Self {
        Self::new()
    }
}

impl Solids for Building {
    fn solids(&self, _area: &Box3, _each: &mut dyn FnMut(&Box3)) {
        todo!()
    }
}
