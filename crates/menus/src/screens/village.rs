//! What the villages make for a small team, as seen from one of its chests.

use super::start::field;
use crate::kit::*;
use crate::look::*;
use crate::Next;
use egui::{vec2, Rect, Ui};
use serde_json::{json, Value};

const ROW: f32 = 46.0;

/// A line with the good and one button. Returns whether the button was pressed.
fn row(ui: &mut Ui, kit: &Kit, item: &str, words: &str, button: Option<(&str, Kind, bool)>) -> bool {
    let mut pressed = false;
    ui.horizontal(|ui| {
        kit.icon(ui, &format!("item.{item}"), ROW - 8.0);
        let name = kit.words.name("item", item);
        let (place, _) = ui.allocate_exact_size(vec2(ui.available_width() - 250.0, ROW), egui::Sense::hover());
        kit.write_in(ui.painter(), place.min + vec2(4.0, 4.0), place.width(), &name, BODY, TEXT, Weight::Medium);
        kit.write_in(ui.painter(), place.min + vec2(4.0, 24.0), place.width(), words, SMALL, SOFT, Weight::Regular);
        if let Some((key, kind, on)) = button {
            let label = kit.say(key);
            let button = kit.button(ui, &label, kind, on, vec2(220.0, 34.0));
            kit.speak(&button, &format!("{name}: {label}"), on);
            pressed = button.clicked();
        }
    });
    pressed
}

/// `chest` is the one the player stands at. Returns the wish, and whether to go back to the chest.
pub fn show(ui: &mut Ui, kit: &Kit, chest: u64, village: &Value, search: &mut String) -> (Next, bool) {
    let w = kit.window(ui, &kit.say("village.title"), vec2(940.0, 640.0));
    let mut next = if w.closed { Next::Close } else { Next::Stay };
    let mut room = w.room;
    let head = cut_top(&mut room, 42.0);
    let back = Rect::from_min_size(head.min, vec2(96.0, 34.0));
    let left = kit.button_at(ui, back, &kit.say("machine.back"), Kind::Plain, true).clicked();
    let place = Rect::from_min_size(head.right_top() - vec2(280.0, 0.0), vec2(280.0, 34.0));
    field(ui, kit, place, search, "village.search", 30);

    let number = |v: &Value| kit.words.number(num(v), 0);
    let ask = |item: &Value| Next::Wish(json!({"do": "ask_village", "entity": chest, "item": item}));
    let goods = list(&village["goods"]);
    let here = goods.iter().any(|g| yes(&g["here"]));
    let free = num(&village["free"]) > 0.0;
    scrolled(ui, room, "village", |ui| {
        kit.text(ui, kit.say("village.about"), BODY, TEXT, Weight::Regular);
        let used = [("n", kit.words.number(goods.len() as f64, 0)), ("most", number(&village["most"]))];
        let used = [(used[0].0, used[0].1.as_str()), (used[1].0, used[1].1.as_str())];
        kit.heading(ui, &kit.words.with("village.used", &used));
        if num(&village["next_in"]) > 0.0 {
            let words = kit.words.with("village.next", &[("n", &number(&village["next_in"]))]);
            kit.text(ui, words, BODY, SOFT, Weight::Regular);
        }
        for rest in list(&village["rests"]) {
            let words = kit.words.with("village.rests", &[("minutes", &number(rest))]);
            kit.text(ui, words, BODY, SOFT, Weight::Regular);
        }
        for good in goods {
            let item = text_of(&good["item"]);
            let key = match (yes(&good["waits"]), yes(&good["here"])) {
                (true, _) => "village.waits",
                (_, true) => "village.here",
                _ => "village.elsewhere",
            };
            let gaps = [("rate", number(&good["per_min"])), ("stacks", number(&village["stacks"]))];
            let gaps = [(gaps[0].0, gaps[0].1.as_str()), (gaps[1].0, gaps[1].1.as_str())];
            let words = kit.words.with(key, &gaps);
            if yes(&good["here"]) {
                if row(ui, kit, item, &words, Some(("village.stop", Kind::Plain, true))) {
                    next = ask(&json!(""));
                }
                let words = kit.words.with("village.stop_costs", &[("minutes", &number(&village["rest_min"]))]);
                kit.text(ui, words, SMALL, SOFT, Weight::Regular);
            } else if row(ui, kit, item, &words, Some(("village.move", Kind::Plain, !here))) {
                next = ask(&good["item"]);
            }
        }
        kit.heading(ui, &kit.say("village.choose"));
        if here || !free {
            let why = if here { "village.one_each" } else { "village.none_free" };
            kit.text(ui, kit.say(why), BODY, SOFT, Weight::Regular);
        }
        let wanted = search.trim().to_lowercase();
        for choice in list(&village["choices"]) {
            let item = text_of(&choice["item"]);
            if !kit.words.name("item", item).to_lowercase().contains(&wanted) {
                continue;
            }
            let steps = num(&choice["steps"]);
            let key = if steps == 1.0 { "village.spares_one" } else { "village.spares" };
            let (steps, rate) = (number(&choice["steps"]), number(&choice["per_min"]));
            let words = kit.words.with(key, &[("n", &steps), ("rate", &rate)]);
            if row(ui, kit, item, &words, Some(("village.bring", Kind::Main, free && !here))) {
                next = ask(&choice["item"]);
            }
        }
    });
    (next, left)
}
