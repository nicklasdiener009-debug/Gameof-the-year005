//! Why something stands still, followed along belts, pipes and shafts to where the trouble
//! begins: a row of benches waits for planks, because the saw has no force, because the engine
//! has no coal.

use crate::{Client, MachineState, Shape};
use ff_api::{BuildKind, EntityId};
use ff_content::{ItemId, Machine, MachineKind, TransportKind};
use ff_factory::MachineLook;
use std::collections::{BTreeMap, BTreeSet, VecDeque};

/// So many things are looked at to find one maker or taker, and so many steps are followed.
const MOST_SEEN: usize = 400;
const MOST_STEPS: usize = 12;

/// Something that stands still, and why.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Stands {
    pub entity: EntityId,
    pub state: MachineState,
    /// What it waits for or has no room for.
    pub about: Option<ItemId>,
}

/// What is true of the last thing of the chain, besides its state.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Beginning {
    /// Its own state says all.
    Itself,
    /// No belt or pipe comes from anything that makes or holds what it waits for.
    NobodyBrings,
    /// This runs, and makes what is waited for, but not enough or not here yet.
    TooLittle(EntityId),
    /// No belt or pipe leads to anything that uses what it is full of.
    NobodyTakes,
    /// This runs, and uses it, but not as fast as it comes.
    TakesTooLittle(EntityId),
    /// This chest or tank is full and nothing leads away from it.
    FullStore(EntityId),
    /// This lies at the end of its belt, and it has no use for it.
    WrongGoods(ItemId),
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Why {
    /// From the thing that was asked about to where the trouble begins.
    pub chain: Vec<Stands>,
    pub beginning: Beginning,
}

/// What was found out already. Keep one for many questions about the same moment.
#[derive(Default)]
pub struct Traces {
    done: BTreeMap<EntityId, Why>,
}

/// Which way along the lines.
#[derive(Clone, Copy, PartialEq, Eq)]
enum Way {
    Makers,
    Takers,
    /// Along shafts, both ways.
    Engines,
}

enum Found {
    Next(Stands),
    End(Beginning),
}

fn stopped(state: MachineState) -> bool {
    !matches!(state, MachineState::Rests | MachineState::Runs | MachineState::Slowed)
}

/// Whether any of these lies in it.
fn holds(look: &MachineLook, items: &[ItemId]) -> bool {
    let mut found = false;
    look.inside(|item, amount| found |= amount > 0 && items.contains(&item));
    found
}

