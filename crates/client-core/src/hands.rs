//! What the player looks at, holds and would build with a click. `ff-hands` finds out what
//! is meant; whether it is allowed says the same code as for every other wish.

use crate::view::View;
use crate::Client;
use ff_api::{BuildKind, DepositId, PlayerCommand, Refusal};
use ff_base::Pos;
use ff_content::{Amounts, TransportId, TransportKind};
use ff_hands::{Choice, Ghost, Hit, Look, Proposal, Scene, Tool, REACH};
use std::collections::BTreeMap;

/// An ore place this close to what is looked at is meant, too.
const ORE_MM: u64 = 3000;
/// Farther out there is no land, and whole numbers would overflow.
const FARTHEST_MM: f64 = 100_000_000.0;

#[derive(Default)]
pub struct Hands {
    pub scene: Scene,
    pub tool: Tool,
    /// What the last look showed and a click will do.
    proposal: Option<Proposal>,
}

/// What a look shows.
#[derive(Clone, PartialEq, Debug, Default)]
pub struct Sight {
    pub hit: Option<Hit>,
    pub ore: Option<DepositId>,
    pub ghost: Option<Planned>,
}

/// What a click would do.
#[derive(Clone, PartialEq, Debug)]
pub struct Planned {
    pub ghost: Ghost,
    /// The click sends a wish. Otherwise it sets a point of a line.
    pub ready: bool,
    /// The line would run back over itself, and a click does nothing.
    pub turns_back: bool,
    pub allowed: Result<(), Refusal>,
    /// Also what can't be paid or isn't allowed has a price.
    pub cost: Amounts,
}

impl Client {
    /// Takes something in hand, or nothing. False, and nothing in hand, when a kind of
    /// transport can't be laid as a line, or doesn't exist.
    pub fn hold(&mut self, choice: Option<Choice>) -> bool {
        let content = &self.view.content;
        let exists = match &choice {
            None | Some(Choice::Remove) => true,
            Some(Choice::Block(BuildKind::Machine { id })) => content.machine(*id).is_some(),
            Some(Choice::Block(BuildKind::Structure { id })) => content.structure(*id).is_some(),
            Some(Choice::Block(BuildKind::Junction { id })) => {
                use TransportKind::{Gearbox, Merger, Sorter, Splitter};
                content.transport(*id).is_some_and(|t| matches!(t.kind, Splitter | Merger | Sorter | Gearbox))
            }
            Some(Choice::Line(id)) => {
                use TransportKind::{Belt, Lift, Pipe, Shaft};
                content.transport(*id).is_some_and(|t| matches!(t.kind, Belt | Lift | Pipe | Shaft))
            }
        };
        let hands = &mut self.view.hands;
        hands.proposal = None;
        hands.tool.choose(choice.filter(|_| exists));
        exists
    }

    /// The way to hold a transport: some stand on the ground, others run between openings.
    pub fn choice_of(&self, id: TransportId) -> Choice {
        use TransportKind::{Belt, Lift, Pipe, Shaft};
        match self.view.content.transport(id).map(|t| t.kind) {
            Some(Belt | Lift | Pipe | Shaft) => Choice::Line(id),
            _ => Choice::Block(BuildKind::Junction { id }),
        }
    }

    pub fn rotate(&mut self, quarters: i32) {
        self.view.hands.tool.rotate((quarters % 4) as i8);
    }

    /// Higher or lower by whole steps of the grid.
    pub fn raise(&mut self, steps: i32) {
        self.view.hands.tool.lift(steps.clamp(-1000, 1000));
    }

    pub fn fine_grid(&mut self, fine: bool) {
        self.view.hands.tool.set_fine(fine);
    }

    /// One step back: the last point of a line, its start, then what is in hand. Gives
    /// whether something is still in hand.
    pub fn back(&mut self) -> bool {
        let hands = &mut self.view.hands;
        hands.proposal = None;
        hands.tool.back();
        hands.tool.choice().is_some()
    }

    /// What is seen from `eye` (in millimetres) in a direction of any length, and what a
    /// click would do there.
    pub fn look(&mut self, eye: [f64; 3], direction: [f64; 3]) -> Sight {
        let view = &mut self.view;
        view.hands.proposal = None;
        let long = direction.iter().map(|d| d * d).sum::<f64>().sqrt();
        // Written so that it also refuses what is no number.
        if !(eye.iter().all(|v| v.abs() <= FARTHEST_MM) && long > 0.0 && long.is_finite()) {
            return Sight::default();
        }
        let way = direction.map(|d| d / long);
        let Hands { scene, tool, .. } = &view.hands;
        let hit = scene.aim(&*view.land, eye, way, REACH);
        let proposal = tool.propose(&view.content, &*view.land, scene, &Look { eye, way, hit });
        let ghost = proposal.as_ref().map(|p| planned(view, p));
        let ore = hit.filter(|h| h.entity.is_none()).and_then(|h| ore_at(view, h.point));
        view.hands.proposal = proposal;
        Sight { hit, ore, ghost }
    }

    /// Does what the last look showed. Gives the number of the first wish; those of a row
    /// follow it one by one. 0 when it only set a point or did nothing. Every click needs a look of its own.
    pub fn click(&mut self) -> u32 {
        let hands = &mut self.view.hands;
        let Some(proposal) = hands.proposal.take() else { return 0 };
        let commands = hands.tool.click(&proposal);
        let numbers: Vec<u32> = commands.into_iter().map(|c| self.send(c)).collect();
        numbers.first().copied().unwrap_or(0)
    }
}

fn planned(view: &View, p: &Proposal) -> Planned {
    let mut allowed = Ok(());
    let mut cost = BTreeMap::new();
    // Of a row the first reason counts, and the price is for all of it.
    for command in &p.commands {
        let (answer, price) = match (command, &p.ghost) {
            (PlayerCommand::Remove { .. }, _) => (view.can(command).map(|_| ()), vec![]),
            (_, Ghost::Line { kind, points, .. }) => {
                let (answer, price) = view.ask(command);
                (answer, price.unwrap_or_else(|| view.line_price(*kind, points)))
            }
            _ => {
                let (answer, price) = view.ask(command);
                (answer, price.unwrap_or_default())
            }
        };
        allowed = allowed.and(answer);
        price.into_iter().for_each(|(item, n)| {
            let sum: &mut u32 = cost.entry(item).or_default();
            *sum = sum.saturating_add(n);
        });
    }
    if let (true, Ghost::Line { kind, points, .. }) = (p.commands.is_empty(), &p.ghost) {
        cost.extend(view.line_price(*kind, points));
    }
    if allowed.is_ok() && p.commands.len() > 1 && cost.iter().any(|(item, n)| view.count(*item) < *n) {
        allowed = Err(Refusal::NotEnoughItems {});
    }
    let cost = cost.into_iter().collect();
    Planned { ghost: p.ghost.clone(), ready: !p.commands.is_empty(), turns_back: p.folded, allowed, cost }
}

fn ore_at(view: &View, point: [f64; 3]) -> Option<DepositId> {
    let at = Pos::new(point[0] as i32, point[1] as i32, point[2] as i32);
    let near = view.land.deposits().map(|(id, ore)| (at.distance(ore.pos), id));
    near.min().filter(|(far, _)| *far <= ORE_MM).map(|(_, id)| id)
}
