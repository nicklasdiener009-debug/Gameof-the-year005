//! What a player can show with their body: eight cards low on the screen, so that the world stays in sight.
//! A press or the card's number shows it to everybody around, and the page is gone. Above them stands who
//! spoke lately: a press mutes them, and another one lets them speak again.

use crate::kit::*;
use crate::look::*;
use crate::Next;
use egui::{pos2, vec2, Align2, Key, Rect, Ui};
use serde_json::{json, Value};

/// In the order of `ff_protocol::EMOTES`.
const ALL: [&str; 8] = ["wave", "beckon", "cheer", "clap", "nod", "shake_head", "bow", "dance"];
const KEYS: [Key; 8] = [Key::Num1, Key::Num2, Key::Num3, Key::Num4, Key::Num5, Key::Num6, Key::Num7, Key::Num8];
const CARD: egui::Vec2 = vec2(152.0, 46.0);
const GAP: f32 = 8.0;

/// Those who spoke lately, and how wide each one's button is.
const HEARD: usize = 3;
const NAME: f32 = 132.0;
const ROW: f32 = 46.0;

/// `talk`: as in the chat, for its `speakers`.
pub fn show(ui: &mut Ui, kit: &Kit, talk: &Value) -> Next {
    let screen = ui.ctx().content_rect();
    let speakers = list(&talk["speakers"]);
    let above = if speakers.is_empty() { 0.0 } else { ROW };
    let size = vec2(4.0 * CARD.x + 5.0 * GAP + 16.0, 2.0 * CARD.y + 3.0 * GAP + 46.0 + above);
    let place = Rect::from_min_size(pos2(screen.center().x - size.x / 2.0, screen.bottom() - 120.0 - size.y), size);
    kit.look.plate(ui.painter(), "leaf", place);
    let head = place.min + vec2(16.0, 10.0);
    kit.write(ui.painter(), head, Align2::LEFT_TOP, &kit.say("gestures.title"), BIG, HEAD, Weight::Title);
    let mut mute = None;
    if above > 0.0 {
        let row = Rect::from_min_size(pos2(place.left() + 16.0, place.bottom() - ROW - 4.0), vec2(size.x - 32.0, 34.0));
        kit.write(
            ui.painter(),
            row.left_center(),
            Align2::LEFT_CENTER,
            &kit.say("gestures.heard"),
            SMALL,
            SOFT,
            Weight::Regular,
        );
        for (n, who) in speakers.iter().take(HEARD).enumerate() {
            let right = row.right() - n as f32 * (NAME + GAP);
            let on = Rect::from_min_max(pos2(right - NAME, row.top()), pos2(right, row.bottom()));
            let muted = yes(&who["muted"]);
            if kit.card(ui, on, ui.scope_id().with(("mute", n)), text_of(&who["shown"]), Card::Plain).clicked() {
                mute = Some(json!({"do": "mute", "name": who["name"], "yes": !muted}));
            }
            let p = ui.painter().with_clip_rect(on.shrink(4.0));
            let ink = if muted { SOFT } else { TEXT };
            let at = pos2(on.left() + 12.0, on.center().y);
            let wide = kit.write(&p, at, Align2::LEFT_CENTER, text_of(&who["shown"]), SMALL, ink, Weight::Medium);
            if muted {
                p.hline(at.x..=at.x + wide, at.y + 1.0, egui::Stroke::new(1.5, BAD));
            }
        }
    }
    if let Some(wish) = mute {
        return Next::Wish(wish);
    }
    let mut chosen = KEYS.iter().position(|key| ui.input(|i| i.key_pressed(*key)));
    for (n, name) in ALL.iter().enumerate() {
        let step = vec2((n % 4) as f32 * (CARD.x + GAP), (n / 4) as f32 * (CARD.y + GAP));
        let on = Rect::from_min_size(place.min + vec2(GAP + 8.0, 42.0 + GAP) + step, CARD);
        let words = kit.say(&format!("gestures.{name}"));
        if kit.card(ui, on, ui.scope_id().with(name), &words, Card::Plain).clicked() {
            chosen = Some(n);
        }
        let (p, y) = (ui.painter(), on.center().y);
        kit.write(p, pos2(on.left() + 12.0, y), Align2::LEFT_CENTER, &format!("{}", n + 1), BODY, GOLD, Weight::Bold);
        kit.write(p, pos2(on.left() + 32.0, y), Align2::LEFT_CENTER, &words, BODY, TEXT, Weight::Medium);
    }
    if let Some(n) = chosen {
        return Next::Done(json!({"do": "emote", "kind": n + 1}));
    }
    let beside =
        ui.input(|i| i.pointer.primary_clicked() && i.pointer.interact_pos().is_some_and(|at| !place.contains(at)));
    if beside {
        Next::Close
    } else {
        Next::Stay
    }
}
