use ff_api::{BuildKind, EntityId, Ground, PlayerCommand, Refusal};
use ff_base::Pos;
use ff_content::{Content, StructureId, TransportId, TransportKind};
use ff_hands::*;
use std::path::Path;

const FRAME: f64 = 1.0 / 60.0;

struct Flat;
impl Ground for Flat {
    fn height(&self, _: i32, _: i32) -> i32 {
        0
    }
    fn inside(&self, _: i32, _: i32) -> bool {
        true
    }
}

/// A player who stands still and looks around, 1.7 m above flat ground.
struct Player {
    content: Content,
    scene: Scene,
    grip: Grip,
    at: [f64; 3],
    held: u32,
    refusal: Option<Refusal>,
}

impl Player {
    fn new() -> Self {
        let content = Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap();
        let at = [0.0, 0.0, 6.0];
        Self { content, scene: Scene::default(), grip: Grip::default(), at, held: 0, refusal: None }
    }

    fn piece(&self, id: &str) -> BuildKind {
        let n = self.content.structures.iter().position(|s| s.id == id).unwrap();
        BuildKind::Structure { id: StructureId(n as u16) }
    }

    /// Puts a floor where the player looks.
    fn floor(&mut self, entity: u32) -> EntityId {
        let what = What::Block { kind: self.piece("plank_floor"), pos: Pos::new(0, 0, 6000), turn: 0 };
        self.scene.add(&self.content, EntityId(entity), what);
        EntityId(entity)
    }

    fn frame(&mut self, held: u32, raise: i32, seconds: f64) -> Shown {
        let fingers = Fingers { held, pressed: held & !self.held, raise };
        self.held = held;
        let eye = [0.0, 1700.0, 0.0];
        let d: [f64; 3] = std::array::from_fn(|i| self.at[i] * 1000.0 - eye[i]);
        let long = d.iter().map(|v| v * v).sum::<f64>().sqrt();
        let way = d.map(|v| v / long);
        let look = Look { eye, way, hit: self.scene.aim(&Flat, eye, way, REACH) };
        let sight = Sight {
            content: &self.content,
            ground: &Flat,
            scene: &self.scene,
            look,
            turn: 0,
            setting: &|_| Default::default(),
        };
        let no = self.refusal.clone();
        self.grip.step(&sight, fingers, seconds, &mut |_| no.clone())
    }

    /// The same keys for some time. Gives every wish.
    fn hold(&mut self, held: u32, seconds: f64) -> Vec<PlayerCommand> {
        (0..(seconds / FRAME).round() as i32).flat_map(|_| self.frame(held, 0, FRAME).commands).collect()
    }
}

#[test]
fn a_click_builds_when_the_button_is_let_go_and_a_pull_makes_a_row() {
    let mut me = Player::new();
    me.grip.choose(Some(Choice::Block(me.piece("plank_floor"))));
    assert_eq!(me.hold(0, 0.1), vec![]);
    assert_eq!(me.hold(key::PLACE, 0.1), vec![]);
    let up = me.frame(0, 0, FRAME);
    assert_eq!((up.commands.len(), up.felt), (1, vec![Felt::Strikes]));
    // The ghost waits a moment, then it is back.
    assert!(up.proposal.is_none() && me.frame(0, 0, 0.1).proposal.is_none());
    assert!(me.frame(0, 0, 0.3).proposal.is_some());

    me.hold(key::PLACE, 0.1);
    me.at[2] = 14.0;
    assert_eq!(me.hold(key::PLACE, 0.1), vec![]);
    let row = me.frame(0, 0, FRAME).commands.len();
    assert!(row >= 3, "{row}");
}

/// Pressed and let go between two frames: it still counts, once.
#[test]
fn a_very_short_click_counts() {
    let mut me = Player::new();
    me.grip.choose(Some(Choice::Block(me.piece("plank_floor"))));
    me.hold(0, 0.1);
    let eye = [0.0, 1700.0, 0.0];
    let way = [0.0, -0.3, 0.954];
    let look = Look { eye, way, hit: me.scene.aim(&Flat, eye, way, REACH) };
    let sight = Sight {
        content: &me.content,
        ground: &Flat,
        scene: &me.scene,
        look,
        turn: 0,
        setting: &|_| Default::default(),
    };
    let click = Fingers { held: 0, pressed: key::PLACE, raise: 0 };
    let first = me.grip.step(&sight, click, FRAME, &mut |_| None).commands;
    let then = me.grip.step(&sight, Fingers::default(), FRAME, &mut |_| None).commands;
    let last = me.grip.step(&sight, Fingers::default(), FRAME, &mut |_| None).commands;
    assert_eq!((first.len(), then.len(), last.len()), (0, 1, 0));
}

