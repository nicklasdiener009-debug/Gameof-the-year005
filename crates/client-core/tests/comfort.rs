//! Copying, pasting, areas and steps back, with the keys and without a server.

use ff_api::{BuildKind, EntityId, PlayerCommand, QuarterTurn};
use ff_base::Pos;
use ff_client_core::*;
use ff_content::StructureId;
use std::sync::Arc;

const FRAME: u64 = 16_667;

struct Hands {
    c: Client,
    held: u32,
    /// Seen from above, a little to the south of it.
    at: [f64; 2],
    felt: Vec<Felt>,
}

impl Hands {
    fn new() -> Self {
        let mut c = Client::offline(Arc::new(content().unwrap()));
        c.update(FRAME);
        let feet = c.me().feet;
        Self { c, held: 0, at: [feet[0], feet[2] + 5000.0], felt: vec![] }
    }

    fn frame(&mut self, held: u32) -> Sight {
        self.c.update(FRAME);
        let up = self.c.me().feet[1] + 12_000.0;
        let fingers = Fingers { held, pressed: held & !self.held, raise: 0 };
        self.held = held;
        let (sight, felt) =
            self.c.handle([self.at[0], up, self.at[1] - 100.0], [0.0, -120.0, 1.0], Some(fingers), 1.0 / 60.0);
        self.felt.extend(felt);
        sight
    }

    fn press(&mut self, key: u32) {
        self.frame(key);
        self.frame(0);
    }

    fn rest(&mut self, seconds: u32) {
        (0..seconds * 60).for_each(|_| _ = self.frame(0));
    }

    /// From here to there with the button down.
    fn pull(&mut self, east: f64, north: f64, with: u32) {
        self.frame(with);
        self.frame(with | key::PLACE);
        self.at = [self.at[0] + east, self.at[1] + north];
        self.frame(with | key::PLACE);
        self.frame(with);
        self.frame(0);
    }

    fn structure(&self, id: &str) -> Choice {
        let n = self.c.content().structures.iter().position(|s| s.id == id).unwrap();
        Choice::Block(BuildKind::Structure { id: StructureId(n as u16) })
    }

    fn all(&self) -> Vec<(EntityId, Shape)> {
        self.c.building().all().map(|(e, b)| (e, b.shape.clone())).collect()
    }

    /// What stands, without its names: kind, place and turn, or kind and way.
    fn picture(&self) -> Vec<String> {
        let mut all: Vec<String> = self
            .all()
            .into_iter()
            .map(|(e, s)| match s {
                Shape::Block { kind, pos, turn } => {
                    format!("{kind:?} {pos:?} {turn} {:?}", self.c.machine(e).and_then(|m| m.recipe))
                }
                Shape::Line { kind, points, .. } => format!("{kind:?} {points:?}"),
            })
            .collect();
        all.sort();
        all
    }

    fn act(&mut self, command: PlayerCommand) {
        let number = self.c.send(command);
        self.c.update(FRAME);
        let notes = self.c.notes();
        assert!(notes.contains(&Note::Done { number }), "{notes:?}");
    }

    fn machine(&mut self, id: &str, east: i32, north: i32) -> EntityId {
        let feet = self.c.me().pos;
        let kind = BuildKind::Machine { id: self.c.content().find_machine(id).unwrap() };
        let pos = Pos::new(feet.x + east, feet.y + 500, feet.z + north);
        self.act(PlayerCommand::Place { kind, pos, turn: QuarterTurn::default() });
        self.all().last().unwrap().0
    }

    /// A hearth between two chests, with its belts and a recipe.
    fn little_factory(&mut self) {
        let recipe = {
            let c = self.c.content();
            let hearth = c.find_machine("hearth").unwrap();
            c.recipes.iter().position(|r| r.machines.contains(&hearth)).unwrap()
        };
        let (a, b) = (self.machine("hearth", 0, 8000), self.machine("chest", 0, 14_500));
        self.act(PlayerCommand::SetRecipe { entity: a, recipe: Some(ff_content::RecipeId(recipe as u16)) });
        let belt = self.c.content().find_transport("belt_1").unwrap();
        // By looking at one and then at the other, from the south.
        self.c.hold(Some(Choice::Line(belt)));
        for entity in [a, b] {
            let around = self.c.building().solid(entity).unwrap();
            let middle = |a: i32, b: i32| f64::from(a + (b - a) / 2);
            let (x, y) = (middle(around.low.x, around.high.x), f64::from(around.high.y));
            self.c.look([x, y + 3000.0, f64::from(around.low.z) - 4000.0], [0.0, -4000.0, 4500.0]);
            self.c.click();
        }
        self.c.update(FRAME);
        self.c.hold(None);
        assert_eq!(self.c.building().removal(b).len(), 2, "a belt: {:?}", self.c.notes());
    }
}

