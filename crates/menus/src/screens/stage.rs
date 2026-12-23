//! Where the team stands: the stages, the great delivery of this one, and its unlocks as a path.

use crate::fine;
use crate::kit::*;
use crate::look::*;
use crate::{Door, Next, Screen};
use egui::{pos2, vec2, Align2, Color32, Painter, Pos2, Rect, Sense, Stroke, Ui, Vec2};
use serde_json::{json, Value};
use std::collections::BTreeMap;

const ROW: f32 = 46.0;

/// Each maker's mark as 5 by 5, the same as the signs in the world.
fn crests() -> Vec<(u64, Vec<String>)> {
    let all: BTreeMap<String, Vec<String>> =
        serde_json::from_str(include_str!("../../../../content/crests.json")).unwrap_or_default();
    let mut all: Vec<_> = all.into_iter().filter_map(|(n, rows)| Some((n.parse().ok()?, rows))).collect();
    all.sort();
    all
}

#[derive(Default)]
pub struct Stage {
    about: Value,
    chosen: String,
    /// The chosen step was scrolled into sight once.
    seen: bool,
}

impl Stage {
    pub fn refresh(&mut self, door: &dyn Door) {
        self.about = door.ask(&json!({"ask": "stage"}));
        if self.step(&self.chosen).is_none() {
            self.chosen = self.likely();
        }
    }

    fn step(&self, id: &str) -> Option<&Value> {
        list(&self.about["steps"]).iter().find(|s| s["id"] == id)
    }

