//! The character: how one looks, which others see, and how strong one is now.

use crate::figure::{DYE, SKIN};
use crate::kit::*;
use crate::look::*;
use crate::{Door, Next};
use egui::{pos2, vec2, Align2, Color32, CornerRadius, Rect, Sense, Stroke, StrokeKind, Ui, Vec2};
use serde_json::{json, Value};

const SWATCH: f32 = 44.0;

#[derive(Default)]
pub struct Character {
    look: [u8; 3],
    /// Chosen here and not yet heard back, so that a quick second choice keeps the first.
    wished: Option<[u8; 3]>,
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
        let w = kit.window(ui, &kit.say("character.title"), vec2(1140.0, 676.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let whole = room.width();
        let figure = cut_left(&mut room, whole * 0.36);
        room.min.x += 24.0;
        let side = cut_right(&mut room, whole * 0.27);
        kit.look.plate(ui.painter(), "sunk", figure);
        let on = kit.look.figure.place(figure.shrink(10.0));
        crate::fine::glow(ui.painter(), on.center(), on.size() * 0.62, GOLD.gamma_multiply(0.16));
        kit.look.figure.paint(ui.painter(), on, self.look, [0; 3], 1.0);
        if let Some(look) = self.choices(ui, kit, room) {
            (self.look, self.wished) = (look, Some(look));
            next = Next::Wish(json!({"do": "look", "look": look}));
        }
        self.strengths(ui, kit, side);
        next
    }

    /// The rows of choices. Gives the whole new look when one was pressed.
    fn choices(&self, ui: &mut Ui, kit: &Kit, room: Rect) -> Option<[u8; 3]> {
        let p = ui.painter().clone();
        let at = room.min;
        kit.write(&p, at, Align2::LEFT_TOP, &kit.say("character.look"), 22.0, HEAD, Weight::Title);
        let about = p.layout(kit.say("character.about"), Weight::Regular.font(BODY), SOFT, room.width() - 20.0);
        p.galley(at + vec2(0.0, 30.0), about, SOFT);
        let mut chosen = None;
        let rows: [(&str, usize, &[u32]); 2] = [("skin", 0, &SKIN), ("dye", 2, &DYE)];
        let mut y = at.y + 96.0;
        let step = (SWATCH + 10.0).min((room.width() - 16.0) / DYE.len() as f32);
        for (name, field, colours) in rows {
            let label = kit.say(&format!("character.{name}"));
            kit.write(&p, pos2(at.x, y), Align2::LEFT_TOP, &label, BODY, TEXT, Weight::Bold);
            for (i, colour) in colours.iter().enumerate() {
                let on = Rect::from_min_size(pos2(at.x + i as f32 * step, y + 26.0), Vec2::splat(step - 10.0));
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
        for (i, name) in ["character.cap", "character.bare"].into_iter().enumerate() {
            let on = Rect::from_min_size(pos2(at.x + i as f32 * 140.0, y + 26.0), vec2(130.0, 38.0));
            let kind = if self.look[1] == i as u8 { Kind::Main } else { Kind::Plain };
            if kit.button_at(ui, on, &kit.say(name), kind, true).clicked() {
                let mut look = self.look;
                look[1] = i as u8;
                chosen = Some(look);
            }
        }
        chosen
    }

    /// Life and armour of every part of the body.
    fn strengths(&self, ui: &mut Ui, kit: &Kit, place: Rect) {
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
        let how = p.layout(kit.say("character.how"), Weight::Regular.font(SMALL), SOFT, room.width());
        p.galley(pos2(room.left(), y + 6.0), how, SOFT);
    }
}
