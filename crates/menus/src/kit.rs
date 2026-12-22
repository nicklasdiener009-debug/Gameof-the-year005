//! The parts that every screen is made of: words, icons, cards, buttons, bars and windows.

use crate::fine;
use crate::look::*;
use crate::words::Words;
use egui::{
    pos2, vec2, Align, Align2, Color32, Id, Layout, Painter, Pos2, Rect, Response, Sense, Stroke, Ui, UiBuilder, Vec2,
};
use serde_json::Value;

/// Where the graduated rod lies in a window, from its top.
const ROD: f32 = 65.5;
/// Space between things.
pub const GAP: f32 = 8.0;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Plain,
    /// The one thing to do on a screen.
    Main,
}

/// How a card looks, before the pointer comes near.
#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Card {
    Plain,
    Chosen,
    Off,
}

pub struct Kit {
    pub look: Look,
    pub words: Words,
    /// Everything on this frame that can be pressed, by its words.
    pub spoken: std::cell::RefCell<Vec<(String, Rect, bool)>>,
}

/// A number in an answer of the core.
pub fn num(v: &Value) -> f64 {
    v.as_f64().unwrap_or(0.0)
}

pub fn text_of(v: &Value) -> &str {
    v.as_str().unwrap_or("")
}

pub fn list(v: &Value) -> &[Value] {
    v.as_array().map_or(&[], Vec::as_slice)
}

pub fn yes(v: &Value) -> bool {
    v.as_bool().unwrap_or(false)
}

/// The rest of `r` after a strip on one side was cut off, with the usual space in between.
pub fn cut_left(r: &mut Rect, width: f32) -> Rect {
    let strip = Rect::from_min_max(r.min, pos2(r.left() + width, r.bottom()));
    r.min.x += width + 14.0;
    strip
}

pub fn cut_right(r: &mut Rect, width: f32) -> Rect {
    let strip = Rect::from_min_max(pos2(r.right() - width, r.top()), r.max);
    r.max.x -= width + 14.0;
    strip
}

pub fn cut_top(r: &mut Rect, height: f32) -> Rect {
    let strip = Rect::from_min_max(r.min, pos2(r.right(), r.top() + height));
    r.min.y += height + 12.0;
    strip
}

pub fn cut_bottom(r: &mut Rect, height: f32) -> Rect {
    let strip = Rect::from_min_max(pos2(r.left(), r.bottom() - height), r.max);
    r.max.y -= height + 12.0;
    strip
}

/// Puts things into a part of the screen, from top to bottom.
pub fn inside<R>(ui: &mut Ui, on: Rect, name: &str, add: impl FnOnce(&mut Ui) -> R) -> R {
    let builder = UiBuilder::new().id_salt(name).max_rect(on).layout(Layout::top_down(Align::Min));
    ui.scope_builder(builder, add).inner
}

/// The same with a bar at the side when there is more than fits.
pub fn scrolled<R>(ui: &mut Ui, on: Rect, name: &str, add: impl FnOnce(&mut Ui) -> R) -> R {
    inside(ui, on, name, |ui| {
        egui::ScrollArea::vertical().id_salt(name).auto_shrink([false, false]).show(ui, add).inner
    })
}

impl Kit {
    pub fn say(&self, key: &str) -> String {
        self.words.say(key)
    }

    // Words

    /// Words that wrap at the edge.
    pub fn text(&self, ui: &mut Ui, words: impl Into<String>, size: f32, colour: Color32, weight: Weight) -> Response {
        ui.add(egui::Label::new(rich(words, size, colour, weight)).wrap().selectable(false))
    }

    /// One line that ends in dots when there is no room.
    pub fn line(&self, ui: &mut Ui, words: impl Into<String>, size: f32, colour: Color32, weight: Weight) -> Response {
        ui.add(egui::Label::new(rich(words, size, colour, weight)).truncate().selectable(false))
    }

    /// Painted at a place, without a part in the layout. Returns its width.
    pub fn write(
        &self,
        p: &Painter,
        at: Pos2,
        side: Align2,
        words: &str,
        size: f32,
        colour: Color32,
        weight: Weight,
    ) -> f32 {
        // The letters sit a little high in their line.
        let low = if side.y() == Align::Center && weight != Weight::Title { size * 0.09 } else { 0.0 };
        p.text(at + vec2(0.0, low), side, words, weight.font(size), colour).width()
    }

