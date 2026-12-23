use crate::section::{Section, Setting, MOST_PIECES};
use crate::{Choice, Ghost, Look, Proposal, Scene, Tool, What};
use ff_api::{EntityId, Ground, PlayerCommand, Refusal};
use ff_content::Content;
use std::sync::Arc;

/// Seconds that taking away takes.
const REMOVE_AFTER: f64 = 0.45;
/// Held longer than this, letting go of the key ends taking away; a short press keeps it on.
const SHORT: f64 = 0.25;
/// Seconds without a ghost after something was placed, so that one sees it land.
const CALM: f64 = 0.3;

/// The keys and buttons of building, as bits.
pub mod key {
    pub const PLACE: u32 = 1;
    pub const REMOVE: u32 = 1 << 1;
    /// With taking away: adds what is looked at to the things that go together. With a belt in hand:
    /// the whole line is laid anew. With a sample in hand: the whole row is set like it.
    pub const MANY: u32 = 1 << 2;
    /// Quarter turns, clockwise and back.
    pub const TURN: u32 = 1 << 3;
    pub const TURN_BACK: u32 = 1 << 4;
    /// Between the normal and the fine grid.
    pub const GRID: u32 = 1 << 5;
    /// One step back, at last with empty hands.
    pub const BACK: u32 = 1 << 6;
    /// Keeps the ghost where it is, or lets it go.
    pub const LOCK: u32 = 1 << 7;
    /// Takes the same as what is looked at, set the same way; a click on others of its kind sets
    /// them so, too. With taking away: only this kind goes.
    pub const SAME: u32 = 1 << 8;
    /// With empty hands: opens what is looked at.
    pub const USE: u32 = 1 << 9;
    pub const RIGHT: u32 = 1 << 10;
    pub const LEFT: u32 = 1 << 11;
    pub const AWAY: u32 = 1 << 12;
    pub const NEAR: u32 = 1 << 13;
    /// Chooses what to copy: a click takes one thing, a pull everything in an area. The
    /// copy is in hand when the button is let go; with `MANY` more can be added first.
    pub const COPY: u32 = 1 << 14;
    /// Takes back what was built or taken away last, and does it again.
    pub const UNDO: u32 = 1 << 15;
    pub const REDO: u32 = 1 << 16;
}

/// What the fingers do in one frame.
#[derive(Clone, Copy, Default, PartialEq, Eq, Debug)]
pub struct Fingers {
    /// The keys that are down, and those that went down since the last frame. A key can have
    /// gone down and up again in between.
    pub held: u32,
    pub pressed: u32,
    /// Notches up or down, because a wheel can turn several in one frame.
    pub raise: i32,
}

/// What everything is judged by in one frame.
pub struct Sight<'a> {
    pub content: &'a Content,
    pub ground: &'a dyn Ground,
    pub scene: &'a Scene,
    pub look: Look,
    /// The direction of the look, 1/65536 of a turn clockwise from north.
    pub turn: u16,
    /// What a machine makes, as far as that is known.
    pub setting: &'a dyn Fn(EntityId) -> Setting,
}

/// What happened in the hands, for sounds, movements and lines of text.
#[derive(Clone, PartialEq, Debug)]
pub enum Felt {
    /// Something else is in hand now, or nothing.
    Holds(Option<Choice>),
    Uses(EntityId),
    /// The tool comes down.
    Strikes,
    /// A small sound: turned, raised, moved or kept.
    Ticks,
    /// The click can't work. Without a reason the line would run back over itself.
    Refuses(Option<Refusal>),
    /// The grid is fine now, or not.
    Fine(bool),
    /// Only one kind goes now, or everything.
    OnlySame(bool),
    /// So many pieces are copied.
    Copied(usize),
    /// A step was taken back, or done again; `any` is false when there was none.
    Back {
        again: bool,
        any: bool,
    },
}

/// What there is to show and to send after one frame.
#[derive(Default, Debug)]
pub struct Shown {
    /// `None` also for a moment after something was placed.
    pub proposal: Option<Proposal>,
    /// Why the click would be refused.
    pub why: Option<Refusal>,
    pub commands: Vec<PlayerCommand>,
    /// To be built as a whole. Never together with `commands`.
    pub section: Option<Arc<Section>>,
    /// How the machines of `commands` are set.
    pub set: Setting,
    pub felt: Vec<Felt>,
}

/// The hands of a player who builds: turns keys into what the tool does.
///
/// A click on a piece of a building may become a row and counts when the button is let go.
/// Taking away works in two ways: hold the key on something, or press it shortly and then
/// hold the button on whatever should go.
#[derive(Default)]
pub struct Grip {
    tool: Tool,
    row: bool,
    locked: bool,
    /// False after a screen closed until the button was let go: that click was for the screen.
    armed: bool,
    /// How long the key for taking away has been down, until it was let go once.
    key_down: Option<f64>,
    /// How long the same things have been about to go.
    removing: f64,
    marked: Vec<EntityId>,
    calm: f64,
}