impl Client {
    /// What a machine does, without all that [`Self::machine`] tells besides.
    fn glimpse(&self, entity: EntityId) -> Option<MachineLook<'_>> {
        self.factory(entity)?.0.glimpse(&self.view.content, entity)
    }

    /// Why this stands still. `None` when it doesn't, or can't be seen.
    pub fn why(&self, entity: EntityId, known: &mut Traces) -> Option<Why> {
        let mut chain = vec![self.stands(entity)?];
        let beginning = loop {
            let last = &chain[chain.len() - 1];
            if let Some(more) = known.done.get(&last.entity) {
                // A circle that leads back to where we are would never end.
                if more.chain.iter().skip(1).all(|m| chain.iter().all(|c| c.entity != m.entity)) {
                    let more = more.clone();
                    chain.extend(more.chain.into_iter().skip(1));
                    break more.beginning;
                }
            }
            let next = match last.state {
                MachineState::WaitsForInput | MachineState::NoFuel => {
                    if let Some(item) = self.wrong_goods(last.entity) {
                        break Beginning::WrongGoods(item);
                    }
                    self.search(last.entity, Way::Makers, &self.wanted(last))
                }
                MachineState::OutputFull => self.search(last.entity, Way::Takers, last.about.as_slice()),
                MachineState::NoPower => self.search(last.entity, Way::Engines, &[]),
                _ => Found::End(Beginning::Itself),
            };
            match next {
                Found::End(why) => break why,
                Found::Next(next) => {
                    if chain.len() >= MOST_STEPS || chain.iter().any(|c| c.entity == next.entity) {
                        break Beginning::Itself;
                    }
                    chain.push(next);
                }
            }
        };
        for i in 0..chain.len() {
            let rest = || Why { chain: chain[i..].to_vec(), beginning };
            known.done.entry(chain[i].entity).or_insert_with(rest);
        }
        Some(Why { chain, beginning })
    }

    fn stands(&self, entity: EntityId) -> Option<Stands> {
        let view = self.glimpse(entity).filter(|v| stopped(v.state))?;
        Some(Stands { entity, state: view.state, about: view.about })
    }

    fn kind_of(&self, entity: EntityId) -> Option<&Machine> {
        match self.building().get(entity)?.shape {
            Shape::Block { kind: BuildKind::Machine { id }, .. } => self.content().machine(id),
            _ => None,
        }
    }

    /// What would help something that waits: the item it names, or any fuel.
    fn wanted(&self, s: &Stands) -> Vec<ItemId> {
        if let Some(item) = s.about {
            return vec![item];
        }
        let Some(machine) = self.kind_of(s.entity) else { return vec![] };
        let has = |item: ItemId| self.glimpse(s.entity).is_some_and(|look| holds(&look, &[item]));
        // With fuel inside it is the second supply that is missing, such as water.
        if machine.fuels.iter().any(|f| has(f.item)) {
            machine.needs.iter().map(|n| n.0).filter(|i| !has(*i)).collect()
        } else {
            machine.fuels.iter().map(|f| f.item).collect()
        }
    }

    /// What lies at the end of a belt to this machine and will never go in.
    fn wrong_goods(&self, entity: EntityId) -> Option<ItemId> {
        let (machine, recipe) = (self.kind_of(entity)?, self.glimpse(entity)?.recipe);
        let (factory, _) = self.factory(entity)?;
        let lines = self.building().removal(entity).into_iter().skip(1);
        let mut arrived = lines.filter_map(|line| {
            let to_here = matches!(&self.building().get(line)?.shape, Shape::Line { to, .. } if to.entity == entity);
            let belt = factory.belt_view(line).filter(|_| to_here)?;
            belt.items.first().filter(|(_, now, _)| *now >= belt.travel).map(|i| i.0)
        });
        arrived.find(|item| !self.uses(machine, recipe, &[*item]))
    }

    /// The nearest thing along the lines that explains it. One that runs counts before one that
    /// stands: then goods do come, or are taken away.
    fn search(&self, from: EntityId, way: Way, items: &[ItemId]) -> Found {
        if way == Way::Makers && items.is_empty() {
            return Found::End(Beginning::Itself);
        }
        let mut seen = BTreeSet::from([from]);
        let mut open = VecDeque::from([from]);
        let mut standing = None;
        let mut full = None;
        while let Some(at) = open.pop_front() {
            for (next, solid) in self.beside(at, way) {
                if seen.len() >= MOST_SEEN || !seen.insert(next) {
                    continue;
                }
                let Some(view) = self.glimpse(next) else { continue };
                let Some(machine) = self.kind_of(next) else {
                    // A clutch that is open lets no force through, a pump that stands no liquid, and
                    // what no exit of a sorter is for holds up all that comes behind it.
                    let blocks = match view.state {
                        MachineState::SwitchedOff | MachineState::NoExit => true,
                        state => way == Way::Makers && !solid && stopped(state),
                    };
                    if blocks {
                        let new = Stands { entity: next, state: view.state, about: view.about };
                        standing.get_or_insert(new);
                    } else {
                        open.push_back(next);
                    }
                    continue;
                };
                let stands = || Stands { entity: next, state: view.state, about: view.about };
                match way {
                    Way::Engines => {
                        if machine.kind == MachineKind::Generator {
                            // One that runs or rests can't be why there is no force at all.
                            if stopped(view.state) {
                                standing.get_or_insert_with(stands);
                            }
                        }
                        open.push_back(next);
                    }
                    Way::Makers => {
                        if machine.kind == MachineKind::Storage {
                            if holds(&view, items) {
                                return Found::End(Beginning::TooLittle(next));
                            }
                            open.push_back(next);
                        } else if self.makes(machine, view.recipe, items) {
                            if !stopped(view.state) {
                                return Found::End(Beginning::TooLittle(next));
                            }
                            standing.get_or_insert_with(stands);
                        }
                    }
                    Way::Takers => {
                        if machine.kind == MachineKind::Storage {
                            full = full.or(self.beside(next, way).is_empty().then_some(next));
                            open.push_back(next);
                        } else if self.uses(machine, view.recipe, items) {
                            if !stopped(view.state) {
                                return Found::End(Beginning::TakesTooLittle(next));
                            }
                            standing.get_or_insert_with(stands);
                        }
                    }
                }
            }
        }
        match (standing, full, way) {
            (Some(next), ..) => Found::Next(next),
            (None, Some(store), _) => Found::End(Beginning::FullStore(store)),
            (None, None, Way::Makers) => Found::End(Beginning::NobodyBrings),
            (None, None, Way::Takers) => Found::End(Beginning::NobodyTakes),
            (None, None, Way::Engines) => Found::End(Beginning::Itself),
        }
    }

    /// What hangs on the other ends of the lines that go this way, and whether solid goods run there.
    fn beside(&self, entity: EntityId, way: Way) -> Vec<(EntityId, bool)> {
        let lines = self.building().removal(entity).into_iter().skip(1);
        let other = |line: EntityId| {
            let Shape::Line { kind, from, to, .. } = &self.building().get(line)?.shape else { return None };
            let kind = self.content().transport(*kind)?.kind;
            let (here, there) = if from.entity == entity { (from, to) } else { (to, from) };
            let goes = match (kind, way) {
                (TransportKind::Shaft, Way::Engines) => true,
                (TransportKind::Pipe, Way::Makers | Way::Takers) => true,
                (TransportKind::Belt | TransportKind::Lift, Way::Makers) => here == to,
                (TransportKind::Belt | TransportKind::Lift, Way::Takers) => here == from,
                _ => false,
            };
            goes.then_some((there.entity, kind != TransportKind::Pipe))
        };
        lines.filter_map(other).collect()
    }

    fn makes(&self, machine: &Machine, recipe: Option<ff_content::RecipeId>, items: &[ItemId]) -> bool {
        let content = self.content();
        let made = recipe.and_then(|r| content.recipe(r)).map_or(&[][..], |r| &r.outputs);
        let digs = |r: &ff_content::ResourceId| content.resource(*r).is_some_and(|r| items.contains(&r.item));
        // A machine without a recipe may be meant for it, but nobody knows.
        made.iter().any(|(item, _)| items.contains(item)) || machine.extracts.iter().any(digs)
    }

    fn uses(&self, machine: &Machine, recipe: Option<ff_content::RecipeId>, items: &[ItemId]) -> bool {
        let used = recipe.and_then(|r| self.content().recipe(r)).map_or(&[][..], |r| &r.inputs);
        let more = machine.needs.iter().map(|n| n.0).chain(machine.fuels.iter().map(|f| f.item));
        used.iter().map(|i| i.0).chain(more).any(|item| items.contains(&item))
    }
}