    /// One line painted at a place and cut off at `width`.
    pub fn write_in(&self, p: &Painter, at: Pos2, width: f32, words: &str, size: f32, colour: Color32, weight: Weight) {
        let mut job = egui::text::LayoutJob::simple_singleline(words.to_owned(), weight.font(size), colour);
        job.wrap = egui::text::TextWrapping::truncate_at_width(width);
        let galley = p.layout_job(job);
        p.galley(at, galley, colour);
    }

    pub fn heading(&self, ui: &mut Ui, words: &str) {
        ui.spacing_mut().item_spacing.y = 0.0;
        if self.look.fine.get() {
            self.text(ui, words, 18.0, HEAD, Weight::Bold);
            let (place, _) = ui.allocate_exact_size(vec2(ui.available_width(), 11.0), Sense::hover());
            fine::rod(ui.painter(), place.min + vec2(0.0, 2.0), place.width() - 8.0);
            ui.spacing_mut().item_spacing.y = GAP;
            return;
        }
        self.text(ui, words, BIG, HEAD, Weight::Bold);
        let (place, _) = ui.allocate_exact_size(vec2(ui.available_width(), 10.0), Sense::hover());
        let rule = Rect::from_min_size(place.min - vec2(4.0, 1.0), vec2(132.0, 10.0));
        self.look.plate(ui.painter(), "rule", rule);
        ui.spacing_mut().item_spacing.y = GAP;
    }

    // Icons

    /// The icon of an item without a picture of its own is that of its kind.
    pub fn icon_key(&self, key: &str) -> String {
        if self.look.has_icon(key) || self.look.has_model(key) {
            return key.to_owned();
        }
        let kind = key.strip_prefix("item.").map(|item| format!("category.{}", self.words.category(item)));
        kind.filter(|k| self.look.has_icon(k)).unwrap_or_else(|| "ui.hammer".to_owned())
    }

    pub fn draw_icon(&self, p: &Painter, key: &str, on: Rect, tint: Color32) {
        self.look.icon(p, &self.icon_key(key), on, tint);
    }

    pub fn icon(&self, ui: &mut Ui, key: &str, size: f32) -> Response {
        let (place, response) = ui.allocate_exact_size(Vec2::splat(size), Sense::hover());
        self.draw_icon(ui.painter(), key, place, Color32::WHITE);
        response
    }

    /// An item in a tile, with how much of it there is in the corner.
    pub fn slot(&self, ui: &mut Ui, item: &str, amount: Option<f64>, size: f32, name: &str) -> Response {
        let (place, response) = ui.allocate_exact_size(Vec2::splat(size), Sense::click());
        let p = ui.painter();
        self.look.plate(p, name, place);
        if response.hovered() {
            self.look.glow(p, place.center(), size * 0.7, EMBER.gamma_multiply(0.35));
        }
        self.draw_icon(p, &format!("item.{item}"), place.shrink(size * 0.13), Color32::WHITE);
        if let Some(n) = amount.filter(|n| *n > 0.0) {
            self.count(p, place.right_bottom() - vec2(5.0, 2.0), &self.words.amount(item, n));
        }
        response
    }

    /// A small number that stays readable on a picture.
    pub fn count(&self, p: &Painter, corner: Pos2, words: &str) {
        for by in [vec2(-1.0, 0.0), vec2(1.0, 0.0), vec2(0.0, -1.0), vec2(0.0, 1.0), vec2(1.0, 1.5)] {
            self.write(p, corner + by, Align2::RIGHT_BOTTOM, words, SMALL, COAL, Weight::Bold);
        }
        self.write(p, corner, Align2::RIGHT_BOTTOM, words, SMALL, TEXT, Weight::Bold);
    }

    // Things to press

    pub fn button(&self, ui: &mut Ui, words: &str, kind: Kind, on: bool, size: Vec2) -> Response {
        let (place, response) = ui.allocate_exact_size(size, if on { Sense::click() } else { Sense::hover() });
        self.paint_button(ui, place, &response, words, kind, on);
        self.speak(&response, words, on);
        response
    }

    pub fn button_at(&self, ui: &Ui, place: Rect, words: &str, kind: Kind, on: bool) -> Response {
        let sense = if on { Sense::click() } else { Sense::hover() };
        let response = ui.interact(place, ui.scope_id().with(words), sense);
        self.paint_button(ui, place, &response, words, kind, on);
        self.speak(&response, words, on);
        response
    }

