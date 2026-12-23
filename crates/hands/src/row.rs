//! One step of the factory planner as a section: machines side by side, what they need coming
//! along a bus south of them through splitters, what they make leaving north through mergers.
//! Pipes and shafts are laid by hand.

use crate::section::{End, Part, Run, Section, Setting, MOST_PIECES};
use ff_api::BuildKind;
use ff_base::Pos;
use ff_content::{Content, Flow, MachineId, Port, PortKind, RecipeId, TransportId};

/// Free belt between a machine and the junction at its port.
const GAP: i32 = 2000;
/// From one bus to the next one behind it.
const BUS: i32 = 3000;
/// Junctions of the same bus and machines stand at least this far apart.
const ROOM: i32 = 4000;

/// The three things a row is made of, besides the machines.
#[derive(Clone, Copy, Debug)]
pub struct Fittings {
    pub belt: TransportId,
    pub splitter: TransportId,
    pub merger: TransportId,
}

impl Section {
    /// `count` machines making `recipe`. `None` if the machine can't, or it is too much to hold.
    /// The first splitter of each bus and the last merger are left open for what comes and goes.
    pub fn row(content: &Content, recipe: RecipeId, machine: MachineId, count: usize, with: Fittings) -> Option<Self> {
        let (r, m) = (content.recipe(recipe)?, content.machine(machine)?);
        if count == 0 || !r.machines.contains(&machine) {
            return None;
        }
        let solid = |amounts: &[(ff_content::ItemId, u32)]| {
            amounts.iter().filter(|(i, _)| content.item(*i).is_some_and(|i| i.stack > 0)).count()
        };
        let ports = |flow: Flow| {
            let belts = move |(_, p): &(usize, &Port)| p.kind == PortKind::Belt && p.flow == flow;
            m.ports.iter().enumerate().filter(belts).collect::<Vec<_>>()
        };
        let (mut ins, mut outs) = (ports(Flow::In), ports(Flow::Out));
        ins.truncate(solid(&r.inputs));
        outs.truncate(solid(&r.outputs));
        if ins.len() < solid(&r.inputs) {
            return None;
        }
        // A junction only where there is something to share.
        let buses = if count > 1 { ins.len() + outs.len() } else { 0 };
        if count.checked_mul(1 + buses)? + count.saturating_mul(2 * (ins.len() + outs.len())) > MOST_PIECES {
            return None;
        }
        let spread = |ports: &[(usize, &Port)]| {
            let xs = ports.iter().map(|(_, p)| p.pos.x);
            xs.clone().max().unwrap_or(0) - xs.min().unwrap_or(0)
        };
        let pitch = (m.size.x + GAP).max(spread(&ins).max(spread(&outs)) + ROOM);
        let pitch = (pitch + 999) / 1000 * 1000;

        let junction = |id: TransportId| content.transport(id).map(|t| (t.size, t.ports.as_slice()));
        let mut new = Self::default();
        let part = |kind, pos, turn, recipe| {
            let set = Setting { recipe, ..Setting::default() };
            Part { kind, pos, turn, set, was: None }
        };
        for i in 0..count {
            let kind = BuildKind::Machine { id: machine };
            new.parts.push(part(kind, Pos::new(i as i32 * pitch, 0, 0), 0, Some(recipe)));
        }
        let at = |new: &Self, n: usize, ports: &[Port], port: usize| {
            let p = &new.parts[n];
            Some(p.pos.plus(ports.get(port)?.pos.quarter_turns(p.turn)))
        };
        // Splitters: in at the west, to the machine north, on to the east. Mergers: out to the
        // east, in from the west and from the machine south.
        for (buses, id, south) in [(&ins, with.splitter, true), (&outs, with.merger, false)] {
            let (size, their) = junction(id)?;
            for (k, (port, p)) in buses.iter().enumerate() {
                if count == 1 {
                    continue;
                }
                let off = m.size.z / 2 + size.z / 2 + GAP + k as i32 * BUS;
                let z = if south { -off } else { off };
                let first = new.parts.len();
                for i in 0..count {
                    let pos = Pos::new(i as i32 * pitch + p.pos.x, 0, z);
                    new.parts.push(part(BuildKind::Junction { id }, pos, 1, None));
                }
                for i in 0..count {
                    let n = first + i;
                    let (from, to) = if south { ((n, 1), (i, *port)) } else { ((i, *port), (n, 3)) };
                    let a = at(&new, from.0, if south { their } else { &m.ports }, from.1)?;
                    let b = at(&new, to.0, if south { &m.ports } else { their }, to.1)?;
                    new.runs.push(belt(with.belt, from, to, vec![a, b]));
                    if i + 1 < count {
                        let (from, to) = if south { ((n, 2), (n + 1, 0)) } else { ((n, 0), (n + 1, 2)) };
                        let (a, b) = (at(&new, from.0, their, from.1)?, at(&new, to.0, their, to.1)?);
                        new.runs.push(belt(with.belt, from, to, vec![a, b]));
                    }
                }
            }
        }
        new.loose(content)
    }
}

fn belt(kind: TransportId, from: (usize, usize), to: (usize, usize), points: Vec<Pos>) -> Run {
    let end = |(n, port): (usize, usize)| End::Part(n, port as u8);
    Run { kind, from: end(from), to: end(to), points, was: None }
}
