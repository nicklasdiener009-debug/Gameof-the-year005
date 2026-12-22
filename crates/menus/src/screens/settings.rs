//! How the player likes to look around, and which key does what. The values belong to whoever
//! shows the game: it passes in what it has, and hears of each change at once. What it doesn't
//! pass in isn't shown, so nothing here can be moved in vain.

use crate::kit::*;
use crate::look::*;
use crate::{Next, Play, Want};
use egui::{vec2, Align2, Key, Rect, Sense, Stroke, Ui, Vec2};
use serde_json::{json, Map, Value};

/// One thing to set. Without a range it is on or off.
struct Knob {
    name: &'static str,
    range: Option<Range>,
}

struct Range {
    low: f64,
    high: f64,
    step: f64,
    /// The text that the number stands in.
    unit: &'static str,
}

const fn range(name: &'static str, low: f64, high: f64, step: f64, unit: &'static str) -> Knob {
    Knob { name, range: Some(Range { low, high, step, unit }) }
}

/// The headlines on the left with what stands under them.
const KNOBS: [(&str, &[Knob]); 2] = [
    (
        "settings.look",
        &[
            range("view", 70.0, 120.0, 1.0, "settings.degrees"),
            range("mouse", 20.0, 400.0, 5.0, "settings.percent"),
            Knob { name: "upside_down", range: None },
        ],
    ),
    ("settings.calm", &[range("camera", 0.0, 100.0, 5.0, "settings.percent")]),
];

/// The headlines on the right with the actions under them.
const KEYS: [(&str, &[&str]); 3] = [
    (
        "settings.keys_walk",
        &["move_forward", "move_left", "move_back", "move_right", "jump", "sprint", "camera_motion"],
    ),
    (
        "settings.keys_build",
        &[
            "build_menu",
            "build_place",
            "build_cancel",
            "build_rotate",
            "build_grid",
            "build_lock",
            "build_raise",
            "build_lower",
            "build_pick",
            "build_remove",
            "build_many",
        ],
    ),
    ("settings.keys_open", &["interact", "bag", "planner", "stage", "health", "help", "menu"]),
];

pub fn show(ui: &mut Ui, kit: &Kit, values: &mut Map<String, Value>, play: &Play) -> Next {
    let w = kit.window(ui, &kit.say("settings.title"), vec2(960.0, 620.0));
    let mut room = w.room;
    let mut left = cut_left(&mut room, 400.0);
    left.max.x -= 24.0;
    let mut foot = cut_bottom(&mut left, 40.0);
    foot.max.x = foot.min.x + 190.0;
    let mut next = if w.closed { Next::Close } else { Next::Stay };
    inside(ui, left, "knobs", |ui| {
        for (headline, knobs) in KNOBS {
            if !knobs.iter().any(|k| values.contains_key(k.name)) {
                continue;
            }
            kit.heading(ui, &kit.say(headline));
            for knob in knobs {
                let Some(now) = values.get_mut(knob.name) else { continue };
                if turn(ui, kit, knob, now) {
                    next = Next::Want(Want::Set { what: knob.name.into(), to: now.clone() });
                }
            }
            ui.add_space(12.0);
        }
    });
    if kit.button_at(ui, foot, &kit.say("settings.leave"), Kind::Plain, true).clicked() {
        next = Next::Want(Want::Leave);
    }
    ui.painter().vline(room.left(), room.y_range(), Stroke::new(1.0, SOFT.gamma_multiply(0.3)));
    room.min.x += 24.0;
    scrolled(ui, room, "keys", |ui| {
        ui.spacing_mut().item_spacing.y = 2.0;
        for (headline, actions) in KEYS {
            if !actions.iter().any(|a| play.keys.contains_key(*a)) {
                continue;
            }
            kit.heading(ui, &kit.say(headline));
            ui.spacing_mut().item_spacing.y = 2.0;
            for action in actions {
                let Some(key) = play.keys.get(*action) else { continue };
                let (on, _) = ui.allocate_exact_size(vec2(ui.available_width() - 14.0, 27.0), Sense::hover());
                let words = kit.say(&format!("settings.key.{action}"));
                let p = ui.painter();
                kit.write(p, on.left_center(), Align2::LEFT_CENTER, &words, BODY, TEXT, Weight::Regular);
                kit.write(p, on.right_center(), Align2::RIGHT_CENTER, key, BODY, HEAD, Weight::Bold);
            }
            ui.add_space(10.0);
        }
    });
    next
}

/// Shows one knob, and says whether it was turned.
fn turn(ui: &mut Ui, kit: &Kit, knob: &Knob, now: &mut Value) -> bool {
    let words = kit.say(&format!("settings.{}", knob.name));
    let Some(range) = &knob.range else {
        let on = yes(now);
        let clicked = kit.check(ui, &words, on).clicked();
        if clicked {
            *now = json!(!on);
        }
        return clicked;
    };
    let old = num(now);
    let (on, r) = ui.allocate_exact_size(vec2(ui.available_width(), 52.0), Sense::click_and_drag());
    let track = Rect::from_min_max(on.left_bottom() - vec2(0.0, 22.0), on.right_bottom() - vec2(0.0, 12.0));
    // The middle of the grip stays on the track.
    let rail = track.shrink2(vec2(9.0, 0.0));
    let mut new = old;
    if let Some(at) = r.interact_pointer_pos().filter(|_| r.is_pointer_button_down_on()) {
        let part = f64::from(((at.x - rail.left()) / rail.width()).clamp(0.0, 1.0));
        new = range.low + part * (range.high - range.low);
    }
    if r.has_focus() {
        let arrows = egui::EventFilter { horizontal_arrows: true, ..Default::default() };
        ui.memory_mut(|m| m.set_focus_lock_filter(r.id, arrows));
        let steps = ui.input(|i| i.num_presses(Key::ArrowRight) as f64 - i.num_presses(Key::ArrowLeft) as f64);
        new += steps * range.step;
    }
    if new != old {
        new = ((new / range.step).round() * range.step).clamp(range.low, range.high);
    }
    let p = ui.painter();
    let near = r.hovered() || r.has_focus() || r.is_pointer_button_down_on();
    kit.write(p, on.min + vec2(0.0, 12.0), Align2::LEFT_CENTER, &words, BODY, TEXT, Weight::Regular);
    let number = kit.words.with(range.unit, &[("n", &kit.words.number(new, 0))]);
    kit.write(p, on.right_top() + vec2(0.0, 12.0), Align2::RIGHT_CENTER, &number, BODY, HEAD, Weight::Bold);
    let part = (((new - range.low) / (range.high - range.low)) as f32).clamp(0.0, 1.0);
    let x = rail.left() + part * rail.width();
    kit.bar(p, track, (x - track.left()) / track.width(), EMBER);
    let grip = Rect::from_center_size(egui::pos2(x, track.center().y), Vec2::new(10.0, 20.0));
    p.rect_filled(grip.expand(1.5), 3.0, COAL);
    p.rect_filled(grip, 2.0, if near { GOLD } else { HEAD });
    kit.speak(&r, &words, true);
    if new != old {
        *now = json!(new);
    }
    new != old
}