impl Grip {
    /// Takes something in hand, or nothing.
    pub fn choose(&mut self, choice: Option<Choice>) {
        self.tool.choose(choice);
        (self.row, self.locked, self.key_down) = (false, false, None);
        self.removing = 0.0;
        self.marked.clear();
    }

    /// The same, but what is in hand already is put away: for the number keys.
    pub fn swap(&mut self, choice: Choice) {
        let same = self.tool.choice() == Some(&choice);
        self.choose((!same).then_some(choice));
    }

    /// For those who make every move themselves instead of calling `step`.
    pub fn tool(&self) -> &Tool {
        &self.tool
    }

    pub fn tool_mut(&mut self) -> &mut Tool {
        &mut self.tool
    }

    pub fn choice(&self) -> Option<&Choice> {
        self.tool.choice()
    }

    pub fn locked(&self) -> bool {
        self.locked
    }

    /// How far taking away has come: 0 to 1.
    pub fn removing(&self) -> f64 {
        self.removing / REMOVE_AFTER
    }

    /// Something was taken away.
    pub fn forget(&mut self, entity: EntityId) {
        self.tool.forget(entity);
    }

    /// A frame while a screen has the mouse: nothing that was begun goes on by itself.
    pub fn rest(&mut self) {
        if std::mem::take(&mut self.row) {
            self.tool.back();
        }
        (self.armed, self.removing) = (false, 0.0);
        self.key_down = None;
    }

    /// One frame of `seconds`. `can` asks the simulation whether a proposal would be refused.
    pub fn step(
        &mut self,
        sight: &Sight,
        fingers: Fingers,
        seconds: f64,
        can: &mut dyn FnMut(&Proposal) -> Option<Refusal>,
    ) -> Shown {
        let mut out = Shown::default();
        let had = self.tool.choice().cloned();
        self.keys(fingers, &mut out.felt);
        let many = fingers.held & key::MANY != 0;
        self.tool.set_many(many);
        let proposal = self.tool.hand_on(sight, many);
        let proposal = proposal.or_else(|| self.tool.propose(sight.content, sight.ground, sight.scene, &sight.look));
        out.why = proposal.as_ref().and_then(&mut *can);
        // Keeping needs the ghost that is seen now.
        if fingers.pressed & key::LOCK != 0 && matches!(self.tool.choice(), Some(Choice::Block(_) | Choice::Section(_)))
        {
            self.row = false;
            self.locked = self.tool.lock(proposal.as_ref());
            out.felt.push(Felt::Ticks);
        }
        self.button(sight, fingers, proposal.as_ref(), &mut out);
        self.nudge(sight.turn, fingers.pressed, &mut out.felt);
        self.take_away(sight, fingers, seconds, proposal.as_ref(), &mut out);
        self.calm = (self.calm - seconds).max(0.0);
        out.proposal = proposal.filter(|_| self.calm == 0.0);
        if self.tool.choice() != had.as_ref() {
            out.felt.push(Felt::Holds(self.tool.choice().cloned()));
        }
        out
    }

    fn keys(&mut self, fingers: Fingers, felt: &mut Vec<Felt>) {
        let pressed = |key| fingers.pressed & key != 0;
        let holds = self.tool.choice().is_some();
        for (key, quarters) in [(key::TURN, 1), (key::TURN_BACK, -1)] {
            if pressed(key) {
                self.tool.rotate(quarters);
                felt.extend(holds.then_some(Felt::Ticks));
            }
        }
        if fingers.raise != 0 && holds {
            if self.locked {
                self.tool.nudge(0, fingers.raise, 0, 0);
            } else {
                self.tool.lift(fingers.raise);
            }
            felt.push(Felt::Ticks);
        }
        if pressed(key::GRID) {
            self.tool.set_fine(!self.tool.fine());
            felt.push(Felt::Fine(self.tool.fine()));
        }
        if pressed(key::BACK) && holds {
            self.tool.back();
            (self.row, self.locked, self.removing) = (false, false, 0.0);
        }
    }

    fn button(&mut self, sight: &Sight, fingers: Fingers, proposal: Option<&Proposal>, out: &mut Shown) {
        let down = fingers.held & key::PLACE != 0;
        let pressed = |key| fingers.pressed & key != 0;
        self.armed |= !down;
        if self.row && !down {
            self.row = false;
            if self.tool.choice() == Some(&Choice::Copy) {
                self.copy(sight, fingers, proposal, out);
            } else {
                self.place(proposal, out);
            }
        } else if self.armed && pressed(key::PLACE) && self.tool.choice() != Some(&Choice::Remove) {
            if let Some(p) = proposal {
                self.row = self.tool.press(p, &sight.look);
                if !self.row && self.tool.choice() != Some(&Choice::Copy) {
                    self.place(proposal, out);
                }
            }
        }
        if pressed(key::COPY) {
            let copies = self.tool.choice() == Some(&Choice::Copy);
            self.choose((!copies).then_some(Choice::Copy));
        }
        let Some(entity) = sight.look.hit.and_then(|h| h.entity) else { return };
        if pressed(key::USE) && self.tool.choice().is_none() {
            out.felt.push(Felt::Uses(entity));
        }
        if pressed(key::SAME) {
            if self.tool.choice() == Some(&Choice::Remove) {
                out.felt.push(Felt::OnlySame(self.tool.only_same(sight.scene, &sight.look)));
            } else if let Some(thing) = sight.scene.get(entity) {
                self.choose(Some(thing.what.alike()));
                self.tool.set_like((sight.setting)(entity));
            }
        }
    }

