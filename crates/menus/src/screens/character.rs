//! The character: how one looks, which others see, and how strong one is now.

use crate::kit::*;
use crate::look::*;
use crate::{Door, Next, Screen};
use egui::{pos2, vec2, Align2, Color32, CornerRadius, Rect, Sense, Stroke, StrokeKind, Ui};
use serde_json::{json, Value};

/// The colours to choose from, in the order of `ff_api::Look`. `FFPeople` in the engine paints
/// with the same ones; the first of each list is the model as it was painted.
const SKIN: [u32; 5] = [0xC08A68, 0xD9A98A, 0xA8704C, 0x7E4F35, 0x57372A];
const HAIR: [u32; 6] = [0x4A3322, 0x1C1712, 0x8A5A2B, 0xC9A45C, 0x7B2E1B, 0xA9A49B];
const DYE: [u32; 6] = [0x8A7A5C, 0x6E2A22, 0x2E4A63, 0x3F5A34, 0x8C6A24, 0x4A3550];
const SWATCH: f32 = 44.0;

#[derive(Default)]
pub struct Character {
    look: [u8; 4],
    /// Chosen here and not yet heard back, so that a quick second choice keeps the first.
    wished: Option<[u8; 4]>,
    parts: Value,
}

impl Character {
    pub fn refresh(&mut self, door: &dyn Door) {
        let answer = door.ask(&json!({"ask": "character"}));
        let told = std::array::from_fn(|i| answer["look"][i].as_u64().unwrap_or(0) as u8);
        if self.wished == Some(told) {
            self.wished = None;
        }
        self.look = self.wished.unwrap_or(told);
        self.parts = door.ask(&json!({"ask": "body"}))["parts"].take();
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("character.title"), vec2(940.0, 640.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let side = cut_right(&mut room, 400.0);
        if let Some(look) = self.choices(ui, kit, room) {
            (self.look, self.wished) = (look, Some(look));
            next = Next::Wish(json!({"do": "look", "look": look}));
        }
        if self.strengths(ui, kit, side) {
            next = Next::Open(Screen::Health);
        }
        next
    }

    /// The rows of choices. Gives the whole new look when one was pressed.
    fn choices(&self, ui: &mut Ui, kit: &Kit, room: Rect) -> Option<[u8; 4]> {
        let p = ui.painter().clone();
        let at = room.min;
        kit.write(&p, at, Align2::LEFT_TOP, &kit.say("character.look"), 22.0, HEAD, Weight::Title);
        kit.write_in(
            &p,
            at + vec2(0.0, 30.0),
            room.width() - 20.0,
            &kit.say("character.about"),
            BODY,
            SOFT,
            Weight::Regular,
        );
        let mut chosen = None;
        let rows: [(&str, usize, &[u32]); 3] = [("skin", 0, &SKIN), ("hair", 1, &HAIR), ("dye", 3, &DYE)];
        let mut y = at.y + 96.0;
        for (name, field, colours) in rows {
            let label = kit.say(&format!("character.{name}"));
            kit.write(&p, pos2(at.x, y), Align2::LEFT_TOP, &label, BODY, TEXT, Weight::Bold);
            for (i, colour) in colours.iter().enumerate() {
                let on = Rect::from_min_size(pos2(at.x + i as f32 * (SWATCH + 10.0), y + 26.0), vec2(SWATCH, SWATCH));
                let r = ui.interact(on, ui.scope_id().with((name, i)), Sense::click());
                let words = format!("{label} {}", i + 1);
                kit.speak(&r, &words, true);
                let fill = rgb(*colour);
                p.rect_filled(on, CornerRadius::same(8), fill);
                let line = if self.look[field] == i as u8 {
                    Stroke::new(3.0, GOLD)
                } else {
                    Stroke::new(1.0, if r.hovered() { TEXT } else { Color32::BLACK })
                };
                p.rect_stroke(on, CornerRadius::same(8), line, StrokeKind::Outside);
                if r.clicked() {
                    let mut look = self.look;
                    look[field] = i as u8;
                    chosen = Some(look);
                }
            }
            y += 96.0;
        }
        kit.write(&p, pos2(at.x, y), Align2::LEFT_TOP, &kit.say("character.head"), BODY, TEXT, Weight::Bold);
        for (i, name) in ["character.full", "character.bare"].into_iter().enumerate() {
            let on = Rect::from_min_size(pos2(at.x + i as f32 * 140.0, y + 26.0), vec2(130.0, 38.0));
            let kind = if self.look[2] == i as u8 { Kind::Main } else { Kind::Plain };
            if kit.button_at(ui, on, &kit.say(name), kind, true).clicked() {
                let mut look = self.look;
                look[2] = i as u8;
                chosen = Some(look);
            }
        }
        chosen
    }

    /// Life and armour of every part of the body. True when the health screen is asked for.
    fn strengths(&self, ui: &mut Ui, kit: &Kit, place: Rect) -> bool {
        let room = kit.hollow(ui.painter(), place);
        let p = ui.painter().clone();
        kit.write(&p, room.min, Align2::LEFT_TOP, &kit.say("character.strengths"), 22.0, HEAD, Weight::Title);
        let mut y = room.top() + 38.0;
        for part in list(&self.parts) {
            let name = kit.say(&format!("health.part.{}", text_of(&part["id"])));
            let armour = match text_of(&part["armour"]) {
                "" => kit.say("character.no_armour"),
                item => kit.words.name("item", item),
            };
            let points = kit.words.have_of_need(num(&part["health"]), num(&part["most"]));
            kit.write(&p, pos2(room.left(), y), Align2::LEFT_TOP, &name, BODY, TEXT, Weight::Bold);
            kit.write(&p, pos2(room.right(), y), Align2::RIGHT_TOP, &points, BODY, TEXT, Weight::Medium);
            kit.write(&p, pos2(room.left(), y + 20.0), Align2::LEFT_TOP, &armour, SMALL, SOFT, Weight::Regular);
            y += 46.0;
        }
        kit.write_in(
            &p,
            pos2(room.left(), y + 6.0),
            room.width(),
            &kit.say("character.how"),
            SMALL,
            SOFT,
            Weight::Regular,
        );
        let button = Rect::from_min_size(room.left_bottom() - vec2(0.0, 40.0), vec2(room.width(), 40.0));
        kit.button_at(ui, button, &kit.say("character.health"), Kind::Plain, true).clicked()
    }
}