    fn paint_button(&self, ui: &Ui, place: Rect, response: &Response, words: &str, kind: Kind, on: bool) {
        let near = response.hovered() || response.has_focus();
        let name = match (on, response.is_pointer_button_down_on(), kind, near) {
            (false, ..) => "button_off",
            (_, true, ..) => "button_down",
            (_, _, Kind::Main, true) => "button_gold_over",
            (_, _, Kind::Main, false) => "button_gold",
            (_, _, Kind::Plain, true) => "button_over",
            (_, _, Kind::Plain, false) => "button",
        };
        let down = response.is_pointer_button_down_on() && on;
        // The shadow lies outside of the button.
        self.look.plate(ui.painter(), name, place.expand(3.0));
        let colour = match (on, kind, down) {
            (false, ..) => SOFT.gamma_multiply(0.75),
            (_, Kind::Main, false) => COAL,
            _ => TEXT,
        };
        let weight = if kind == Kind::Main { Weight::Bold } else { Weight::Medium };
        let middle = place.center() + vec2(0.0, if down { 1.0 } else { 0.0 });
        self.write(ui.painter(), middle, Align2::CENTER_CENTER, words, BODY, colour, weight);
    }

    /// A box with a tick.
    pub fn check(&self, ui: &mut Ui, words: &str, on: bool) -> Response {
        let (place, r) = ui.allocate_exact_size(vec2(ui.available_width() - 8.0, 28.0), Sense::click());
        let p = ui.painter();
        let box_ = Rect::from_center_size(place.left_center() + vec2(14.0, 0.0), Vec2::splat(21.0));
        self.look.plate(p, "sunk", box_);
        if on && self.look.fine.get() {
            fine::tick(p, box_.center(), 15.0);
        } else if on {
            self.draw_icon(p, "ui.tick", box_.shrink(2.0), Color32::WHITE);
        }
        let colour = if r.hovered() || r.has_focus() { GOLD } else { TEXT };
        self.write(p, place.left_center() + vec2(36.0, 0.0), Align2::LEFT_CENTER, words, BODY, colour, Weight::Regular);
        self.speak(&r, words, true);
        r
    }

    /// A plate that can be pressed. Draw on it afterwards.
    pub fn card(&self, ui: &Ui, place: Rect, id: Id, words: &str, kind: Card) -> Response {
        let response = ui.interact(place, id, if kind == Card::Off { Sense::hover() } else { Sense::click() });
        let near = response.hovered() || response.has_focus();
        match kind {
            Card::Chosen => self.look.plate(ui.painter(), "card_hot", place.expand(5.5)),
            Card::Off => self.look.plate(ui.painter(), "card_off", place.expand(3.0)),
            Card::Plain => self.look.plate(ui.painter(), if near { "card_over" } else { "card" }, place.expand(3.0)),
        }
        self.speak(&response, words, kind != Card::Off);
        response
    }

