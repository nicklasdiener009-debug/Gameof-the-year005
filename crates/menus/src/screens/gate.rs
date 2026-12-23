//! The Expedition Gate: what goes along, who is ready, and setting off.

use crate::kit::*;
use crate::look::*;
use crate::Next;
use egui::{vec2, Color32, Sense, Ui};
use serde_json::{json, Value};
use std::collections::BTreeMap;

/// `carried` is the whole bag: all of it goes along.
pub fn show(ui: &mut Ui, kit: &Kit, gate: &Value, carried: &BTreeMap<String, f64>) -> Next {
    let w = kit.window(ui, &kit.words.name("machine", "expedition_gate"), vec2(940.0, 640.0));
    let mut next = if w.closed { Next::Close } else { Next::Stay };
    let mut room = w.room;
    let foot = cut_bottom(&mut room, 44.0);
    let ready = yes(&gate["ready"]);
    let (key, kind) = if ready { ("machine.gate.wait", Kind::Plain) } else { ("machine.gate.ready", Kind::Main) };
    let at = egui::Rect::from_min_size(foot.right_top() - vec2(260.0, 0.0), vec2(260.0, 38.0));
    if kit.button_at(ui, at, &kit.say(key), kind, true).clicked() {
        next = Next::Wish(json!({"do": "set_off", "on": !ready}));
    }
    scrolled(ui, room, "gate", |ui| {
        kit.text(ui, kit.say("machine.gate.risk"), BODY, TEXT, Weight::Regular);
        let why = text_of(&gate["why"]);
        if !why.is_empty() {
            kit.text(ui, kit.say(&format!("machine.gate.why.{why}")), BODY, BAD, Weight::Medium);
        }
        let party = list(&gate["party"]);
        if !party.is_empty() {
            kit.heading(ui, &kit.say("machine.gate.party"));
            for one in party {
                let key = if yes(&one["ready"]) { "machine.gate.is_ready" } else { "machine.gate.not_ready" };
                let words = kit.words.with(key, &[("name", text_of(&one["name"]))]);
                kit.text(ui, words, BODY, TEXT, Weight::Regular);
            }
        }
        kit.heading(ui, &kit.say("machine.gate.bag"));
        if carried.is_empty() {
            kit.text(ui, kit.say("machine.gate.empty"), BODY, SOFT, Weight::Regular);
        }
        for (item, amount) in carried {
            ui.horizontal(|ui| {
                let (icon, _) = ui.allocate_exact_size(egui::Vec2::splat(28.0), Sense::hover());
                kit.draw_icon(ui.painter(), &format!("item.{item}"), icon, Color32::WHITE);
                let n = kit.words.number(*amount, 0);
                let words = format!("{n} × {}", kit.words.name("item", item));
                kit.text(ui, words, BODY, TEXT, Weight::Regular);
            });
        }
    });
    next
}
