//! Uses the screens as a player does: with the mouse and the keyboard, on the sample game.

use egui::{pos2, Event, Key, PointerButton, Pos2};
use ff_menus::{Door, Menus, Screen, Want};
use serde_json::{json, Value};
use std::path::Path;

struct Sample(ff_screens::Screens);

impl Door for Sample {
    fn ask(&self, q: &Value) -> Value {
        self.0.ask(q)
    }
    fn send(&mut self, w: &Value) -> Value {
        self.0.send(w)
    }
}

struct Player {
    menus: Menus,
    door: Sample,
    now: f64,
}

impl Player {
    fn new() -> Self {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let game = std::fs::read_to_string(root.join("crates/screens/sample/game.json")).unwrap();
        let all = ff_screens::Catalogue::load(&root.join("content"), "en").unwrap();
        let door = Sample(ff_screens::Screens::new(all, serde_json::from_str(&game).unwrap()));
        Self { menus: Menus::new(&door), door, now: 0.0 }
    }

    fn frame(&mut self, events: Vec<Event>) -> usize {
        self.now += 1.0 / 60.0;
        let mut out = self.menus.frame(&mut self.door, [1280, 720], self.now, events);
        out.textures.clear();
        out.shapes.len()
    }

    fn open(&mut self, screen: Screen) {
        self.menus.open(screen);
        self.rest();
    }

    fn rest(&mut self) {
        for _ in 0..6 {
            self.frame(vec![]);
        }
    }

    fn mouse(&mut self, at: Pos2, pressed: bool) {
        self.frame(vec![Event::PointerMoved(at)]);
        self.frame(vec![Event::PointerButton {
            pos: at,
            button: PointerButton::Primary,
            pressed,
            modifiers: Default::default(),
        }]);
    }

    fn click(&mut self, words: &str) {
        let at = self.menus.place_of(words).unwrap_or_else(|| panic!("nothing says {words}")).center();
        self.mouse(at, true);
        self.mouse(at, false);
        self.rest();
    }

    fn machine(&self, entity: u64) -> Value {
        self.door.ask(&json!({"ask": "machine", "entity": entity}))
    }
}

#[test]
fn a_building_comes_from_the_menu_into_the_hands() {
    let mut p = Player::new();
    p.open(Screen::Build);
    p.click("Farmstead");
    p.click("Build it");
    assert_eq!(p.menus.wants(), vec![Want::Hold { kind: "machine".into(), id: "farmstead".into() }]);
    assert!(!p.menus.is_open());
}

#[test]
fn what_is_too_dear_stays_in_the_menu() {
    let mut p = Player::new();
    p.open(Screen::Build);
    p.click("Forester's Lodge");
    assert!(p.menus.place_of("Build it").is_none(), "its button is off");
    p.frame(vec![Event::Key {
        key: Key::Enter,
        physical_key: None,
        pressed: true,
        repeat: false,
        modifiers: Default::default(),
    }]);
    assert!(p.menus.is_open());
    assert_eq!(p.menus.wants(), vec![]);
}

#[test]
fn the_search_finds_a_building_by_what_it_makes() {
    let mut p = Player::new();
    p.open(Screen::Build);
    p.mouse(pos2(1010.0, 72.0), true);
    p.mouse(pos2(1010.0, 72.0), false);
    p.frame(vec![Event::Text("steel bar".into())]);
    p.rest();
    assert!(p.menus.place_of("Crucible Furnace").is_some());
    assert!(p.menus.place_of("Farmstead").is_none());
}

#[test]
fn a_recipe_a_part_and_the_switch() {
    let mut p = Player::new();
    p.open(Screen::Machine(106));
    p.click("Slag Block");
    assert_eq!(p.machine(106)["work"], "slag_block");
    p.click("Drive");
    p.click("Put it in");
    assert_eq!(p.machine(106)["slots"][1]["part"], "brisk_gears");
    p.click("Switch off");
    assert_eq!(p.machine(106)["on"], false);
    p.click("Close");
    assert!(!p.menus.is_open());
}

#[test]
fn the_lever_sets_the_speed_when_it_is_let_go() {
    let mut p = Player::new();
    p.open(Screen::Machine(106));
    let track = p.menus.place_of("speed").unwrap();
    p.mouse(track.center(), true);
    p.frame(vec![Event::PointerMoved(track.right_center())]);
    p.rest();
    assert_eq!(p.machine(106)["speed"], 130.0, "not while it moves");
    p.mouse(track.right_center(), false);
    p.rest();
    assert_eq!(p.machine(106)["speed"], 250.0);
}

#[test]
fn a_press_takes_goods_out_and_a_stolen_heart_is_replaced() {
    let mut p = Player::new();
    p.open(Screen::Machine(106));
    p.click("inside steel_bar");
    let left = p.machine(106)["holds"].to_string();
    assert!(!left.contains("steel_bar"), "{left}");
    p.open(Screen::Machine(128));
    p.click("Place it");
    assert_eq!(p.machine(128)["key_part_gone"], false);
}

#[test]
fn every_machine_of_the_sample_has_a_window_and_the_display_shows() {
    let mut p = Player::new();
    for entity in 101..=129 {
        p.open(Screen::Machine(entity));
        assert!(p.frame(vec![]) > 10, "machine {entity}");
    }
    p.open(Screen::Machine(9999));
    p.click("Close");
    p.rest();
    assert!(p.frame(vec![]) > 0, "the display");
}