#[test]
fn a_pull_lays_a_whole_floor_and_one_key_takes_it_back() {
    let mut me = Hands::new();
    let floor = me.structure("plank_floor");
    me.c.hold(Some(floor));
    let size = me.c.content().structures.iter().find(|s| s.id == "plank_floor").unwrap().size;
    me.pull(f64::from(size.x) * 3.0, f64::from(size.z) * 2.0, 0);
    me.rest(1);
    assert_eq!(me.all().len(), 12, "{:?}", me.felt);
    let before = me.picture();
    me.press(key::UNDO);
    me.rest(1);
    assert_eq!(me.all().len(), 0);
    me.press(key::REDO);
    me.rest(1);
    assert_eq!(me.picture(), before);
    // Nothing more to do again.
    me.felt.clear();
    me.press(key::REDO);
    assert!(me.felt.contains(&Felt::Back { again: true, any: false }));
    me.press(key::UNDO);
    me.rest(1);
    assert_eq!((me.all().len(), me.c.undo(false)), (0, false));
}

#[test]
fn walls_rise_as_an_area_that_carries_itself() {
    let mut me = Hands::new();
    let wall = me.structure("timber_wall");
    me.c.hold(Some(wall));
    let feet = me.c.me().feet;
    let eye = [feet[0], feet[1] + 1700.0, feet[2]];
    let mut frame = |held, pressed, up: f64, east: f64| {
        me.c.update(FRAME);
        me.c.handle(eye, [east, up - 1700.0, 7000.0], Some(Fingers { held, pressed, raise: 0 }), 1.0 / 60.0).0
    };
    frame(0, 0, 0.0, 0.0);
    frame(key::PLACE, key::PLACE, 0.0, 0.0);
    let sight = frame(key::PLACE, 0, 9000.0, 8000.0);
    let plan = sight.ghost.unwrap();
    let Ghost::Block { places, .. } = &plan.ghost else { panic!() };
    let heights: std::collections::BTreeSet<i32> = places.iter().map(|p| p.y).collect();
    assert!(heights.len() >= 3 && places.len() >= 2 * heights.len(), "{places:?}");
    assert_eq!(plan.allowed, Ok(()));
    let many = places.len();
    frame(0, 0, 9000.0, 8000.0);
    me.rest(3);
    assert_eq!(me.all().len(), many);
}

/// Copied, turned and pasted, a piece of factory is the same: machines, recipe and belt.
#[test]
fn a_section_is_copied_with_its_belts_and_recipes() {
    let mut me = Hands::new();
    me.little_factory();
    let before = me.picture();
    let feet = me.c.me().feet;
    me.at = [feet[0] - 8000.0, feet[2] + 3000.0];
    me.press(key::COPY);
    me.pull(16_000.0, 14_000.0, 0);
    let Some(Choice::Section(copy)) = me.c.grip().choice().cloned() else { panic!("{:?}", me.felt) };
    assert_eq!((copy.parts.len(), copy.runs.len()), (2, 1));
    assert!(me.felt.contains(&Felt::Copied(3)));

    for (turn, at) in [(0, [0.0, -12_000.0]), (1, [-16_000.0, -4000.0])] {
        if turn > 0 {
            me.press(key::TURN);
        }
        me.at = [feet[0] + at[0], feet[2] + at[1]];
        let plan = me.frame(0).ghost.unwrap();
        assert_eq!((&plan.allowed, plan.ready), (&Ok(()), true), "{turn}");
        assert!(!plan.cost.is_empty());
        me.press(key::PLACE);
        me.rest(1);
        assert_eq!(me.c.left(), Left::default());
    }
    assert_eq!(me.all().len(), 9);
    let recipes =
        |me: &Hands| me.all().iter().filter(|(e, _)| me.c.machine(*e).is_some_and(|m| m.recipe.is_some())).count();
    assert_eq!(recipes(&me), 3);
    // Halfway into itself it doesn't fit.
    me.at[1] += 4500.0;
    assert_eq!(me.frame(0).ghost.unwrap().allowed, Err(ff_api::Refusal::Blocked {}));

    me.press(key::UNDO);
    me.press(key::UNDO);
    me.rest(2);
    assert_eq!(me.picture(), before);
}