    /// The button was let go over what is to be copied.
    fn copy(&mut self, sight: &Sight, fingers: Fingers, proposal: Option<&Proposal>, out: &mut Shown) {
        let Some(Ghost::Mark { entities, .. }) = proposal.map(|p| &p.ghost) else { return };
        if fingers.held & key::MANY != 0 {
            self.tool.pick_all(entities);
            out.felt.push(Felt::Ticks);
            return;
        }
        let chosen = entities.iter().copied().collect();
        let section = Section::of(sight.scene, &chosen, sight.setting).and_then(|s| s.loose(sight.content));
        match section {
            Some(s) if s.len() <= MOST_PIECES => {
                out.felt.push(Felt::Copied(s.len()));
                self.choose(Some(Choice::Section(Arc::new(s))));
            }
            Some(_) => {
                self.tool.back();
                out.felt.push(Felt::Refuses(Some(Refusal::TooLong {})));
            }
            None => {
                self.tool.back();
                out.felt.push(Felt::Ticks);
            }
        }
    }

    fn nudge(&mut self, turn: u16, pressed: u32, felt: &mut Vec<Felt>) {
        for (key, right, forward) in [(key::RIGHT, 1, 0), (key::LEFT, -1, 0), (key::AWAY, 0, 1), (key::NEAR, 0, -1)] {
            if self.locked && pressed & key != 0 {
                self.tool.nudge(right, 0, forward, turn);
                felt.push(Felt::Ticks);
            }
        }
    }

    fn place(&mut self, proposal: Option<&Proposal>, out: &mut Shown) {
        let Some(proposal) = proposal else { return };
        if proposal.folded || out.why.is_some() {
            // A row that can't be built is given up, the piece stays in hand.
            if matches!(proposal.ghost, Ghost::Block { .. }) && !self.locked {
                self.tool.lock(None);
            }
            out.felt.push(Felt::Refuses(out.why.clone()));
            return;
        }
        if matches!(proposal.ghost, Ghost::Line { from: None, .. }) && proposal.commands.is_empty() {
            // No opening in view to start at.
            out.felt.push(Felt::Ticks);
            return;
        }
        out.commands.extend(self.tool.click(proposal));
        out.set = proposal.set.clone();
        if let Ghost::Section { section, .. } = &proposal.ghost {
            out.section = Some(section.clone());
        }
        out.felt.push(Felt::Strikes);
        self.locked = false;
        if matches!(proposal.ghost, Ghost::Block { .. } | Ghost::Section { .. }) {
            self.calm = CALM;
        }
    }

    fn take_away(
        &mut self,
        sight: &Sight,
        fingers: Fingers,
        seconds: f64,
        proposal: Option<&Proposal>,
        out: &mut Shown,
    ) {
        let down = fingers.held & key::REMOVE != 0;
        let removes = self.tool.choice() == Some(&Choice::Remove);
        if fingers.pressed & key::REMOVE != 0 {
            // What was chosen for copying can go as well.
            let chosen = match (self.tool.choice(), proposal.map(|p| &p.ghost)) {
                (Some(Choice::Copy), Some(Ghost::Mark { entities, .. })) => entities.clone(),
                _ => vec![],
            };
            self.choose((!removes).then_some(Choice::Remove));
            self.tool.pick_all(&chosen);
            self.key_down = (!removes).then_some(0.0);
            return;
        }
        if !removes {
            return;
        }
        match &mut self.key_down {
            Some(long) if down => *long += seconds,
            Some(long) => {
                let long = *long > SHORT;
                self.key_down = None;
                if long {
                    self.choose(None);
                    return;
                }
            }
            None => {}
        }
        if fingers.held & key::MANY != 0 {
            self.tool.pick(sight.scene, &sight.look);
        }
        let marked = match proposal.map(|p| &p.ghost) {
            Some(Ghost::Mark { entities, .. }) => entities.as_slice(),
            _ => &[],
        };
        let going = down || (self.armed && fingers.held & key::PLACE != 0);
        if !going || marked.is_empty() || marked != self.marked {
            self.removing = 0.0;
        } else {
            self.removing += seconds;
            if self.removing >= REMOVE_AFTER {
                self.removing = 0.0;
                self.place(proposal, out);
            }
        }
        self.marked = marked.to_vec();
    }
}

impl What {
    /// What to take in hand to build the same.
    pub fn alike(&self) -> Choice {
        match self {
            What::Block { kind, .. } => Choice::Block(kind.clone()),
            What::Line { kind, .. } => Choice::Line(*kind),
        }
    }
}