    /// The step a player most likely came for: one that can be paid, else the first open one.
    fn likely(&self) -> String {
        let steps = list(&self.about["steps"]);
        let open = || steps.iter().filter(|s| s["state"] == "open");
        let best = open().find(|s| yes(&s["can_pay"])).or_else(|| open().next()).or(steps.last());
        best.map_or("", |s| text_of(&s["id"])).to_owned()
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("stage.title"), vec2(1230.0, 684.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let top = cut_top(&mut room, 72.0);
        self.stages(ui.painter(), kit, top);

        let mut left = cut_left(&mut room, 356.0);
        let head = cut_top(&mut left, 30.0);
        inside(ui, head, "delivery head", |ui| kit.heading(ui, &kit.say("stage.delivery")));
        self.invite(ui, kit, &mut left);
        if self.guild_button(ui, kit, &mut left) {
            next = Next::Open(Screen::Guild);
        }
        if let Some(mark) = self.marks(ui, kit, &mut left) {
            next = Next::Wish(json!({"do": "mark", "mark": mark}));
        }
        let foot = cut_bottom(&mut left, 44.0);
        let on = Rect::from_min_size(foot.min + vec2(0.0, 6.0), vec2(foot.width() - 19.0, 34.0));
        if kit.button_at(ui, on, &kit.say("clocks.open"), Kind::Plain, true).clicked() {
            next = Next::Open(Screen::Clocks);
        }
        scrolled(ui, left, "delivery", |ui| {
            ui.spacing_mut().item_spacing.y = 0.0;
            // What can be delivered comes first, so that it is not pushed out of sight.
            for d in list(&self.about["delivery"]) {
                if delivery(ui, kit, d) {
                    next = Next::Wish(json!({"do": "deliver", "item": d["item"]}));
                }
            }
            self.great_clock(ui, kit);
        });

        let mut middle = cut_left(&mut room, 306.0);
        let head = cut_top(&mut middle, 30.0);
        inside(ui, head, "path head", |ui| kit.heading(ui, &kit.say("stage.unlocks")));
        self.path(ui, kit, middle);

        if let Some(step) = self.step(&self.chosen) {
            if self.detail(ui, kit, step, room) {
                next = Next::Wish(json!({"do": "buy_unlock", "unlock": self.chosen}));
            }
        }
        next
    }

    /// How far the house of the great clock is, and what the notebook says of this stage: its
    /// goal, or how it all ends once the last delivery is made.
    fn great_clock(&self, ui: &mut Ui, kit: &Kit) {
        let built = num(&self.about["great_clock"]) as usize;
        let all = num(&self.about["stages"]) as usize;
        let key = if all > 0 && built >= all { "stage.clock_runs" } else { "stage.clock" };
        let share = (num(&self.about["great_share"]) as usize).to_string();
        let words = kit.words.with(key, &[("n", &built.to_string()), ("of", &all.to_string()), ("pct", &share)]);
        kit.text(ui, words, SMALL, HEAD, Weight::Bold);
        let when = if yes(&self.about["finished"]) { "done" } else { "goal" };
        let story = kit.words.text("stage", text_of(&self.about["id"]), when);
        if !story.is_empty() {
            ui.add_space(4.0);
            kit.text(ui, story, SMALL, SOFT, Weight::Regular);
        }
        ui.add_space(8.0);
    }

    /// The way to the guilds, once they take members. True when it is taken.
    fn guild_button(&self, ui: &mut Ui, kit: &Kit, left: &mut Rect) -> bool {
        if !yes(&self.about["guilds_open"]) {
            return false;
        }
        let foot = cut_bottom(left, 38.0);
        let on = Rect::from_min_max(foot.min, foot.max - vec2(19.0, 0.0));
        let mine = text_of(&self.about["guild"]);
        let words = if mine.is_empty() {
            kit.say("guild.open")
        } else {
            kit.words.with("guild.yours", &[("guild", &kit.words.name("guild", mine))])
        };
        kit.button_at(ui, on, &words, Kind::Plain, true).clicked()
    }

    /// The letters that let others into the team, in two halves, as they are read out.
    fn invite(&self, ui: &mut Ui, kit: &Kit, left: &mut Rect) {
        let code = text_of(&self.about["join_code"]);
        if code.is_empty() {
            return;
        }
        let half = code.char_indices().nth(code.chars().count() / 2).map_or(0, |(at, _)| at);
        let foot = cut_bottom(left, 52.0);
        let foot = Rect::from_min_max(foot.min + vec2(0.0, 6.0), foot.max - vec2(19.0, 0.0));
        let p = ui.painter();
        kit.look.plate(p, "sunk", foot);
        let (from, to) = (foot.left_center() + vec2(14.0, 0.0), foot.right_center() - vec2(14.0, 0.0));
        let words = format!("{} {}", &code[..half], &code[half..]);
        kit.write(p, to, Align2::RIGHT_CENTER, &words, BIG, HEAD, Weight::Bold);
        kit.write(p, from, Align2::LEFT_CENTER, &kit.say("stage.invite"), BODY, TEXT, Weight::Regular);
    }

    /// The maker's marks, of which the team's stands on all it makes. The one that was pressed.
    fn marks(&self, ui: &mut Ui, kit: &Kit, left: &mut Rect) -> Option<u64> {
        let own = num(&self.about["mark"]) as u64;
        if own == 0 {
            return None;
        }
        let taken = list(&self.about["marks_taken"]);
        let foot = cut_bottom(left, 122.0);
        let foot = Rect::from_min_max(foot.min + vec2(0.0, 6.0), foot.max - vec2(19.0, 0.0));
        kit.look.plate(ui.painter(), "sunk", foot);
        let at = foot.left_top() + vec2(14.0, 16.0);
        kit.write(ui.painter(), at, Align2::LEFT_CENTER, &kit.say("stage.mark"), BODY, TEXT, Weight::Regular);
        let mut pressed = None;
        for (i, (mark, rows)) in crests().iter().enumerate() {
            let (column, row) = ((i % 6) as f32, (i / 6) as f32);
            let at = foot.left_top() + vec2(14.0 + column * 52.0, 34.0 + row * 40.0);
            let on = Rect::from_min_size(at, vec2(42.0, 33.0));
            let kind = match mark {
                m if *m == own => Card::Chosen,
                m if taken.iter().any(|t| num(t) as u64 == *m) => Card::Off,
                _ => Card::Plain,
            };
            let name = kit.words.with("stage.mark_is", &[("n", &mark.to_string())]);
            let card = kit.card(ui, on, ui.scope_id().with(("mark", mark)), &name, kind);
            if card.clicked() && *mark != own {
                pressed = Some(*mark);
            }
            let colour = if kind == Card::Off { SOFT } else { HEAD };
            for (y, line) in rows.iter().enumerate() {
                for x in line.char_indices().filter(|c| c.1 == '#').map(|c| c.0) {
                    let at = on.center() + vec2(x as f32 * 5.0 - 12.5, y as f32 * 5.0 - 12.5);
                    ui.painter().rect_filled(Rect::from_min_size(at, Vec2::splat(5.0)), 0.0, colour);
                }
            }
        }
        pressed
    }

    fn stages(&self, p: &Painter, kit: &Kit, on: Rect) {
        let all = list(&kit.words.catalogue()["stages"]);
        let now = num(&self.about["order"]) as usize;
        kit.look.plate(p, "sunk", on);
        let wide = on.width() / all.len().max(1) as f32;
        for (i, id) in all.iter().enumerate() {
            let middle = pos2(on.left() + (i as f32 + 0.5) * wide, on.top() + 16.0);
            let state = match (i + 1).cmp(&now) {
                std::cmp::Ordering::Less => "done",
                std::cmp::Ordering::Equal => "open",
                std::cmp::Ordering::Greater => "locked",
            };
            if i > 0 {
                let from = middle - vec2(wide - 13.0, 0.0);
                road(p, from, middle - vec2(13.0, 0.0), i < now);
            }
            mark(kit, p, middle, state);
            let words = kit.words.name("stage", text_of(id));
            let (colour, weight) = match state {
                "open" => (HEAD, Weight::Bold),
                "done" => (TEXT, Weight::Medium),
                _ => (SOFT, Weight::Regular),
            };
            kit.write(p, middle + vec2(0.0, 23.0), Align2::CENTER_CENTER, &words, BODY, colour, weight);
            let state = kit
                .words
                .with(&format!("stage.is_{state}"), &[("n", &(i + 1).to_string()), ("of", &all.len().to_string())]);
            kit.write(p, middle + vec2(0.0, 42.0), Align2::CENTER_CENTER, &state, SMALL, SOFT, Weight::Regular);
        }
    }

    fn path(&mut self, ui: &mut Ui, kit: &Kit, place: Rect) {
        let mut chosen = None;
        scrolled(ui, place, "path", |ui| {
            let steps = list(&self.about["steps"]);
            let size = vec2(place.width() - 12.0, steps.len() as f32 * ROW);
            let all = ui.allocate_exact_size(size, Sense::hover()).0;
            for (i, step) in steps.iter().enumerate() {
                let row = Rect::from_min_size(all.min + vec2(0.0, i as f32 * ROW), vec2(all.width(), ROW));
                let (id, state) = (text_of(&step["id"]), text_of(&step["state"]));
                let hot = id == self.chosen;
                let on = Rect::from_min_max(row.min + vec2(34.0, 4.0), row.max - vec2(5.0, 4.0));
                let name = kit.words.name("unlock", id);
                let kind = if hot { Card::Chosen } else { Card::Plain };
                let card = kit.card(ui, on, ui.scope_id().with(id), &name, kind);
                if hot && !self.seen {
                    card.scroll_to_me(Some(egui::Align::Center));
                }
                if card.clicked() {
                    chosen = Some(id.to_owned());
                }
                let p = ui.painter();
                let middle = pos2(row.left() + 14.0, row.center().y);
                if i > 0 {
                    road(p, middle - vec2(0.0, ROW - 11.0), middle - vec2(0.0, 11.0), state != "locked");
                }
                mark(kit, p, middle, state);
                let ready = state == "open" && yes(&step["can_pay"]);
                let word = if ready { "stage.step.payable".to_owned() } else { format!("stage.step.{state}") };
                let colour = match state {
                    _ if ready => GOLD,
                    "locked" => SOFT,
                    _ => HEAD,
                };
                let side = pos2(on.right() - 9.0, on.center().y);
                let wide = kit.write(p, side, Align2::RIGHT_CENTER, &kit.say(&word), SMALL, colour, Weight::Medium);
                let (colour, weight) = match state {
                    "locked" => (SOFT, Weight::Regular),
                    "open" => (TEXT, Weight::Bold),
                    _ => (TEXT, Weight::Medium),
                };
                let left = on.left_center() + vec2(11.0, -10.0);
                kit.write_in(p, left, on.width() - wide - 30.0, &name, BODY, colour, weight);
            }
        });
        self.seen = true;
        if let Some(id) = chosen {
            self.chosen = id;
        }
    }

    /// One unlock: its lesson, what it gives and what it costs. True when it is bought.
    fn detail(&self, ui: &mut Ui, kit: &Kit, step: &Value, place: Rect) -> bool {
        let mut room = kit.hollow(ui.painter(), place);
        let (id, state) = (text_of(&step["id"]), text_of(&step["state"]));
        let head = cut_top(&mut room, 34.0);
        let p = ui.painter().clone();
        let icon = match state {
            "done" => "ui.tick",
            "locked" => "ui.lock",
            _ => "ui.hammer",
        };
        let at = Rect::from_center_size(head.left_center() + vec2(15.0, 0.0), Vec2::splat(30.0));
        kit.draw_icon(&p, icon, at, Color32::WHITE);
        let words = kit.say(&format!("stage.detail.{state}"));
        let wide = kit.write(&p, head.right_center(), Align2::RIGHT_CENTER, &words, BODY, SOFT, Weight::Medium);
        let name = kit.words.name("unlock", id);
        kit.write_in(&p, head.min + vec2(40.0, 1.0), head.width() - wide - 54.0, &name, 27.0, HEAD, Weight::Title);

        let mut bought = false;
        if state != "done" {
            let cost = list(&step["cost"]);
            let foot = cut_bottom(&mut room, 76.0 + cost.len() as f32 * 31.0);
            bought = self.price(ui, kit, step, foot);
        }
        // Each step starts at its own top.
        scrolled(ui, room, &format!("step {id}"), |ui| {
            let lesson = kit.words.text("unlock", id, "lesson").to_owned();
            if !lesson.is_empty() {
                kit.text(ui, lesson, BODY, TEXT, Weight::Regular);
            }
            let tasks: Vec<String> = ["1", "2", "3"]
                .iter()
                .map(|n| kit.words.text("unlock", id, &format!("task_{n}")).to_owned())
                .take_while(|t| !t.is_empty())
                .collect();
            if !tasks.is_empty() {
                kit.heading(ui, &kit.say("stage.tasks"));
            }
            for (i, task) in tasks.iter().enumerate() {
                let start = ui.cursor().min;
                let number = kit.words.with("stage.task", &[("n", &(i + 1).to_string())]);
                kit.write(ui.painter(), start, Align2::LEFT_TOP, &number, BODY, HEAD, Weight::Bold);
                ui.horizontal(|ui| {
                    ui.add_space(16.0);
                    kit.text(ui, task.clone(), BODY, TEXT, Weight::Regular);
                });
            }
            gives(ui, kit, &step["gives"]);
        });
        bought
    }

    fn price(&self, ui: &mut Ui, kit: &Kit, step: &Value, mut place: Rect) -> bool {
        let foot = cut_bottom(&mut place, 36.0);
        inside(ui, place, "price", |ui| {
            kit.heading(ui, &kit.say("stage.cost"));
            ui.spacing_mut().item_spacing.y = 4.0;
            for c in list(&step["cost"]) {
                kit.price_line(ui, c);
            }
        });
        let p = ui.painter().clone();
        if step["state"] == "locked" {
            let names: Vec<String> = list(&step["needs"])
                .iter()
                .map(text_of)
                .filter(|id| self.step(id).is_none_or(|s| s["state"] != "done"))
                .map(|id| kit.words.name("unlock", id))
                .collect();
            let words = kit.words.with("stage.first", &[("names", &names.join(&kit.say("stage.and")))]);
            let lock = Rect::from_center_size(foot.left_center() + vec2(12.0, 0.0), Vec2::splat(24.0));
            kit.draw_icon(&p, "ui.lock", lock, Color32::WHITE);
            let galley = p.layout(words, Weight::Medium.font(BODY), TEXT, foot.width() - 32.0);
            p.galley(foot.left_center() + vec2(32.0, -galley.size().y / 2.0), galley, TEXT);
            return false;
        }
        let can = yes(&step["can_pay"]);
        let button = Rect::from_min_max(pos2(foot.right() - 150.0, foot.top()), foot.max);
        let words = kit.say(if can { "stage.can_pay" } else { "stage.cannot_pay" });
        let galley = p.layout(words, Weight::Regular.font(SMALL), SOFT, foot.width() - 164.0);
        p.galley(foot.left_center() - vec2(0.0, galley.size().y / 2.0), galley, SOFT);
        kit.button_at(ui, button, &kit.say("stage.unlock"), Kind::Main, can).clicked()
    }
}

/// A piece of the way between two marks.
fn road(p: &Painter, from: Pos2, to: Pos2, walked: bool) {
    p.line_segment([from, to], Stroke::new(5.0, COAL));
    p.line_segment([from, to], Stroke::new(2.0, if walked { HEAD } else { SOFT.gamma_multiply(0.35) }));
}

/// Done, open or locked, by its picture as well as its colour.
fn mark(kit: &Kit, p: &Painter, at: Pos2, state: &str) {
    if state == "open" {
        fine::glow(p, at, Vec2::splat(24.0), EMBER.gamma_multiply(0.4));
    }
    p.circle_filled(at, 12.0, COAL);
    let rim = match state {
        "done" => HEAD,
        "open" => GOLD,
        _ => SOFT.gamma_multiply(0.5),
    };
    p.circle_stroke(at, 11.0, Stroke::new(2.0, rim));
    let on = |size: f32| Rect::from_center_size(at, Vec2::splat(size));
    match state {
        "done" => kit.draw_icon(p, "ui.tick", on(16.0), Color32::WHITE),
        "open" => drop(p.circle_filled(at, 5.0, GOLD)),
        _ => kit.draw_icon(p, "ui.lock", on(13.0), Color32::from_white_alpha(170)),
    }
}

/// One product of the great delivery. True when the player hands over what they carry.
fn delivery(ui: &mut Ui, kit: &Kit, d: &Value) -> bool {
    let item = text_of(&d["item"]);
    let (need, done, carried) = (num(&d["need"]), num(&d["done"]), num(&d["carried"]));
    let (all, response) = ui.allocate_exact_size(vec2(ui.available_width() - 4.0, 104.0), Sense::hover());
    let on = all.shrink(4.0);
    let p = ui.painter().clone();
    kit.look.plate(&p, "card", on.expand(3.0));
    let picture = Rect::from_min_size(on.min + vec2(9.0, 7.0), Vec2::splat(42.0));
    kit.draw_icon(&p, &format!("item.{item}"), picture, Color32::WHITE);
    let (left, right) = (picture.right() + 10.0, on.right() - 11.0);
    let count = kit.words.have_of_need(done, need);
    let wide = kit.write(&p, pos2(right, on.top() + 18.0), Align2::RIGHT_CENTER, &count, BODY, TEXT, Weight::Bold);
    let name = kit.words.name("item", item);
    kit.write_in(&p, pos2(left, on.top() + 8.0), right - wide - left - 8.0, &name, BODY, HEAD, Weight::Bold);
    let bar = Rect::from_min_max(pos2(left, on.top() + 33.0), pos2(right, on.top() + 45.0));
    kit.bar(&p, bar, (done / need.max(1.0)) as f32, GOLD);

    let small = |y: f32| Rect::from_center_size(pos2(on.left() + 19.0, on.top() + y), Vec2::splat(18.0));
    let fact = |y: f32, icon: &str, words: &str, room: f32| {
        kit.draw_icon(&p, icon, small(y), Color32::WHITE);
        kit.write_in(&p, pos2(on.left() + 34.0, on.top() + y - 9.0), room, words, SMALL, SOFT, Weight::Regular);
    };
    if done >= need {
        fact(72.0, "ui.tick", &kit.say("stage.complete"), on.width() - 44.0);
        return false;
    }
    let rate = num(&d["per_min"]);
    let room = on.width() - 44.0 - 96.0;
    if rate > 0.0 {
        let words = [("rate", kit.words.number(rate, 1)), ("time", time(kit, (need - done) / rate))];
        let words = kit.words.with("stage.pace", &[(words[0].0, &words[0].1), (words[1].0, &words[1].1)]);
        fact(62.0, "ui.clock", &words, room);
    } else {
        fact(62.0, "ui.warning", &kit.say("stage.no_line"), room);
    }
    let words = [kit.words.number(carried, 0), kit.words.number(num(&d["stock"]), 0)];
    fact(82.0, "ui.bag", &kit.words.with("stage.stock", &[("carried", &words[0]), ("n", &words[1])]), room);
    let give = Rect::from_min_size(on.max - vec2(100.0, 41.0), vec2(90.0, 32.0));
    let about = kit.words.text("item", item, "description");
    if !about.is_empty() {
        kit.tip(response, about);
    }
    ui.push_id(item, |ui| kit.button_at(ui, give, &kit.say("stage.deliver"), Kind::Main, carried >= 1.0).clicked())
        .inner
}

fn time(kit: &Kit, minutes: f64) -> String {
    let whole = minutes.ceil().max(1.0) as u64;
    if whole < 60 {
        return kit.words.with("stage.minutes", &[("m", &whole.to_string())]);
    }
    let hours = kit.words.number((whole / 60) as f64, 0);
    kit.words.with("stage.hours", &[("h", &hours), ("m", &(whole % 60).to_string())])
}

fn gives(ui: &mut Ui, kit: &Kit, gives: &Value) {
    let all: Vec<(&str, &str)> = ["machine", "transport", "structure", "recipe"]
        .into_iter()
        .flat_map(|kind| list(&gives[kind]).iter().map(move |id| (kind, text_of(id))))
        .collect();
    if all.is_empty() {
        return;
    }
    ui.add_space(4.0);
    kit.heading(ui, &kit.say("stage.gives"));
    let wide = (ui.available_width() - 14.0) / 2.0;
    let rows = all.len().div_ceil(2);
    let place = ui.allocate_exact_size(vec2(ui.available_width(), rows as f32 * 37.0), Sense::hover()).0;
    for (i, (kind, id)) in all.iter().enumerate() {
        let at = place.min + vec2((i % 2) as f32 * (wide + 6.0), (i / 2) as f32 * 37.0);
        let on = Rect::from_min_size(at, vec2(wide, 34.0));
        let product = kit.words.product_of(id);
        let (key, about) = if *kind == "recipe" {
            (format!("item.{product}"), kit.words.text("item", product, "description"))
        } else {
            (format!("{kind}.{id}"), kit.words.text(kind, id, "description"))
        };
        let picture = Rect::from_min_size(on.min, Vec2::splat(33.0));
        kit.draw_icon(ui.painter(), &key, picture, Color32::WHITE);
        let name = kit.words.name(kind, id);
        kit.write_in(ui.painter(), on.min + vec2(41.0, 7.0), wide - 43.0, &name, BODY, TEXT, Weight::Regular);
        let r = ui.interact(on, ui.scope_id().with((kind, id)), Sense::hover());
        if !about.is_empty() {
            kit.tip(r, about);
        }
    }
}
