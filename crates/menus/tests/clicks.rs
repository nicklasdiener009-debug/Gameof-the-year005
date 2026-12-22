//! Uses the screens as a player does: with the mouse and the keyboard, on the sample game.

use egui::{pos2, Event, Key, PointerButton, Pos2};
use ff_menus::{Door, Keys, Menus, Screen, Want};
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
    size: [u32; 2],
}

impl Player {
    fn new() -> Self {
        Self::in_game("game")
    }

    /// One of the games in `crates/screens/sample`.
    fn in_game(name: &str) -> Self {
        let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let game = std::fs::read_to_string(root.join(format!("crates/screens/sample/{name}.json"))).unwrap();
        let all = ff_screens::Catalogue::load(&root.join("content"), "en").unwrap();
        let door = Sample(ff_screens::Screens::new(all, serde_json::from_str(&game).unwrap()));
        Self { menus: Menus::new(&door), door, now: 0.0, size: [1280, 720] }
    }

    /// Returns how many triangles were painted.
    fn frame(&mut self, events: Vec<Event>) -> usize {
        self.now += 1.0 / 60.0;
        let mut out = self.menus.frame(&mut self.door, self.size, self.now, events);
        out.textures.clear();
        let corners = |s: &egui::ClippedPrimitive| match &s.primitive {
            egui::epaint::Primitive::Mesh(m) => m.indices.len(),
            _ => 0,
        };
        out.shapes.iter().map(corners).sum::<usize>() / 3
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
        assert!(at.y < 690.0, "{words} is out of sight, scroll first");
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
    p.open(Screen::Machine(9999));
    let empty = p.frame(vec![]);
    for entity in 101..=129 {
        p.open(Screen::Machine(entity));
        assert!(p.frame(vec![]) > empty, "machine {entity}");
    }
    p.open(Screen::Machine(9999));
    p.click("Close");
    p.rest();
    assert!(p.frame(vec![]) > 0, "the display");
}

impl Player {
    fn scroll(&mut self, at: Pos2, by: f32) {
        self.frame(vec![Event::PointerMoved(at)]);
        self.frame(vec![Event::MouseWheel {
            unit: egui::MouseWheelUnit::Point,
            delta: egui::vec2(0.0, by),
            phase: egui::TouchPhase::Move,
            source: egui::MouseWheelSource::Unknown,
            modifiers: Default::default(),
        }]);
        for _ in 0..10 {
            self.rest();
        }
    }

