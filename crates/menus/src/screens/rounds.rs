//! The rounds of horse carts, rail carts and barges, as seen from one of their yards.

use crate::kit::*;
use crate::look::*;
use crate::Next;
use egui::{vec2, Ui};
use serde_json::{json, Value};

/// What the rounds of this yard are called.
pub fn title(rounds: &Value) -> &'static str {
    match text_of(&rounds["way"]) {
        "rail" => "rounds.title.rail",
        "water" => "rounds.title.water",
        _ => "rounds.title",
    }
}

/// `yard` is the one the player stands at. Returns the wish, and whether to go back to the chest.
pub fn show(ui: &mut Ui, kit: &Kit, yard: u64, rounds: &Value) -> (Next, bool) {
    let w = kit.window(ui, &kit.say(title(rounds)), vec2(940.0, 600.0));
    let mut next = if w.closed { Next::Close } else { Next::Stay };
    let mut room = w.room;
    let head = cut_top(&mut room, 40.0);
    let back = egui::Rect::from_min_size(head.min, vec2(96.0, 34.0));
    let left = kit.button_at(ui, back, &kit.say("machine.back"), Kind::Plain, true).clicked();
    // Which way a yard lies and how far: nothing else tells two of them apart.
    let place = |y: &Value| {
        let toward = kit.say(&format!("rounds.toward.{}", text_of(&y["toward"])));
        kit.words.with("rounds.yard", &[("meters", &kit.words.number(num(&y["meters"]), 0)), ("toward", &toward)])
    };
    scrolled(ui, room, "rounds", |ui| {
        let routes = list(&rounds["routes"]);
        if routes.is_empty() {
            kit.text(ui, kit.say("rounds.none"), BODY, SOFT, Weight::Regular);
        }
        for (n, route) in routes.iter().enumerate() {
            let number = (n + 1).to_string();
            let carts = kit.words.number(num(&route["carts"]), 0);
            kit.heading(ui, &kit.words.with("rounds.round", &[("n", &number), ("carts", &carts)]));
            for stop in list(&route["stops"]) {
                let at = if yes(&stop["here"]) { kit.say("rounds.here") } else { place(stop) };
                let key = if yes(&stop["load"]) { "rounds.loads" } else { "rounds.unloads" };
                kit.text(ui, kit.words.with(key, &[("yard", &at)]), BODY, TEXT, Weight::Regular);
            }
            ui.push_id(n, |ui| {
                ui.horizontal(|ui| {
                    for kind in list(&rounds["kinds"]).iter().map(text_of) {
                        let name = kit.words.name("transport", kind);
                        let label = kit.words.with("rounds.add", &[("cart", &name)]);
                        let button = kit.button(ui, &label, Kind::Main, true, vec2(220.0, 34.0));
                        kit.speak(&button, &format!("{number}: {label}"), true);
                        if button.clicked() {
                            next = Next::Wish(json!({"do": "add_cart", "route": route["route"], "kind": kind}));
                        }
                    }
                    // While carts drive it, it stays as it is.
                    let free = num(&route["carts"]) == 0.0;
                    let label = kit.say("rounds.end");
                    let button = kit.button(ui, &label, Kind::Plain, free, vec2(150.0, 34.0));
                    kit.speak(&button, &format!("{number}: {label}"), free);
                    if button.clicked() {
                        next = Next::Wish(json!({"do": "end_round", "route": route["route"]}));
                    }
                });
            });
            ui.add_space(8.0);
        }
        kit.heading(ui, &kit.say("rounds.new"));
        let yards = list(&rounds["yards"]);
        if yards.is_empty() {
            kit.text(ui, kit.say("rounds.no_yard"), BODY, SOFT, Weight::Regular);
        }
        for other in yards {
            let label = kit.words.with("rounds.to", &[("yard", &place(other))]);
            if kit.button(ui, &label, Kind::Plain, true, vec2(420.0, 34.0)).clicked() {
                next = Next::Wish(json!({"do": "new_round", "entity": yard, "to": other["yard"]}));
            }
        }
    });
    (next, left)
}