#[test]
fn a_refused_click_sends_nothing_and_says_why() {
    let mut me = Player::new();
    me.grip.choose(Some(Choice::Block(me.piece("plank_floor"))));
    me.refusal = Some(Refusal::NotEnoughItems {});
    me.frame(0, 0, FRAME);
    me.hold(key::PLACE, 0.1);
    let up = me.frame(0, 0, FRAME);
    assert_eq!((up.commands, up.felt), (vec![], vec![Felt::Refuses(Some(Refusal::NotEnoughItems {}))]));
    // It is no row any more: the ghost follows the look again.
    me.at[2] = 14.0;
    me.refusal = None;
    let Some(Ghost::Block { places, .. }) = me.frame(0, 0, FRAME).proposal.map(|p| p.ghost) else { panic!() };
    assert_eq!(places.len(), 1);
    assert!(places[0].z > 10_000, "{places:?}");
}

/// The click that closed a screen builds nothing, and a row that a screen cut off is given up.
#[test]
fn a_screen_takes_the_button() {
    let mut me = Player::new();
    me.grip.choose(Some(Choice::Block(me.piece("plank_floor"))));
    me.grip.rest();
    assert_eq!(me.hold(key::PLACE, 0.2), vec![]);
    assert_eq!(me.hold(0, 0.2), vec![]);
    me.hold(key::PLACE, 0.2);
    me.grip.rest();
    assert_eq!(me.hold(0, 0.2), vec![]);
    me.hold(key::PLACE, 0.2);
    assert_eq!(me.hold(0, 0.1).len(), 1);
}

#[test]
fn holding_the_key_takes_away_and_letting_go_ends_it() {
    let mut me = Player::new();
    let floor = me.floor(7);
    assert_eq!(me.hold(key::REMOVE, 0.4), vec![]);
    assert!(me.grip.removing() > 0.5 && me.grip.removing() < 1.0);
    assert_eq!(me.hold(key::REMOVE, 0.2), vec![PlayerCommand::Remove { entity: floor }]);
    me.frame(0, 0, FRAME);
    assert_eq!((me.grip.choice(), me.grip.removing()), (None, 0.0));
}

#[test]
fn a_short_press_keeps_taking_away_for_the_button() {
    let mut me = Player::new();
    let floor = me.floor(7);
    me.hold(key::REMOVE, 0.1);
    me.hold(0, 0.5);
    assert_eq!(me.grip.choice(), Some(&Choice::Remove));
    assert_eq!(me.hold(key::PLACE, 0.4), vec![]);
    // Something else comes into view: the time starts anew.
    me.at[0] = 20.0;
    me.hold(key::PLACE, 0.1);
    me.at[0] = 0.0;
    assert_eq!(me.hold(key::PLACE, 0.4), vec![]);
    assert_eq!(me.hold(key::PLACE, 0.2), vec![PlayerCommand::Remove { entity: floor }]);
    me.hold(0, 0.1);
    me.hold(key::REMOVE, 0.1);
    assert_eq!(me.grip.choice(), None);
}

#[test]
fn a_kept_ghost_stays_and_moves_by_hand() {
    let mut me = Player::new();
    me.grip.choose(Some(Choice::Block(me.piece("plank_floor"))));
    let place = |shown: Shown| match shown.proposal.map(|p| p.ghost) {
        Some(Ghost::Block { places, .. }) => places[0],
        other => panic!("{other:?}"),
    };
    let start = place(me.frame(0, 0, FRAME));
    me.frame(key::LOCK, 0, FRAME);
    me.at = [3.0, 0.0, 12.0];
    assert_eq!(place(me.frame(0, 0, FRAME)), start);
    me.frame(key::RIGHT, 0, FRAME);
    let moved = place(me.frame(0, 2, FRAME));
    assert_eq!(moved, start.plus(Pos::new(500, 1000, 0)));
    // One step back lets it go, the next empties the hands.
    let back = me.frame(key::BACK, 0, FRAME);
    assert!(!me.grip.locked() && back.felt.is_empty());
    me.frame(0, 0, FRAME);
    assert_eq!(me.frame(key::BACK, 0, FRAME).felt, vec![Felt::Holds(None)]);
}

#[test]
fn the_same_as_there_comes_into_empty_hands() {
    let mut me = Player::new();
    let floor = me.floor(7);
    assert_eq!(me.frame(key::USE, 0, FRAME).felt, vec![Felt::Uses(floor)]);
    let same = Choice::Block(me.piece("plank_floor"));
    assert_eq!(me.frame(key::SAME, 0, FRAME).felt, vec![Felt::Holds(Some(same.clone()))]);
    // With something in hand nothing opens. The number key of what is in hand puts it away.
    assert_eq!(me.frame(key::USE, 0, FRAME).felt, vec![]);
    me.grip.swap(same.clone());
    assert_eq!(me.grip.choice(), None);
    me.grip.swap(same.clone());
    assert_eq!(me.grip.choice(), Some(&same));
}

#[test]
fn a_belt_click_without_an_opening_does_nothing() {
    let mut me = Player::new();
    let belt = me.content.transports.iter().position(|t| t.kind == TransportKind::Belt).unwrap();
    me.grip.choose(Some(Choice::Line(TransportId(belt as u16))));
    me.frame(0, 0, FRAME);
    let click = me.frame(key::PLACE, 0, FRAME);
    assert_eq!((click.commands, click.felt), (vec![], vec![Felt::Ticks]));
    assert!(click.proposal.is_some());
}