    fn carries(&self, item: &str) -> f64 {
        let bag = self.door.ask(&json!({"ask": "bag"}));
        let of = |s: &&Value| s["item"] == item;
        bag["stacks"].as_array().unwrap().iter().filter(of).map(|s| s["amount"].as_f64().unwrap()).sum()
    }
}

#[test]
fn the_bag_makes_things_by_hand() {
    let mut p = Player::new();
    p.open(Screen::Bag);
    let (planks, pegs) = (p.carries("plank"), p.carries("peg"));
    p.click("Oak Peg");
    p.click("Make 5");
    assert_eq!((p.carries("plank"), p.carries("peg")), (planks - 10.0, pegs + 40.0));
    p.click("Charcoal");
    assert!(p.menus.place_of("Make once").is_none(), "its wood is missing");
}

#[test]
fn a_chest_gives_and_takes() {
    let mut p = Player::new();
    p.open(Screen::Chest(126));
    let rope = p.carries("rope");
    p.click("bag.inside Laid Rope");
    assert_eq!(p.carries("rope"), rope + 41.0);
    p.click("bag.bag Laid Rope");
    assert_eq!(p.carries("rope"), 0.0, "what lies in two stacks goes in two presses, or was one");
}

#[test]
fn storing_what_a_chest_already_has_leaves_the_rest() {
    let mut p = Player::new();
    p.open(Screen::Chest(126));
    let salve = p.carries("herbal_salve");
    p.click("Store what");
    assert_eq!((p.carries("plank"), p.carries("herbal_salve")), (0.0, salve));
}

#[test]
fn goods_go_to_the_great_delivery() {
    let mut p = Player::new();
    p.open(Screen::Stage);
    let done = |p: &Player| p.door.ask(&json!({"ask": "stage"}))["delivery"][0]["done"].as_f64().unwrap();
    let before = done(&p);
    p.click("Deliver");
    assert_eq!(done(&p), before + 135.0);
    p.click("Tin, Lead");
    assert!(p.menus.place_of("Unlock").is_none(), "it costs more than the player carries");
}

#[test]
fn a_wound_is_treated_by_pressing_the_figure() {
    let mut p = Player::new();
    p.open(Screen::Health);
    let bleeds = |p: &Player| p.door.ask(&json!({"ask": "body"}))["parts"][1]["wounds"].to_string();
    assert!(bleeds(&p).contains("bleeding"));
    // The chest of the figure, away from its card.
    p.mouse(pos2(382.0, 330.0), true);
    p.mouse(pos2(382.0, 330.0), false);
    p.rest();
    p.click("Use");
    assert!(!bleeds(&p).contains("bleeding"));
}

#[test]
fn a_new_line_is_planned_and_changed() {
    let mut p = Player::new();
    p.open(Screen::Planner);
    p.click("Foundation Course");
    p.click("+");
    p.click("List");
    for step in ["Brick Panel", "Lime Mortar", "Quicklime"] {
        assert!(p.menus.place_of(step).is_some(), "the plan has {step}");
    }
    p.click("Lime Mortar");
    p.click("Bring it");
    assert!(p.menus.place_of("Quicklime").is_none(), "nothing makes mortar any more");
    // Later looks at the core keep the plan as the player left it.
    for _ in 0..60 {
        p.rest();
    }
    assert!(p.menus.place_of("Quicklime").is_none());
    p.scroll(pos2(1066.0, 400.0), -400.0);
    p.click("Make it here");
    assert!(p.menus.place_of("Quicklime").is_some());
}

#[test]
fn the_drawing_can_be_pressed_and_a_typed_amount_counts() {
    let mut p = Player::new();
    p.open(Screen::Planner);
    p.click("Foundation Course");
    p.click("Brick Panel");
    p.click("Back to");
    p.click("amount");
    let all = egui::Modifiers { command: true, ctrl: true, ..Default::default() };
    p.frame(vec![Event::Key { key: Key::A, physical_key: None, pressed: true, repeat: false, modifiers: all }]);
    p.frame(vec![Event::Text("400".into())]);
    p.frame(vec![Event::Key {
        key: Key::Enter,
        physical_key: None,
        pressed: true,
        repeat: false,
        modifiers: Default::default(),
    }]);
    p.rest();
    p.click("List");
    p.click("Foundation Course");
    p.click("Check a line");
    p.click("Foundation yard");
    p.click("Plan a new");
    assert!(p.menus.place_of("Brick Panel").is_some(), "the plan is still there");
}

#[test]
fn the_notebook_opens_any_page() {
    let mut p = Player::new();
    p.open(Screen::Notebook);
    p.click("First Tools");
    p.click("How it began");
    p.click("Close");
    assert!(!p.menus.is_open());
}

/// What is written on the keys, and their names in the engine.
fn some_keys() -> Keys {
    let all = |keys: [&str; 4]| {
        ["bag", "jump", "sprint", "menu"].iter().zip(keys).map(|(a, k)| (a.to_string(), k.to_owned())).collect()
    };
    Keys {
        labels: all(["Tab", "Space Bar", "Left Shift", "Esc"]),
        names: all(["Tab", "SpaceBar", "LeftShift", "Escape"]),
        taken: vec!["One".into()],
    }
}

fn changed<const N: usize>(keys: [(&str, &str); N]) -> Vec<Want> {
    vec![Want::Keys(keys.map(|(action, key)| (action.to_owned(), key.to_owned())).into())]
}

fn escape() -> Event {
    Event::Key { key: Key::Escape, physical_key: None, pressed: true, repeat: false, modifiers: Default::default() }
}

#[test]
fn an_action_gets_the_next_key() {
    let mut p = Player::new();
    p.menus.set(Default::default(), some_keys());
    p.open(Screen::Settings);
    assert!(!p.menus.pressed("K"), "nothing waits for it");
    p.click("Bag");
    assert!(p.menus.pressed("K"));
    assert_eq!(p.menus.wants(), changed([("bag", "K")]));
    assert!(!p.menus.pressed("K"), "only the first one");
    // Any mouse button too, also the one that chose the action.
    p.click("Jump");
    assert!(p.menus.pressed("LeftMouseButton"));
    assert_eq!(p.menus.wants(), changed([("jump", "LeftMouseButton")]));
    assert!(p.menus.is_open());
}

#[test]
fn two_actions_swap_their_keys() {
    let mut p = Player::new();
    p.menus.set(Default::default(), some_keys());
    p.open(Screen::Settings);
    p.click("Bag");
    assert!(p.menus.pressed("SpaceBar"));
    assert_eq!(p.menus.wants(), changed([("bag", "SpaceBar"), ("jump", "Tab")]));
    // Its own key again changes nothing, but is used up.
    p.click("Bag");
    assert!(p.menus.pressed("SpaceBar"));
    assert_eq!(p.menus.wants(), vec![]);
    // Whatever is pressed, no two actions ever have the same key and none is lost.
    let mut keys = some_keys().names;
    p.menus.set(Default::default(), some_keys());
    p.rest();
    let pool = ["Tab", "SpaceBar", "LeftShift", "K", "One", "Escape", "RightMouseButton"];
    for turn in 0..200_usize {
        p.click(["Bag", "Jump", "Run"][turn % 3]);
        p.menus.pressed(pool[turn * turn % 11 % pool.len()]);
        for want in p.menus.wants() {
            let Want::Keys(new) = want else { panic!("{want:?}") };
            keys.extend(new);
        }
        let different: std::collections::BTreeSet<_> = keys.values().collect();
        assert_eq!((keys.len(), different.len()), (4, 4), "turn {turn}: {keys:?}");
        assert_eq!(keys["menu"], "Escape");
        // The answer of the engine ends the waiting, also after a key that can't be had.
        p.menus.set(Default::default(), Keys { names: keys.clone(), ..some_keys() });
        p.rest();
    }
}

#[test]
fn some_keys_stay_what_they_are() {
    let mut p = Player::new();
    p.menus.set(Default::default(), Keys { names: Default::default(), ..some_keys() });
    p.open(Screen::Settings);
    assert!(p.menus.place_of("Bag").is_none(), "nobody would carry it out");
    assert!(p.menus.place_of("Usual keys").is_none());

    p.menus.set(Default::default(), some_keys());
    p.rest();
    assert!(p.menus.place_of("Close, or").is_none(), "Escape stays");
    assert!(!p.menus.change_key("menu"));
    // A number takes something in hand. It goes on waiting for a better one.
    p.click("Bag");
    assert!(p.menus.pressed("One"));
    assert_eq!(p.menus.wants(), vec![]);
    assert!(p.menus.pressed("K"));
    assert_eq!(p.menus.wants(), changed([("bag", "K")]));

    // Escape keeps the old key, and only the next one closes.
    p.click("Bag");
    assert!(!p.menus.pressed("Escape"), "the menus see it themselves");
    p.frame(vec![escape()]);
    assert!(p.menus.is_open());
    assert!(!p.menus.pressed("K"), "nothing waits any more");
    p.click("Usual keys");
    assert_eq!(p.menus.wants(), vec![Want::UsualKeys]);
    p.click("Bag");
    p.menus.close();
    assert!(!p.menus.pressed("K"), "closed is over");
    p.open(Screen::Settings);
    assert!(!p.menus.pressed("K"));
    p.frame(vec![escape()]);
    assert!(!p.menus.is_open());
    assert_eq!(p.menus.wants(), vec![]);
}

#[test]
fn everything_stays_in_sight_at_every_size_of_text() {
    let mut p = Player::new();
    for (size, text) in [([1280, 720], 115), ([1280, 720], 80), ([1024, 768], 115), ([2560, 1080], 115)] {
        p.size = size;
        p.menus.settings.insert("text".into(), json!(text));
        for (screen, words) in [
            (Screen::Build, vec!["Close", "Walls"]),
            (Screen::Planner, vec!["Close", "Check a line"]),
            (Screen::Bag, vec!["Close", "Make once"]),
            (Screen::Chest(126), vec!["Close", "Take all", "Store what"]),
            (Screen::Machine(101), vec!["Close", "Switch off", "speed", "Tool"]),
            (Screen::Settings, vec!["Close", "Leave", "Size of text"]),
            (Screen::Stage, vec!["Close"]),
            (Screen::Health, vec!["Close"]),
            (Screen::Notebook, vec!["Close"]),
        ] {
            p.open(screen);
            let points = p.menus.points();
            let seen = egui::Rect::from_min_size(Pos2::ZERO, points);
            for word in words {
                let on = p.menus.place_of(word).unwrap_or_else(|| panic!("{word} on {screen:?} at {text}"));
                assert!(seen.contains_rect(on), "{word} on {screen:?} at {size:?}, {text}%: {on:?} in {points:?}");
            }
        }
    }
}

#[test]
fn settings_change_at_once_and_show_only_what_works() {
    let mut p = Player::new();
    p.menus.settings.insert("view".into(), json!(94));
    p.menus.settings.insert("upside_down".into(), json!(false));
    p.menus.play.keys.insert("bag".into(), "I".into());
    p.open(Screen::Settings);
    assert!(p.menus.place_of("Mouse speed").is_none(), "nobody passed it in");
    p.click("Turn mouse");
    assert_eq!(p.menus.wants(), vec![Want::Set { what: "upside_down".into(), to: json!(true) }]);
    assert!(p.menus.is_open());

    let bar = p.menus.place_of("Width of view").unwrap();
    p.mouse(bar.right_center(), true);
    // On beyond the end, still held.
    p.frame(vec![Event::PointerMoved(bar.right_center() + egui::vec2(200.0, 0.0))]);
    p.mouse(bar.right_center(), false);
    assert_eq!(p.menus.wants().last(), Some(&Want::Set { what: "view".into(), to: json!(120.0) }));

    // The keyboard reaches it too.
    let press =
        |key| Event::Key { key, physical_key: None, pressed: true, repeat: false, modifiers: Default::default() };
    // First "Close", then the first bar.
    for key in [Key::Tab, Key::Tab, Key::ArrowLeft] {
        p.frame(vec![press(key)]);
        p.rest();
    }
    assert_eq!(p.menus.wants(), vec![Want::Set { what: "view".into(), to: json!(119.0) }]);

    p.click("Leave the game");
    assert_eq!(p.menus.wants(), vec![Want::Leave]);
}

#[test]
fn a_member_agrees_to_the_raid_hour_and_takes_it_back() {
    let mut p = Player::in_game("raid");
    p.open(Screen::Raid);
    let agrees = |p: &Player| p.door.ask(&json!({"ask": "raid"}))["members"][0]["agrees"].clone();
    p.click("Agree");
    assert_eq!(agrees(&p), true);
    p.click("Take it back");
    assert_eq!(agrees(&p), false);
    p.door.0.game.raid.refused = "stage".into();
    p.open(Screen::Raid);
    assert!(p.menus.place_of("Agree").is_none(), "a team that may not sign up has no button");
    p.click("The last raid hour");
    p.click("Next raid hour");
    p.click("Close");
    assert!(!p.menus.is_open());
}

#[test]
fn walls_are_fed_from_the_bag() {
    let mut p = Player::in_game("raid");
    p.open(Screen::WallStore(301));
    let brick = |p: &Player| p.door.ask(&json!({"ask": "wall_store", "entity": 301}))["eats"][0].clone();
    assert_eq!((brick(&p)["inside"].clone(), brick(&p)["carried"].clone()), (json!(340), json!(100)));
    p.click("Put in");
    assert_eq!((brick(&p)["inside"].clone(), brick(&p)["carried"].clone()), (json!(440), json!(0)));
    p.click("Look inside");
    assert!(p.menus.place_of("Take all").is_some(), "the store opens as a chest");
}