    /// What a screen reader says, and what tests look for.
    pub fn speak(&self, response: &Response, words: &str, on: bool) {
        self.spoken.borrow_mut().push((words.to_owned(), response.rect, on));
        response.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, on, words));
    }

    pub fn tip(&self, response: Response, words: &str) -> Response {
        response.on_hover_ui(|ui| {
            ui.set_max_width(320.0);
            self.text(ui, words, SMALL, TEXT, Weight::Regular);
        })
    }

    // Showing how much

    pub fn bar(&self, p: &Painter, place: Rect, part: f32, colour: Color32) {
        self.look.plate(p, "track", place);
        if self.look.fine.get() {
            let full = place.shrink(2.0);
            let done = vec2(full.width() * part.clamp(0.0, 1.0), full.height());
            p.rect_filled(Rect::from_min_size(full.min, done), 0.0, colour);
            return;
        }
        let full = place.shrink(2.5);
        let done = Rect::from_min_size(full.min, vec2(full.width() * part.clamp(0.0, 1.0), full.height()));
        if done.width() > 1.0 {
            let round = full.height() / 2.0;
            p.rect_filled(done, round, colour.gamma_multiply(0.85));
            let shine = Rect::from_min_max(done.min, pos2(done.right(), done.center().y))
                .shrink2(vec2(round.min(done.width() / 2.0), 1.0));
            p.rect_filled(shine, round, Color32::from_white_alpha(38));
        }
    }

    /// One line of a price: a tick or a cross, and "12 of 30".
    pub fn price_line(&self, ui: &mut Ui, cost: &Value) {
        let (item, need, have) = (text_of(&cost["item"]), num(&cost["need"]), num(&cost["have"]));
        let enough = have >= need;
        let (place, response) = ui.allocate_exact_size(vec2(ui.available_width(), 27.0), Sense::hover());
        let p = ui.painter();
        let at = |x: f32, size: f32| Rect::from_center_size(pos2(x, place.center().y), Vec2::splat(size));
        self.draw_icon(p, &format!("item.{item}"), at(place.left() + 13.0, 26.0), Color32::WHITE);
        self.sign(p, enough, pos2(place.right() - 9.0, place.center().y), 15.0);
        let numbers = self.words.have_of_need(have, need);
        let colour = if enough { TEXT } else { BAD };
        let wide = self.write(
            p,
            pos2(place.right() - 24.0, place.center().y),
            Align2::RIGHT_CENTER,
            &numbers,
            BODY,
            colour,
            Weight::Bold,
        );
        let name = self.words.name("item", item);
        self.write_in(
            p,
            pos2(place.left() + 34.0, place.top() + 3.0),
            place.width() - wide - 66.0,
            &name,
            BODY,
            TEXT,
            Weight::Regular,
        );
        self.tip(response, &name);
    }

    /// Enough or not enough, beside the number that says the same.
    fn sign(&self, p: &Painter, enough: bool, at: Pos2, size: f32) {
        match (self.look.fine.get(), enough) {
            (true, true) => fine::tick(p, at, size),
            (true, false) => fine::seal(p, at, size),
            (_, enough) => {
                let on = Rect::from_center_size(at, Vec2::splat(size + 1.0));
                self.draw_icon(p, if enough { "ui.tick" } else { "ui.cross" }, on, Color32::WHITE);
            }
        }
    }

    /// A price as pictures with numbers in one row.
    pub fn price_row(&self, p: &Painter, mut at: Pos2, cost: &[Value]) {
        for c in cost {
            let enough = num(&c["have"]) >= num(&c["need"]);
            self.draw_icon(
                p,
                &format!("item.{}", text_of(&c["item"])),
                Rect::from_min_size(at - vec2(1.0, 1.0), Vec2::splat(24.0)),
                Color32::WHITE,
            );
            at.x += 25.0;
            let n = self.words.number(num(&c["need"]), 0);
            at.x += self.write(
                p,
                at + vec2(0.0, 11.0),
                Align2::LEFT_CENTER,
                &n,
                SMALL,
                if enough { TEXT } else { BAD },
                Weight::Bold,
            );
            if !enough {
                self.sign(p, false, at + vec2(9.0, 11.0), 13.0);
                at.x += 16.0;
            }
            at.x += 9.0;
        }
    }

    // Windows

    /// The frame, the page and the title. Returns the room for the content and whether the
    /// player wants to close it. `top` is the room beside the title.
    pub fn window(&self, ui: &mut Ui, title: &str, size: Vec2) -> Window {
        let screen = ui.ctx().content_rect();
        let place =
            Rect::from_center_size(screen.center() + vec2(0.0, 4.0), size.min(screen.size() - vec2(20.0, 26.0)));
        if self.look.fine.get() {
            return self.fine_window(ui, title, place);
        }
        let p = ui.painter();
        p.rect_filled(screen, 0.0, Color32::from_rgba_unmultiplied(8, 5, 3, 150));
        self.look.page(p, place.shrink(14.0));
        // The fire of the forge shines on the foot of the page.
        let lit = p.with_clip_rect(place.shrink(14.0));
        self.look.glow(
            &lit,
            pos2(place.center().x, place.bottom() + 60.0),
            place.width() * 0.5,
            EMBER.gamma_multiply(0.10),
        );
        self.look.plate(p, "window", place);
        let mut inner = place.shrink2(vec2(34.0, 32.0));
        let letter = Rect::from_min_size(place.min + vec2(24.0, -3.0), vec2(68.0, 88.0));
        self.look.plate(p, "initial", letter);
        let first: String = title.chars().take(1).collect();
        self.look.glow(p, letter.center() + vec2(0.0, 6.0), 30.0, CALM.gamma_multiply(0.45));
        self.write(p, letter.center() + vec2(1.0, 7.0), Align2::CENTER_CENTER, &first, 50.0, COAL, Weight::Title);
        self.write(p, letter.center() + vec2(0.0, 5.0), Align2::CENTER_CENTER, &first, 50.0, GOLD, Weight::Title);
        let rest: String = title.chars().skip(1).collect();
        let head =
            Rect::from_min_max(pos2(letter.right() + 6.0, place.top() + 28.0), pos2(inner.right(), place.top() + 68.0));
        let wide =
            self.write(p, head.left_center() - vec2(4.0, 0.0), Align2::LEFT_CENTER, &rest, TITLE, HEAD, Weight::Title);
        inner.min.y = place.top() + 84.0;
        let close = Rect::from_min_size(pos2(head.right() - 78.0, head.top() + 2.0), vec2(78.0, 34.0));
        let closed = self.button_at(ui, close, &self.say("kit.close"), Kind::Plain, true).clicked();
        let top = Rect::from_min_max(
            pos2(head.left() + wide + 22.0, head.top() + 2.0),
            pos2(close.left() - 12.0, head.bottom() - 4.0),
        );
        Window { room: inner, top, closed }
    }

    /// The same in the new look, with the same room inside.
    fn fine_window(&self, ui: &mut Ui, title: &str, place: Rect) -> Window {
        let p = ui.painter();
        p.rect_filled(ui.ctx().content_rect(), 0.0, Color32::from_rgba_unmultiplied(5, 5, 6, 165));
        fine::window(p, place);
        let head = Rect::from_min_max(place.min + vec2(38.0, 24.0), pos2(place.right() - 38.0, place.top() + 56.0));
        let wide = self.write(p, head.left_center(), Align2::LEFT_CENTER, title, 33.0, HEAD, Weight::Title);
        fine::rod(p, pos2(head.left(), place.top() + ROD), head.width());
        let room = Rect::from_min_max(pos2(head.left(), place.top() + 88.0), pos2(head.right(), place.bottom() - 28.0));
        let close = Rect::from_min_size(pos2(head.right() - 108.0, head.top()), vec2(108.0, 32.0));
        let closed = self.button_at(ui, close, &self.say("kit.close"), Kind::Plain, true).clicked();
        let top =
            Rect::from_min_max(pos2(head.left() + wide + 44.0, head.top()), pos2(close.left() - 12.0, head.bottom()));
        Window { room, top, closed }
    }

    /// Words that stand on the rod of the window; an amber slider marks the open one and glides
    /// to a new one. Says which was pressed.
    pub fn tabs(&self, ui: &Ui, top: Rect, names: &[String], open: Option<usize>) -> Option<usize> {
        let p = ui.painter();
        let mut x = top.left();
        let mut pressed = None;
        for (i, name) in names.iter().enumerate() {
            let here = open == Some(i);
            let galley = p.layout_no_wrap(name.clone(), Weight::Medium.font(18.0), Color32::PLACEHOLDER);
            let wide = galley.size().x;
            let on = Rect::from_min_max(pos2(x - 12.0, top.top()), pos2(x + wide + 12.0, top.bottom() + 8.0));
            let r = ui.interact(on, ui.scope_id().with(("tab", name)), Sense::click());
            let near = r.hovered() || r.has_focus();
            let colour = if here || near { fine::OPEN } else { SOFT };
            p.galley(pos2(x, top.center().y - galley.size().y / 2.0 + 1.5), galley, colour);
            if here {
                let id = ui.scope_id().with("slider");
                let from = ui.ctx().animate_value_with_time(id.with("from"), x - 7.0, 0.15);
                let to = ui.ctx().animate_value_with_time(id.with("to"), x + wide + 7.0, 0.15);
                fine::slider(p, top.top() - 24.0 + ROD, from, to);
            }
            self.speak(&r, name, true);
            if r.clicked() {
                pressed = Some(i);
            }
            x += wide + 27.0;
        }
        pressed
    }

    /// A sunk part of the page for things that belong together. Returns the room inside.
    pub fn hollow(&self, p: &Painter, place: Rect) -> Rect {
        self.look.plate(p, "sunk", place);
        place.shrink2(vec2(14.0, 11.0))
    }

    pub fn arrow(&self, p: &Painter, middle: Pos2, size: f32) {
        let tip = middle + vec2(size / 2.0, 0.0);
        let stroke = Stroke::new(size * 0.16, GOLD);
        p.line_segment([middle - vec2(size / 2.0, 0.0), tip - vec2(size * 0.1, 0.0)], stroke);
        for y in [-1.0, 1.0] {
            p.line_segment([tip, tip + vec2(-size * 0.38, y * size * 0.34)], stroke);
        }
    }
}

pub struct Window {
    pub room: Rect,
    pub top: Rect,
    pub closed: bool,
}

fn rich(words: impl Into<String>, size: f32, colour: Color32, weight: Weight) -> egui::RichText {
    egui::RichText::new(words).font(weight.font(size)).color(colour)
}