/// What was taken away comes back with its belts, and older steps still find it.
#[test]
fn taking_away_is_taken_back_too() {
    let mut me = Hands::new();
    let chest = |c: &Client| Choice::Block(BuildKind::Machine { id: c.content().find_machine("chest").unwrap() });
    let hold = chest(&me.c);
    me.c.hold(Some(hold));
    me.at[0] += 6000.0;
    me.frame(0);
    me.press(key::PLACE);
    me.rest(1);
    me.c.hold(None);
    me.little_factory();
    let full = me.picture();
    assert_eq!(full.len(), 4);

    // All of it at once: chosen like a copy, then the key for taking away.
    me.press(key::COPY);
    let feet = me.c.me().feet;
    me.at = [feet[0] - 8000.0, feet[2] + 2000.0];
    me.pull(16_000.0, 14_000.0, key::MANY);
    me.press(key::REMOVE);
    (0..60).for_each(|_| _ = me.frame(key::PLACE));
    me.rest(1);
    assert_eq!(me.picture(), Vec::<String>::new());

    me.press(key::UNDO);
    me.rest(1);
    assert_eq!(me.picture(), full);
    // The chest has a new name now, but the step before knows it.
    me.press(key::UNDO);
    me.rest(1);
    assert_eq!(me.all().len(), 3);
    me.press(key::REDO);
    me.press(key::REDO);
    me.rest(1);
    assert_eq!(me.all().len(), 0);
}

/// What is too far away waits for the player, and can be given up.
#[test]
fn far_parts_wait_until_the_player_comes() {
    let mut me = Hands::new();
    let floor = me.structure("plank_floor");
    me.c.hold(Some(floor));
    let feet = me.c.me().feet;
    me.at = [feet[0], feet[2] + 4000.0];
    me.pull(0.0, 28_000.0, 0);
    me.rest(1);
    let stands = me.all().len();
    let left = me.c.left();
    assert!(stands > 3 && stands + left.parts.len() == 8, "{stands} {left:?} {:?}", me.felt);
    assert_eq!(left.why, Some(ff_api::Refusal::TooFar {}));
    me.c.send(PlayerCommand::Move {
        right: ff_api::Axis::new(0),
        forward: ff_api::Axis::new(127),
        turn: 0,
        jump: false,
        sprint: false,
    });
    me.rest(4);
    assert_eq!((me.all().len(), me.c.left()), (8, Left::default()));

    // Empty hands and the key for back: what still waits is given up.
    me.rest(5);
    me.press(key::UNDO);
    me.rest(1);
    let left = me.c.left().going.len();
    assert!(left > 0, "the first ones are out of reach now");
    me.c.hold(None);
    me.press(key::BACK);
    me.rest(1);
    assert_eq!((me.all().len(), me.c.left()), (left, Left::default()));
}

/// More than the server does in a second, so it goes out bit by bit.
#[test]
fn seventy_machines_at_once() {
    let mut me = Hands::new();
    let chest = Choice::Block(BuildKind::Machine { id: me.c.content().find_machine("chest").unwrap() });
    me.c.hold(Some(chest));
    let feet = me.c.me().feet;
    me.at = [feet[0] - 14_000.0, feet[2] + 3000.0];
    me.pull(27_000.0, 18_000.0, 0);
    me.rest(5);
    let many = me.all().len();
    assert_eq!(many, 70, "{:?} {:?}", me.c.left().why, me.felt);
    me.press(key::COPY);
    me.at = [feet[0] - 16_000.0, feet[2] + 1000.0];
    me.pull(32_000.0, 22_000.0, 0);
    me.at = [feet[0], feet[2] - 14_000.0];
    me.press(key::PLACE);
    me.rest(6);
    assert_eq!((me.all().len(), me.c.left()), (140, Left::default()), "{:?}", me.felt);
}
