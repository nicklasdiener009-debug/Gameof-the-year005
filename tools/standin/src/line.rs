//! The first line in the yard: ore out of the ground, bars, straps, into a chest.
//!
//! The machines stand side by side, so that one shaft from the water wheel drives them all.
//! Belts run from each exit round to the next entrance.

use crate::land::MIDDLE;
use crate::Local;
use ff_api::{BuildKind, EntityId, PlayerCommand, PortRef, Refusal};
use ff_base::Pos;
use ff_content::{Flow, PortKind};

/// Millimetres north of the middle of the yard.
const ROW: i32 = -32_000;
const MINE: i32 = 7400;
const HEARTH: i32 = 16_900;
const BENCH: i32 = 25_400;
const WHEEL: i32 = 31_400;

impl Local {
    /// Builds it, free and at once. Changes nothing when a part of it doesn't fit.
    pub fn first_line(&mut self) -> Result<(), String> {
        let before = (self.built.clone(), self.bag.clone(), self.next, self.notes.clone());
        self.far_hands = true;
        let done = self.lay_out();
        self.far_hands = false;
        if done.is_err() {
            (self.built, self.bag, self.next, self.notes) = before;
        } else {
            self.bag = before.1;
        }
        done
    }

    fn lay_out(&mut self) -> Result<(), String> {
        let mine = self.stand("mine_head_1", MINE, ROW)?;
        let hearth = self.stand("hearth", HEARTH, ROW)?;
        let bench = self.stand("shaping_bench", BENCH, ROW)?;
        let chest = self.stand("chest", BENCH, ROW + 9000)?;
        let wheel = self.stand("water_wheel", WHEEL, ROW)?;
        self.belt(mine, hearth, &[(MINE, 6000), (12_400, 6000), (12_400, -5500), (HEARTH, -5500)])?;
        self.belt(hearth, bench, &[(HEARTH, 5000), (21_400, 5000), (21_400, -6000), (BENCH, -6000)])?;
        self.belt(bench, chest, &[])?;
        self.shaft(bench, wheel)?;
        self.shaft(hearth, bench)?;
        self.shaft(mine, hearth)
    }

    fn stand(&mut self, id: &str, x: i32, z: i32) -> Result<EntityId, String> {
        let kind = BuildKind::Machine { id: self.content.find_machine(id).ok_or(format!("no {id}"))? };
        self.build(
            id,
            PlayerCommand::Place { kind, pos: MIDDLE.plus(Pos::new(x, 0, z)), turn: ff_api::QuarterTurn::default() },
        )
    }

    fn belt(&mut self, from: EntityId, to: EntityId, via: &[(i32, i32)]) -> Result<(), String> {
        let via = via.iter().map(|(x, z)| MIDDLE.plus(Pos::new(*x, 1000, ROW + z))).collect();
        let (from, to) = (self.opening(from, Flow::Out)?, self.opening(to, Flow::In)?);
        self.line("belt_1", from, to, via)
    }

    /// From the east side of the western machine to the west side of the eastern one.
    fn shaft(&mut self, west: EntityId, east: EntityId) -> Result<(), String> {
        let (a, b) = (self.side(west, 1)?, self.side(east, -1)?);
        self.line("shaft_1", a, b, vec![])
    }

    fn line(&mut self, id: &str, from: PortRef, to: PortRef, via: Vec<Pos>) -> Result<(), String> {
        let kind = self.content.find_transport(id).ok_or(format!("no {id}"))?;
        self.build(id, PlayerCommand::PlaceLine { kind, from, to, via }).map(|_| ())
    }

    fn build(&mut self, what: &str, command: PlayerCommand) -> Result<EntityId, String> {
        self.run(command).map_err(|why: Refusal| format!("{what}: {why:?}"))?;
        Ok(EntityId(self.next - 1))
    }

    fn opening(&self, entity: EntityId, flow: Flow) -> Result<PortRef, String> {
        self.find(entity, |p| p.kind == PortKind::Belt && p.flow == flow)
    }

    fn side(&self, entity: EntityId, way: i32) -> Result<PortRef, String> {
        self.find(entity, |p| p.kind == PortKind::Shaft && p.out.x.signum() == way)
    }

    fn find(&self, entity: EntityId, fits: impl Fn(&ff_content::Port) -> bool) -> Result<PortRef, String> {
        let ports = self.ports_of(entity);
        let port = ports.iter().position(fits).ok_or("an opening is missing")?;
        Ok(PortRef { entity, port: port as u8 })
    }
}
