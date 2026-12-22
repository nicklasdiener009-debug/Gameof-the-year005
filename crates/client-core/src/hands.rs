//! What the player looks at, holds and would build with a click. `ff-hands` finds out what
//! is meant; whether it is allowed says the same code as for every other wish.

use crate::view::View;
use crate::Client;
use ff_api::{BuildKind, DepositId, PlayerCommand, Refusal};
use ff_base::Pos;
use ff_content::{Amounts, TransportId, TransportKind};
use ff_hands::{Choice, Eyes, Felt, Fingers, Ghost, Grip, Hit, Look, Proposal, Scene, Step, REACH};
use std::f64::consts::TAU;

/// An ore place this close to what is looked at is meant, too.
const ORE_MM: u64 = 3000;
/// Farther out there is no land, and whole numbers would overflow.
const FARTHEST_MM: f64 = 100_000_000.0;

#[derive(Default)]
pub struct Hands {
    pub scene: Scene,
    pub grip: Grip,
    pub eyes: Eyes,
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
                use TransportKind::{Gearbox, Merger, PipeCross, Sorter, Splitter};
                content
                    .transport(*id)
                    .is_some_and(|t| matches!(t.kind, Splitter | Merger | Sorter | Gearbox | PipeCross))
            }
            Some(Choice::Block(BuildKind::Vehicle { id })) => ff_animals::is_mount(content, *id),
            Some(Choice::Line(id)) => {
                use TransportKind::{Belt, Lift, Pipe, Shaft};
                content.transport(*id).is_some_and(|t| matches!(t.kind, Belt | Lift | Pipe | Shaft))
            }
        };
        let hands = &mut self.view.hands;
        hands.proposal = None;
        hands.grip.choose(choice.filter(|_| exists));
        exists
    }

    /// The way to hold a transport: some stand on the ground, others run between openings.
    pub fn choice_of(&self, id: TransportId) -> Choice {
        use TransportKind::{Belt, HandCart, Lift, Mount, Pipe, Shaft};
        match self.view.content.transport(id).map(|t| t.kind) {
            Some(Belt | Lift | Pipe | Shaft) => Choice::Line(id),
            Some(Mount | HandCart) => Choice::Block(BuildKind::Vehicle { id }),
            _ => Choice::Block(BuildKind::Junction { id }),
        }
    }

    pub fn rotate(&mut self, quarters: i32) {
        self.view.hands.grip.tool_mut().rotate((quarters % 4) as i8);
    }

    /// Higher or lower by whole steps of the grid.
    pub fn raise(&mut self, steps: i32) {
        self.view.hands.grip.tool_mut().lift(steps.clamp(-1000, 1000));
    }

    pub fn fine_grid(&mut self, fine: bool) {
        self.view.hands.grip.tool_mut().set_fine(fine);
    }

    /// One step back: the last point of a line, its start, then what is in hand. Gives
    /// whether something is still in hand.
    pub fn back(&mut self) -> bool {
        let hands = &mut self.view.hands;
        hands.proposal = None;
        hands.grip.tool_mut().back();
        hands.grip.choice().is_some()
    }

    /// What is seen from `eye` (in millimetres) in a direction of any length, and what a
    /// click would do there.
    pub fn look(&mut self, eye: [f64; 3], direction: [f64; 3]) -> Sight {
        let view = &mut self.view;
        view.hands.proposal = None;
        let Some(look) = aimed(view, eye, direction) else { return Sight::default() };
        let Hands { scene, grip, .. } = &view.hands;
        let proposal = grip.tool().propose(&view.content, &*view.land, scene, &look);
        let ghost = proposal.as_ref().map(|p| planned(view, p));
        view.hands.proposal = proposal;
        Sight { hit: look.hit, ore: look.hit.and_then(|h| ore_at(view, &h)), ghost }
    }

    /// One frame of building, instead of `rotate`, `raise`, `fine_grid`, `back`, `look` and
    /// `click`: the fingers do it all, and wishes are sent. `None` while a screen has the mouse.
    pub fn handle(
        &mut self,
        eye: [f64; 3],
        direction: [f64; 3],
        fingers: Option<Fingers>,
        seconds: f64,
    ) -> (Sight, Vec<Felt>) {
        let view = &mut self.view;
        view.hands.proposal = None;
        let look = aimed(view, eye, direction);
        let (Some(look), Some(fingers)) = (look, fingers) else {
            view.hands.grip.rest();
            return Default::default();
        };
        let mut grip = std::mem::take(&mut view.hands.grip);
        let turn = (look.way[0].atan2(look.way[2]) / TAU * 65536.0).round() as i32 as u16;
        let sight =
            ff_hands::Sight { content: &view.content, ground: &*view.land, scene: &view.hands.scene, look, turn };
        let mut plan = None;
        let seconds = if seconds.is_finite() { seconds.clamp(0.0, 1.0) } else { 0.0 };
        let shown = grip.step(&sight, fingers, seconds, &mut |p| {
            let new = planned(view, p);
            let why = new.allowed.clone().err();
            plan = Some(new);
            why
        });
        let ore = look.hit.and_then(|h| ore_at(view, &h));
        view.hands.grip = grip;
        for command in shown.commands {
            self.send(command);
        }
        // A door has no screen to open: the hand moves it.
        let mut felt = shown.felt;
        felt.retain(|f| match f {
            Felt::Uses(entity) if !self.view.building.is_door(*entity) => true,
            Felt::Uses(entity) => match self.view.building.shut(*entity) {
                Some(shut) => {
                    self.send(PlayerCommand::SetDoor { entity: *entity, shut: !shut });
                    false
                }
                None => true,
            },
            _ => true,
        });
        (Sight { hit: look.hit, ore, ghost: plan.filter(|_| shown.proposal.is_some()) }, felt)
    }

    /// Puts what is in hand already away, and takes everything else: for the number keys.
    pub fn swap(&mut self, choice: Choice) -> bool {
        let same = self.view.hands.grip.choice() == Some(&choice);
        self.hold((!same).then_some(choice))
    }

    pub fn grip(&self) -> &Grip {
        &self.view.hands.grip
    }

    /// Moves the head on, once a frame. `motion` from 0 to 1 is how much of its movement the
    /// player wants to see, `turn` where they look.
    pub fn eyes(&mut self, seconds: f64, motion: f64, turn: u16) -> &Eyes {
        let me = self.view.me();
        let speed = [me.speed.x, me.speed.y, me.speed.z].map(|v| f64::from(v) / 1000.0);
        let (sin, cos) = (f64::from(turn) / 65536.0 * TAU).sin_cos();
        let step =
            Step { feet: me.feet[1] / 1000.0, speed, on_ground: me.on_ground, aside: speed[0] * cos - speed[2] * sin };
        let eyes = &mut self.view.hands.eyes;
        eyes.motion = if motion.is_finite() { motion.clamp(0.0, 1.0) } else { 1.0 };
        eyes.follow(step, if seconds.is_finite() { seconds.clamp(0.0, 1.0) } else { 0.0 });
        eyes
    }

    /// Does what the last look showed. Gives the number of the first wish; those of a row
    /// follow it one by one. 0 when it only set a point or did nothing. Every click needs a look of its own.
    pub fn click(&mut self) -> u32 {
        let hands = &mut self.view.hands;
        let Some(proposal) = hands.proposal.take() else { return 0 };
        let commands = hands.grip.tool_mut().click(&proposal);
        let numbers: Vec<u32> = commands.into_iter().map(|c| self.send(c)).collect();
        numbers.first().copied().unwrap_or(0)
    }
}

