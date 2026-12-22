//! What the hands still have to do, piece by piece, and what they can take back.
//!
//! A row, a pasted section and an undone step are many wishes. They go out a few at a
//! time, each checked by the server like any other: a wall waits for the floor under it, a
//! belt for its machines, and everything for the player to be near enough and to have the
//! materials. Nothing here can do more than a player who clicks fast.

use crate::view::{Note, View};
use ff_api::{BuildKind, EntityId, PlayerCommand, PortRef, QuarterTurn, Refusal};
use ff_base::Pos;
use ff_content::{Amounts, RecipeId};
use ff_hands::{End, Part, Run, Section, What};
use std::collections::{BTreeMap, BTreeSet};

/// Wishes a second, how many may go at once, and how many may be without an answer. The
/// server carries out 40 a second.
const A_SECOND: f64 = 35.0;
const AT_ONCE: f64 = 40.0;
const OPEN: usize = 40;
/// How many steps can be taken back.
const STEPS: usize = 100;
/// What has to wait is looked at again after so many seconds.
const AGAIN: f64 = 0.25;
/// Something in the way may go away, a body for example. After so many seconds it won't.
const BLOCKED: f64 = 10.0;
/// So often the server may say no to one piece.
const TRIES: u8 = 4;
/// What was built shows with the answer or a moment later.
const SHOWS_WITHIN: f64 = 5.0;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum How {
    New,
    Undo,
    Redo,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Do {
    Part(usize),
    Run(usize),
    Recipe(usize),
    Take(EntityId),
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum State {
    /// Until it can be asked for, not before so many seconds have passed.
    Waits(f64),
    Asked(u32),
    /// The server did it, or may have. It has to show within this time.
    Shows {
        left: f64,
        sure: bool,
    },
    Done(EntityId),
    Failed,
}

impl State {
    fn over(self) -> bool {
        matches!(self, State::Done(_) | State::Failed)
    }
}

struct Task {
    what: Do,
    state: State,
    tries: u8,
    blocked: f64,
    why: Option<Refusal>,
}

/// One click, or one step back.
struct Job {
    how: How,
    /// What is built, or what was there before it is taken away.
    section: Section,
    tasks: Vec<Task>,
    /// Asks for nothing more.
    stops: bool,
}

/// Something done, as it is taken back.
enum Step {
    Built(BTreeSet<EntityId>),
    Took(Section),
}

/// What the work needs from the game besides what is in view.
pub trait Game {
    /// Sends a wish and gives its number.
    fn send(&mut self, view: &mut View, command: PlayerCommand) -> u32;
    /// What a machine makes, as far as that is known.
    fn recipe(&self, view: &View, machine: EntityId) -> Option<RecipeId>;
}

#[derive(Default)]
pub struct Work {
    jobs: Vec<Job>,
    past: Vec<Step>,
    future: Vec<Step>,
    /// Steps back (or on again, when true) that wait for the one before them.
    wanted: Vec<bool>,
    allowance: f64,
}

/// What is still to come.
#[derive(Clone, PartialEq, Debug, Default)]
pub struct Left {
    /// To be drawn as ghosts. The numbers in the runs mean nothing here.
    pub parts: Vec<Part>,
    pub runs: Vec<Run>,
    /// What is still to be taken away.
    pub going: Vec<EntityId>,
    /// What most of it waits for.
    pub why: Option<Refusal>,
}

impl Work {
    pub fn idle(&self) -> bool {
        self.jobs.is_empty() && self.wanted.is_empty()
    }

    /// Builds all of this, the lowest and nearest first.
    pub fn build(&mut self, view: &View, section: &Section) {
        self.future.clear();
        self.start_building(view, section.clone(), How::New);
    }

    fn start_building(&mut self, view: &View, section: Section, how: How) {
        let me = view.walker.pos;
        let mut parts: Vec<usize> = (0..section.parts.len()).collect();
        parts.sort_by_key(|i| (section.parts[*i].pos.y, section.parts[*i].pos.distance(me), *i));
        let recipes = parts.iter().copied().filter(|i| section.parts[*i].recipe.is_some()).map(Do::Recipe);
        let runs = (0..section.runs.len()).map(Do::Run);
        let tasks = parts.iter().copied().map(Do::Part).chain(recipes).chain(runs).map(Task::new).collect();
        self.jobs.push(Job { how, section, tasks, stops: false });
    }

    /// Takes all of these away, and the lines that hang on them.
    pub fn take(&mut self, view: &View, game: &dyn Game, entities: &[EntityId]) {
        self.future.clear();
        self.start_taking(view, game, entities, How::New);
    }

    fn start_taking(&mut self, view: &View, game: &dyn Game, entities: &[EntityId], how: How) {
        let all: BTreeSet<EntityId> = entities.iter().flat_map(|e| view.building.removal(*e)).collect();
        let recipe = |e| game.recipe(view, e);
        let section = Section::of(&view.hands.scene, &all, &recipe).unwrap_or_default();
        // Lines first: they would go with their machine, and then be missing. What stands
        // on something else goes before it.
        let mut order: Vec<EntityId> = entities.iter().copied().filter(|e| view.building.get(*e).is_some()).collect();
        let height = |e: &EntityId| match view.hands.scene.get(*e).map(|t| &t.what) {
            Some(What::Block { pos, .. }) => pos.y,
            _ => i32::MAX,
        };
        order.sort_by_key(|e| std::cmp::Reverse(height(e)));
        let tasks = order.into_iter().map(|e| Task::new(Do::Take(e))).collect();
        self.jobs.push(Job { how, section, tasks, stops: false });
    }

    /// Takes the last step back, or does it again. False when there is none.
    pub fn back(&mut self, again: bool) -> bool {
        // What is still being built is the last step: it ends here, and then goes back.
        let how = if again { How::Undo } else { How::New };
        let open = self.jobs.iter_mut().rev().find(|j| !j.stops && (!again && j.how != How::Undo || j.how == how));
        let found = open.map(|j| j.stops = true).is_some();
        // One that can't go on must not hold up the next one.
        for job in self.jobs.iter_mut().filter(|j| j.how != How::New && j.waits()) {
            job.stops = true;
        }
        let steps = if again { &self.future } else { &self.past };
        let waiting = self.wanted.iter().filter(|w| **w == again).count();
        let any = found || !self.jobs.is_empty() || steps.len() > waiting;
        if any && self.wanted.len() < STEPS {
            self.wanted.push(again);
        }
        any
    }

    /// Leaves everything as it is now. False when there was nothing left to do.
    pub fn stop(&mut self) -> bool {
        self.wanted.clear();
        let any = self.jobs.iter().any(|j| !j.stops);
        self.jobs.iter_mut().for_each(|j| j.stops = true);
        any
    }

    /// What the server said to a wish.
    pub fn hear(&mut self, note: &Note) {
        let (Note::Done { number } | Note::Refused { number, .. } | Note::NotKnown { number }) = note else { return };
        let mut tasks = self.jobs.iter_mut().flat_map(|j| &mut j.tasks);
        let Some(task) = tasks.find(|t| t.state == State::Asked(*number)) else { return };
        match note {
            Note::Refused { why, .. } => {
                task.tries += 1;
                task.why = Some(why.clone());
                let again = f64::from(1u32 << task.tries.min(4)) / 4.0;
                task.state = if task.tries >= TRIES || !passes(why) { State::Failed } else { State::Waits(again) };
            }
            Note::Done { .. } => task.state = State::Shows { left: SHOWS_WITHIN, sure: true },
            _ => task.state = State::Shows { left: SHOWS_WITHIN / 3.0, sure: false },
        }
    }

    /// Goes on with everything, once a frame.
    pub fn go_on(&mut self, view: &mut View, seconds: f64, game: &mut dyn Game) {
        self.allowance = (self.allowance + seconds * A_SECOND).min(AT_ONCE);
        if self.idle() {
            return;
        }
        let names: Vec<_> = self.jobs.iter_mut().flat_map(|j| watch(view, &j.section, &mut j.tasks, seconds)).collect();
        names.into_iter().for_each(|(old, new)| self.rename(old, new));

        let (mut open, mut owed) = (0, BTreeMap::new());
        for task in self.jobs.iter().flat_map(|j| &j.tasks) {
            open += usize::from(matches!(task.state, State::Asked(_)));
        }
        for job in &self.jobs {
            for task in job.tasks.iter().filter(|t| matches!(t.state, State::Asked(_))) {
                job.price(view, task.what).iter().for_each(|(item, n)| *owed.entry(*item).or_insert(0u32) += n);
            }
        }
        // The newest first: what the player clicks now doesn't wait behind a large plan.
        for job in self.jobs.iter_mut().rev() {
            job.ask(view, seconds, &mut self.allowance, &mut open, &mut owed, game);
        }
        for i in (0..self.jobs.len()).rev() {
            if self.jobs[i].tasks.iter().all(|t| t.state.over()) {
                let job = self.jobs.remove(i);
                self.finish(view, job);
            }
        }
        let busy = self.jobs.iter().any(|j| j.stops || j.how != How::New);
        if !busy && !self.wanted.is_empty() {
            let again = self.wanted.remove(0);
            let step = if again { self.future.pop() } else { self.past.pop() };
            let how = if again { How::Redo } else { How::Undo };
            match step {
                Some(Step::Built(entities)) => {
                    self.start_taking(view, game, &entities.into_iter().collect::<Vec<_>>(), how);
                }
                Some(Step::Took(section)) => self.start_building(view, section, how),
                None => {}
            }
        }
    }

    fn finish(&mut self, view: &View, job: Job) {
        let takes = job.tasks.iter().any(|t| matches!(t.what, Do::Take(_)));
        let step = if takes {
            let stands = |e: EntityId| view.building.get(e).is_some();
            let Some(gone) = job.section.without(&stands) else { return };
            Step::Took(gone)
        } else {
            let made = job.tasks.iter().filter(|t| !matches!(t.what, Do::Recipe(_)));
            let made: BTreeSet<EntityId> = made.filter_map(|t| t.entity()).collect();
            if made.is_empty() {
                return;
            }
            Step::Built(made)
        };
        let steps = if job.how == How::Undo { &mut self.future } else { &mut self.past };
        steps.push(step);
        if steps.len() > STEPS {
            steps.remove(0);
        }
    }

    /// Something that came back has a new name.
    fn rename(&mut self, old: EntityId, new: EntityId) {
        let change = |e: &mut EntityId| {
            if *e == old {
                *e = new;
            }
        };
        let in_section = |s: &mut Section| {
            s.parts.iter_mut().filter_map(|p| p.was.as_mut()).for_each(change);
            for run in &mut s.runs {
                run.was.iter_mut().for_each(change);
                for end in [&mut run.from, &mut run.to] {
                    if let End::Thing(port) = end {
                        change(&mut port.entity);
                    }
                }
            }
        };
        for step in self.past.iter_mut().chain(&mut self.future) {
            match step {
                Step::Built(entities) => {
                    if entities.remove(&old) {
                        entities.insert(new);
                    }
                }
                Step::Took(section) => in_section(section),
            }
        }
        for job in &mut self.jobs {
            in_section(&mut job.section);
        }
    }

    /// What there is still to do, to draw it.
    pub fn left(&self) -> Left {
        let mut left = Left::default();
        let mut reasons: Vec<(&Refusal, usize)> = vec![];
        for job in self.jobs.iter().filter(|j| !j.stops) {
            for task in job.tasks.iter().filter(|t| !t.state.over() && !matches!(t.state, State::Shows { .. })) {
                match task.what {
                    Do::Part(i) => left.parts.push(job.section.parts[i].clone()),
                    Do::Run(i) => left.runs.push(job.section.runs[i].clone()),
                    Do::Take(e) => left.going.push(e),
                    Do::Recipe(_) => continue,
                }
                if let Some(why) = &task.why {
                    match reasons.iter_mut().find(|(r, _)| *r == why) {
                        Some((_, n)) => *n += 1,
                        None => reasons.push((why, 1)),
                    }
                }
            }
        }
        left.why = reasons.into_iter().max_by_key(|(_, n)| *n).map(|(why, _)| why.clone());
        left
    }
}

/// Finds out what has come to stand, or is gone. Gives the old and new names of what is back.
fn watch(view: &View, section: &Section, tasks: &mut [Task], seconds: f64) -> Vec<(EntityId, EntityId)> {
    let mut names = vec![];
    for i in 0..tasks.len() {
        let State::Shows { left, sure } = tasks[i].state else { continue };
        let found = match tasks[i].what {
            Do::Part(n) => stands(view, &section.parts[n]),
            Do::Run(n) => {
                let run = &section.runs[n];
                ends(tasks, run).and_then(|(from, to)| lies(view, run, from, to))
            }
            Do::Recipe(n) => entity_of(tasks, n),
            Do::Take(e) => view.building.get(e).is_none().then_some(e),
        };
        tasks[i].state = match found {
            Some(entity) => {
                let was = match tasks[i].what {
                    Do::Part(n) => section.parts[n].was,
                    Do::Run(n) => section.runs[n].was,
                    _ => None,
                };
                names.extend(was.map(|w| (w, entity)));
                State::Done(entity)
            }
            None if left > seconds => State::Shows { left: left - seconds, sure },
            None if sure => State::Failed,
            // It never happened.
            None => State::Waits(0.0),
        };
    }
    names
}

impl Task {
    fn new(what: Do) -> Self {
        Self { what, state: State::Waits(0.0), tries: 0, blocked: 0.0, why: None }
    }

    fn entity(&self) -> Option<EntityId> {
        match self.state {
            State::Done(e) => Some(e),
            _ => None,
        }
    }
}

/// The part of this number, once it stands.
fn entity_of(tasks: &[Task], part: usize) -> Option<EntityId> {
    tasks.iter().find(|t| t.what == Do::Part(part)).and_then(Task::entity)
}

fn ends(tasks: &[Task], run: &Run) -> Option<(PortRef, PortRef)> {
    let end = |e: End| match e {
        End::Part(n, port) => entity_of(tasks, n).map(|entity| PortRef { entity, port }),
        End::Thing(port) => Some(port),
    };
    Some((end(run.from)?, end(run.to)?))
}

/// The own thing that is exactly this part.
fn stands(view: &View, part: &Part) -> Option<EntityId> {
    let around = ff_api::Box3 { low: part.pos, high: part.pos };
    let same = |e: &EntityId| {
        let what = view.hands.scene.get(*e).map(|t| &t.what);
        matches!(what, Some(What::Block { kind, pos, turn }) if (kind, pos, turn) == (&part.kind, &part.pos, &part.turn))
            && view.building.get(*e).is_some_and(|b| b.team == view.team)
    };
    view.hands.scene.near(&around).into_iter().find(same)
}

fn lies(view: &View, run: &Run, a: PortRef, b: PortRef) -> Option<EntityId> {
    let same = |e: &EntityId| {
        let what = view.hands.scene.get(*e).map(|t| &t.what);
        matches!(what, Some(What::Line { kind, from, to, .. }) if (kind, from, to) == (&run.kind, &a, &b))
    };
    view.building.removal(a.entity).into_iter().find(same)
}

/// Whether waiting can help.
fn passes(why: &Refusal) -> bool {
    use Refusal::{Blocked, Busy, NoRoom, NotEnoughItems, TooFar};
    matches!(why, Blocked {} | Busy {} | NoRoom {} | NotEnoughItems {} | TooFar {})
}

impl Job {
    /// Nothing is under way, but it isn't finished.
    fn waits(&self) -> bool {
        self.tasks.iter().all(|t| t.state.over() || matches!(t.state, State::Waits(_)))
    }

    fn price(&self, view: &View, what: Do) -> Amounts {
        match what {
            Do::Part(i) => view.block_price(&self.section.parts[i].kind).unwrap_or_default(),
            Do::Run(i) => view.line_price(self.section.runs[i].kind, &self.section.runs[i].points),
            _ => vec![],
        }
    }

    fn ask(
        &mut self,
        view: &mut View,
        seconds: f64,
        allowance: &mut f64,
        open: &mut usize,
        owed: &mut BTreeMap<ff_content::ItemId, u32>,
        game: &mut dyn Game,
    ) {
        for i in 0..self.tasks.len() {
            let State::Waits(left) = self.tasks[i].state else { continue };
            if self.stops {
                self.tasks[i].state = State::Failed;
                continue;
            }
            if left > seconds {
                self.tasks[i].state = State::Waits(left - seconds);
                continue;
            }
            if *allowance < 1.0 || *open >= OPEN {
                break;
            }
            let what = self.tasks[i].what;
            let command = match self.wish(what) {
                Ok(Some(command)) => command,
                // Something it hangs on isn't there yet.
                Ok(None) => continue,
                Err(()) => {
                    self.tasks[i].state = State::Failed;
                    continue;
                }
            };
            let price = self.price(view, what);
            let can = view.can(&command).and_then(|_| {
                let enough = |(item, n): &(_, u32)| view.count(*item) >= n + owed.get(item).copied().unwrap_or(0);
                price.iter().all(enough).then_some(()).ok_or(Refusal::NotEnoughItems {})
            });
            if let Err(why) = can {
                let holds =
                    matches!(why, Refusal::NotPossibleHere {} | Refusal::TooSteep {}) && self.comes_under(view, what);
                let task = &mut self.tasks[i];
                task.blocked += if why == (Refusal::Blocked {}) { AGAIN } else { 0.0 };
                task.state = if (holds || passes(&why)) && task.blocked <= BLOCKED {
                    State::Waits(AGAIN)
                } else {
                    State::Failed
                };
                task.why = (!holds).then_some(why);
                continue;
            }
            price.iter().for_each(|(item, n)| *owed.entry(*item).or_insert(0) += n);
            *allowance -= 1.0;
            *open += 1;
            self.tasks[i].why = None;
            self.tasks[i].state = State::Asked(game.send(view, command));
        }
    }

    /// `None` while something is missing that it hangs on, an error when that will never come.
    fn wish(&self, what: Do) -> Result<Option<PlayerCommand>, ()> {
        let failed = |n: usize| self.tasks.iter().any(|t| t.what == Do::Part(n) && t.state == State::Failed);
        Ok(match what {
            Do::Part(i) => {
                let p = &self.section.parts[i];
                Some(PlayerCommand::Place { kind: p.kind.clone(), pos: p.pos, turn: QuarterTurn::new(p.turn) })
            }
            Do::Run(i) => {
                let run = &self.section.runs[i];
                if [run.from, run.to].iter().any(|e| matches!(e, End::Part(n, _) if failed(*n))) {
                    return Err(());
                }
                ends(&self.tasks, run).map(|(from, to)| {
                    let via: Vec<Pos> = run.points[1..run.points.len() - 1].to_vec();
                    PlayerCommand::PlaceLine { kind: run.kind, from, to, via }
                })
            }
            Do::Recipe(i) if failed(i) => return Err(()),
            Do::Recipe(i) => {
                let recipe: Option<RecipeId> = self.section.parts[i].recipe;
                entity_of(&self.tasks, i).map(|entity| PlayerCommand::SetRecipe { entity, recipe })
            }
            Do::Take(entity) => Some(PlayerCommand::Remove { entity }),
        })
    }

    /// Whether something that is still to come will carry this part.
    fn comes_under(&self, view: &View, what: Do) -> bool {
        let Do::Part(me) = what else { return false };
        let comes = |t: &Task| matches!(t.what, Do::Part(n) if n != me && !t.state.over());
        let coming: Vec<usize> = self.tasks.iter().filter(|t| comes(t)).filter_map(|t| t.part()).collect();
        self.section.carried_by(&view.content, me, &coming)
    }
}

impl Task {
    fn part(&self) -> Option<usize> {
        match self.what {
            Do::Part(n) => Some(n),
            _ => None,
        }
    }
}

/// The wishes of one click as a section. `None` when they are something else: horses and
/// hand carts are nobody's step back.
pub fn section_of(view: &View, commands: &[PlayerCommand], recipe: Option<RecipeId>) -> Option<Section> {
    let mut new = Section::default();
    for command in commands {
        match command {
            PlayerCommand::Place { kind: BuildKind::Vehicle { .. }, .. } => return None,
            PlayerCommand::Place { kind, pos, turn } => {
                let recipe = recipe.filter(|_| matches!(kind, BuildKind::Machine { .. }));
                new.parts.push(Part { kind: kind.clone(), pos: *pos, turn: turn.get(), recipe, was: None });
            }
            PlayerCommand::PlaceLine { kind, from, to, via } => {
                let port = |end| view.building.port(&view.content, end).map(|p| p.pos);
                let points = std::iter::once(port(*from)?).chain(via.iter().copied()).chain([port(*to)?]).collect();
                let (from, to) = (End::Thing(*from), End::Thing(*to));
                new.runs.push(Run { kind: *kind, from, to, points, was: None });
            }
            _ => return None,
        }
    }
    (!new.is_empty()).then_some(new)
}