/// Where a look ends, or `None` when it is no look at all.
fn aimed(view: &View, eye: [f64; 3], direction: [f64; 3]) -> Option<Look> {
    let long = direction.iter().map(|d| d * d).sum::<f64>().sqrt();
    // Written so that it also refuses what is no number.
    if !(eye.iter().all(|v| v.abs() <= FARTHEST_MM) && long > 0.0 && long.is_finite()) {
        return None;
    }
    let way = direction.map(|d| d / long);
    Some(Look { eye, way, hit: view.hands.scene.aim(&*view.land, eye, way, REACH) })
}

fn planned(view: &View, p: &Proposal) -> Planned {
    let mut allowed = Ok(());
    let mut cost: Amounts = vec![];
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
        for (item, n) in price {
            match cost.iter_mut().find(|(i, _)| *i == item) {
                Some((_, sum)) => *sum = sum.saturating_add(n),
                None => cost.push((item, n)),
            }
        }
    }
    if let (true, Ghost::Line { kind, points, .. }) = (p.commands.is_empty(), &p.ghost) {
        cost = view.line_price(*kind, points);
    }
    if allowed.is_ok() && p.commands.len() > 1 && cost.iter().any(|(item, n)| view.count(*item) < *n) {
        allowed = Err(Refusal::NotEnoughItems {});
    }
    Planned { ghost: p.ghost.clone(), ready: !p.commands.is_empty(), turns_back: p.folded, allowed, cost }
}

fn ore_at(view: &View, hit: &Hit) -> Option<DepositId> {
    if hit.entity.is_some() {
        return None;
    }
    let point = hit.point;
    let at = Pos::new(point[0] as i32, point[1] as i32, point[2] as i32);
    let near = view.land.deposits().map(|(id, ore)| (at.distance(ore.pos), id));
    near.min().filter(|(far, _)| *far <= ORE_MM).map(|(_, id)| id)
}
