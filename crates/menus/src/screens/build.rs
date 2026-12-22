//! Everything the team can build, by group. Picking one puts it into the player's hands.

use crate::kit::*;
use crate::look::*;
use crate::{Door, Next, Want};
use egui::{pos2, vec2, Align2, Color32, Rect, Sense, Ui, Vec2};
use serde_json::{json, Value};

const SIDE: f32 = 348.0;
const LOWEST: f32 = 98.0;
/// From this height a card also tells what the building does.
const WITH_WORDS: f32 = 158.0;
const HIGHEST: f32 = 262.0;

#[derive(Default)]
pub struct Build {
    groups: Value,
    /// Stays, so that the menu opens where the player left it.
    group: String,
    search: String,
    chosen: usize,
}

impl Build {
    pub fn refresh(&mut self, door: &dyn Door) {
        self.groups = door.ask(&json!({"ask": "build_menu"}))["groups"].take();
        let known = list(&self.groups).iter().any(|g| g["id"] == self.group.as_str());
        if !known {
            self.group = text_of(&self.groups[0]["id"]).to_owned();
        }
    }

    pub fn opened(&mut self) {
        self.search.clear();
        self.chosen = 0;
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("build.title"), vec2(1200.0, 676.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        self.head(ui, kit, w.top);
        let words = self.search.trim().to_lowercase();
        let entries: Vec<Value> = if words.is_empty() { self.of_group() } else { self.fitting(kit, &words) };
        self.chosen = self.chosen.min(entries.len().saturating_sub(1));
        let mut room = w.room;
        if entries.is_empty() {
            self.nothing(ui, kit, room);
            return next;
        }
        let side = cut_right(&mut room, SIDE);
        if !words.is_empty() {
            let line = cut_top(&mut room, 18.0);
            let key = if entries.len() == 1 { "build.found_one" } else { "build.found" };
            let words = kit.words.with(key, &[("n", &entries.len().to_string()), ("words", self.search.trim())]);
            kit.write(ui.painter(), line.left_top(), Align2::LEFT_TOP, &words, BODY, SOFT, Weight::Medium);
        }
        let mut shown = self.chosen;
        let mut take = None;
        let columns = if entries.len() <= 4 { 2 } else { 3 };
        let rows = entries.len().div_ceil(columns);
        let fits = (room.height() - 10.0 * (rows as f32 - 1.0) - 8.0) / rows as f32;
        let height = fits.clamp(LOWEST, HIGHEST);
        let wide = (room.width() - 12.0 * (columns as f32 - 1.0) - 16.0) / columns as f32;
        scrolled(ui, room, "cards", |ui| {
            let all = ui
                .allocate_exact_size(
                    vec2(room.width() - 12.0, 8.0 + rows as f32 * (height + 10.0) - 10.0),
                    Sense::hover(),
                )
                .0;
            for (i, e) in entries.iter().enumerate() {
                let step = vec2((i % columns) as f32 * (wide + 12.0), (i / columns) as f32 * (height + 10.0));
                let place = Rect::from_min_size(all.min + vec2(5.0, 5.0) + step, vec2(wide, height));
                let locked = !text_of(&e["locked_by"]).is_empty();
                let kind = if i == self.chosen { Card::Chosen } else { Card::Plain };
                let card = kit.card(ui, place, ui.scope_id().with(text_of(&e["id"])), &name(kit, e), kind);
                if card.hovered() {
                    shown = i;
                }
                if card.clicked() || card.gained_focus() {
                    self.chosen = i;
                }
                if card.double_clicked() {
                    take = Some(i);
                }
                paint_card(ui, kit, place, e, &words, locked);
            }
        });
        if about(ui, kit, side, &entries[shown]) {
            take = Some(shown);
        }
        if ui.input(|i| i.key_pressed(egui::Key::Enter)) {
            take = Some(self.chosen);
        }
        if let Some(e) = take.map(|i| &entries[i]) {
            next = if !text_of(&e["locked_by"]).is_empty() {
                Next::Refused("not_unlocked".into())
            } else if !yes(&e["can_pay"]) {
                Next::Refused("not_enough_items".into())
            } else {
                Next::Want(Want::Hold { kind: text_of(&e["kind"]).into(), id: text_of(&e["id"]).into() })
            };
        }
        next
    }

    /// The groups as tabs, and the search.
    fn head(&mut self, ui: &mut Ui, kit: &Kit, mut top: Rect) {
        let field = cut_right(&mut top, 232.0);
        let mut x = top.left();
        for g in list(&self.groups) {
            let id = text_of(&g["id"]);
            let words = kit.say(&format!("build.group.{id}"));
            let galley = ui.painter().layout_no_wrap(words.clone(), Weight::Medium.font(BODY), TEXT);
            let place = Rect::from_min_size(pos2(x, top.top()), vec2(galley.size().x + 50.0, top.height()));
            let response = ui.interact(place, ui.scope_id().with(("group", id)), Sense::click());
            let open = self.search.is_empty() && self.group == id;
            let p = ui.painter();
            let near = response.hovered() || response.has_focus();
            kit.look.plate(
                p,
                if open {
                    "slot_hot"
                } else if near {
                    "button_over"
                } else {
                    "button"
                },
                place.expand(if open { 4.0 } else { 3.0 }),
            );
            let first = &g["entries"][0];
            let icon = format!("{}.{}", text_of(&first["text"]), text_of(&first["id"]));
            kit.draw_icon(
                p,
                &icon,
                Rect::from_center_size(pos2(x + 21.0, place.center().y), Vec2::splat(24.0)),
                Color32::WHITE,
            );
            kit.write(p, pos2(x + 38.0, place.center().y), Align2::LEFT_CENTER, &words, BODY, TEXT, Weight::Medium);
            kit.speak(&response, &words, true);
            if response.clicked() {
                self.group = id.to_owned();
                self.search.clear();
                self.chosen = 0;
            }
            x = place.right() + 7.0;
        }
        kit.look.plate(ui.painter(), "sunk", field);
        kit.draw_icon(
            ui.painter(),
            "ui.search",
            Rect::from_center_size(field.left_center() + vec2(18.0, 0.0), Vec2::splat(20.0)),
            Color32::WHITE,
        );
        let empty = self.search.is_empty();
        let edit = egui::TextEdit::singleline(&mut self.search)
            .font(Weight::Regular.font(BODY))
            .text_color(TEXT)
            .frame(egui::Frame::NONE)
            .align(egui::Align2::LEFT_CENTER);
        let inside = Rect::from_min_max(field.min + vec2(34.0, 4.0), field.max - vec2(8.0, 4.0));
        if empty {
            kit.write(
                ui.painter(),
                field.left_center() + vec2(36.0, 0.0),
                Align2::LEFT_CENTER,
                &kit.say("build.search"),
                BODY,
                SOFT,
                Weight::Regular,
            );
        }
        if ui.put(inside, edit).changed() {
            self.chosen = 0;
        }
    }

    fn of_group(&self) -> Vec<Value> {
        let open = list(&self.groups).iter().find(|g| g["id"] == self.group.as_str());
        open.map_or(vec![], |g| list(&g["entries"]).to_vec())
    }

    /// Names that fit come first, then what digs, makes or burns something that fits.
    fn fitting(&self, kit: &Kit, words: &str) -> Vec<Value> {
        let all = || list(&self.groups).iter().flat_map(|g| list(&g["entries"]));
        let named = |e: &&Value| name(kit, e).to_lowercase().contains(words);
        let products = all().filter(|e| !named(e) && product_that_fits(kit, e, words).is_some());
        all().filter(named).chain(products).cloned().collect()
    }

    fn nothing(&mut self, ui: &mut Ui, kit: &Kit, room: Rect) {
        let box_ = Rect::from_center_size(room.center(), vec2(440.0, 260.0));
        let again = inside(ui, box_, "nothing", |ui| {
            ui.vertical_centered(|ui| {
                kit.icon(ui, "ui.search", 72.0);
                kit.text(ui, kit.words.with("build.none", &[("words", self.search.trim())]), BIG, HEAD, Weight::Bold);
                kit.text(ui, kit.say("build.none_why"), BODY, TEXT, Weight::Regular);
                ui.add_space(6.0);
                kit.button(ui, &kit.say("build.clear"), Kind::Plain, true, vec2(180.0, 36.0)).clicked()
            })
            .inner
        });
        if again {
            self.search.clear();
        }
    }
}

fn name(kit: &Kit, e: &Value) -> String {
    kit.words.name(text_of(&e["text"]), text_of(&e["id"]))
}

fn icon(e: &Value) -> String {
    format!("{}.{}", text_of(&e["text"]), text_of(&e["id"]))
}

/// The line "Makes Forged Nail" for the first product that fits.
fn product_that_fits(kit: &Kit, e: &Value, words: &str) -> Option<String> {
    [
        ("makes", "recipe", "build.short.makes_one"),
        ("digs", "item", "build.short.brings"),
        ("burns", "item", "build.short.burns"),
    ]
    .iter()
    .flat_map(|(what, kind, line)| {
        list(&e["facts"][what]).iter().map(move |id| (kit.words.name(kind, text_of(id)), line))
    })
    .find(|(called, _)| called.to_lowercase().contains(words))
    .map(|(called, line)| kit.words.with(line, &[("name", &called)]))
}

fn paint_card(ui: &mut Ui, kit: &Kit, place: Rect, e: &Value, words: &str, locked: bool) {
    let large = place.height() > 200.0;
    let pad = if large { 14.0 } else { 9.0 };
    let room = place.shrink(pad);
    let side = if large { 84.0 } else { 50.0 };
    let p = ui.painter().clone();
    let picture = Rect::from_min_size(room.min, Vec2::splat(side));
    kit.look.glow(&p, picture.center(), side * 0.62, EMBER.gamma_multiply(if locked { 0.0 } else { 0.16 }));
    kit.draw_icon(&p, &icon(e), picture, if locked { Color32::from_white_alpha(90) } else { Color32::WHITE });
    let beside = Rect::from_min_max(pos2(picture.right() + 10.0, room.top()), pos2(room.right(), picture.bottom()));
    let short =
        product_that_fits(kit, e, words).filter(|_| !words.is_empty()).unwrap_or_else(|| short(kit, &e["facts"]));
    let size = if large { BIG } else { BODY };
    let galley = p.layout(name(kit, e), Weight::Bold.font(size), TEXT, beside.width());
    let below = if large { BODY } else { SMALL };
    let top = beside.center().y - (galley.size().y + below + 4.0) / 2.0;
    let under = top + galley.size().y;
    p.galley(pos2(beside.left(), top), galley, TEXT);
    kit.write_in(&p, pos2(beside.left(), under), beside.width(), &short, below, SOFT, Weight::Regular);
    if place.height() >= WITH_WORDS {
        let on =
            Rect::from_min_max(pos2(room.left(), picture.bottom() + 8.0), pos2(room.right(), room.bottom() - 28.0));
        let words = kit.words.text(text_of(&e["text"]), text_of(&e["id"]), "description");
        let mut job = egui::text::LayoutJob::simple(words.to_owned(), Weight::Regular.font(below), TEXT, on.width());
        job.wrap.max_rows = (on.height() / (below * 1.2)) as usize;
        p.galley(on.min, p.layout_job(job), TEXT);
    }
    let foot = pos2(room.left(), room.bottom() - 22.0);
    if locked {
        kit.draw_icon(&p, "ui.lock", Rect::from_min_size(foot, Vec2::splat(20.0)), Color32::WHITE);
        let words =
            kit.words.with("build.locked_card", &[("unlock", &kit.words.name("unlock", text_of(&e["locked_by"])))]);
        kit.write_in(&p, foot + vec2(25.0, 2.0), room.width() - 25.0, &words, SMALL, SOFT, Weight::Medium);
    } else {
        kit.price_row(&p, foot, list(&e["cost"]));
    }
}

fn carries(kit: &Kit, facts: &Value) -> Option<String> {
    let w = &kit.words;
    if num(&facts["carries_kw"]) > 0.0 {
        Some(w.force(num(&facts["carries_kw"])))
    } else if num(&facts["litres_per_min"]) > 0.0 {
        Some(w.with("number.litres_per_min", &[("n", &w.number(num(&facts["litres_per_min"]), 1))]))
    } else if num(&facts["per_min"]) > 0.0 {
        Some(w.with("number.per_min", &[("n", &w.number(num(&facts["per_min"]), 1))]))
    } else {
        None
    }
}

fn size(kit: &Kit, facts: &Value) -> Option<String> {
    let m = |i: usize| kit.words.number(num(&facts["size_cm"][i]) / 100.0, 1);
    facts["size_cm"].is_array().then(|| kit.words.with("build.size_value", &[("w", &m(0)), ("h", &m(1)), ("d", &m(2))]))
}

/// The most telling number, for the card.
fn short(kit: &Kit, facts: &Value) -> String {
    let w = &kit.words;
    let (makes, digs) = (list(&facts["makes"]), list(&facts["digs"]));
    let n = |what: &str| num(&facts[what]);
    if makes.len() == 1 {
        w.with("build.short.makes_one", &[("name", &w.name("recipe", text_of(&makes[0])))])
    } else if makes.len() > 1 {
        w.with("build.short.makes", &[("n", &makes.len().to_string())])
    } else if let Some(first) = digs.first() {
        w.with("build.short.digs", &[("rate", &w.per_min(text_of(first), n("per_min")))])
    } else if n("gives_kw") > 0.0 {
        w.with("build.short.gives", &[("force", &w.force(n("gives_kw")))])
    } else if let Some(rate) = carries(kit, facts) {
        w.with("build.short.carries", &[("rate", &rate)])
    } else if n("slots") > 0.0 {
        w.with("build.short.slots", &[("n", &w.number(n("slots"), 0))])
    } else if n("tank_l") > 0.0 {
        w.with("build.short.tank", &[("n", &w.with("number.litres", &[("n", &w.number(n("tank_l"), 0))]))])
    } else if n("power_kw") > 0.0 {
        w.with("build.short.uses", &[("force", &w.force(n("power_kw")))])
    } else {
        size(kit, facts).unwrap_or_default()
    }
}

/// Everything about one building. True when the player wants to build it.
fn about(ui: &mut Ui, kit: &Kit, place: Rect, e: &Value) -> bool {
    let w = &kit.words;
    let mut room = kit.hollow(ui.painter(), place);
    let facts = &e["facts"];
    let cost = list(&e["cost"]);
    let locked = text_of(&e["locked_by"]);
    let can = locked.is_empty() && yes(&e["can_pay"]);
    let reason = if can { 0.0 } else { 46.0 };
    let foot = cut_bottom(&mut room, 38.0 + cost.len() as f32 * 31.0 + reason + 48.0);
    scrolled(ui, room, "about", |ui| {
        ui.horizontal(|ui| {
            let (at, _) = ui.allocate_exact_size(Vec2::splat(72.0), Sense::hover());
            kit.look.glow(ui.painter(), at.center(), 52.0, EMBER.gamma_multiply(0.22));
            kit.draw_icon(ui.painter(), &icon(e), at, Color32::WHITE);
            ui.vertical(|ui| {
                ui.spacing_mut().item_spacing.y = 0.0;
                ui.add_space(14.0);
                kit.text(ui, name(kit, e), BIG, TEXT, Weight::Bold);
                kit.text(ui, kit.say(&format!("build.kind.{}", text_of(&e["kind"]))), SMALL, SOFT, Weight::Regular);
            });
        });
        kit.text(ui, w.text(text_of(&e["text"]), text_of(&e["id"]), "description"), BODY, TEXT, Weight::Regular);
        ui.spacing_mut().item_spacing.y = 3.0;
        for (what, value) in fact_table(kit, facts) {
            let (line, _) = ui.allocate_exact_size(vec2(ui.available_width(), 21.0), Sense::hover());
            kit.write(
                ui.painter(),
                line.left_center(),
                Align2::LEFT_CENTER,
                &kit.say(what),
                BODY,
                SOFT,
                Weight::Regular,
            );
            kit.write(
                ui.painter(),
                line.right_center() - vec2(4.0, 0.0),
                Align2::RIGHT_CENTER,
                &value,
                BODY,
                TEXT,
                Weight::Bold,
            );
        }
        for (title, what, kind) in [
            ("build.can_make", "makes", "recipe"),
            ("build.can_dig", "digs", "item"),
            ("build.can_burn", "burns", "item"),
        ] {
            let ids = list(&facts[what]);
            if ids.is_empty() {
                continue;
            }
            ui.add_space(4.0);
            kit.text(ui, kit.say(title), BODY, HEAD, Weight::Bold);
            ui.horizontal_wrapped(|ui| {
                ui.spacing_mut().item_spacing = Vec2::splat(4.0);
                for id in ids {
                    let id = text_of(id);
                    let item = if kind == "recipe" { w.product_of(id) } else { id };
                    let slot = kit.slot(ui, item, None, 42.0, "slot");
                    kit.tip(slot, &w.name(kind, id));
                }
            });
        }
    });
    inside(ui, foot, "price", |ui| {
        ui.spacing_mut().item_spacing.y = 4.0;
        let length = num(&facts["metres_per_price"]);
        let words = if length > 0.0 {
            w.with("build.cost_length", &[("n", &w.number(length, 1))])
        } else {
            kit.say("build.cost")
        };
        kit.heading(ui, &words);
        ui.spacing_mut().item_spacing.y = 4.0;
        for c in cost {
            kit.price_line(ui, c);
        }
        if !can {
            let words = if locked.is_empty() {
                kit.say("build.cannot_pay")
            } else {
                w.with("build.locked", &[("unlock", &w.name("unlock", locked))])
            };
            ui.horizontal(|ui| {
                kit.icon(ui, if locked.is_empty() { "ui.warning" } else { "ui.lock" }, 24.0);
                kit.text(ui, words, SMALL, SOFT, Weight::Regular);
            });
        }
    });
    let key = if can {
        "build.do"
    } else if locked.is_empty() {
        "build.do_poor"
    } else {
        "build.do_locked"
    };
    let button = Rect::from_min_max(pos2(foot.left(), foot.bottom() - 40.0), foot.max);
    kit.button_at(ui, button, &kit.say(key), Kind::Main, can).clicked()
}

fn fact_table(kit: &Kit, facts: &Value) -> Vec<(&'static str, String)> {
    let w = &kit.words;
    let n = |what: &str| num(&facts[what]);
    let some = |what: &str, value: String| (n(what) > 0.0).then_some(value);
    let digs = list(&facts["digs"]).first();
    [
        ("build.digs", digs.map(|d| w.per_min(text_of(d), n("per_min")))),
        ("build.carries", if digs.is_none() { carries(kit, facts) } else { None }),
        ("build.uses", some("power_kw", w.force(n("power_kw")))),
        ("build.gives", some("gives_kw", w.force(n("gives_kw")))),
        ("build.speed", some("speed_m_s", w.with("build.speed_value", &[("n", &w.number(n("speed_m_s"), 1))]))),
        ("build.slots", some("slots", w.number(n("slots"), 0))),
        ("build.tank", some("tank_l", w.with("number.litres", &[("n", &w.number(n("tank_l"), 0))]))),
        ("build.longest", some("longest_m", w.with("build.metres", &[("n", &w.number(n("longest_m"), 1))]))),
        ("build.health", some("health", w.with("build.health_value", &[("n", &w.number(n("health"), 0))]))),
        ("build.size", size(kit, facts)),
    ]
    .into_iter()
    .filter_map(|(what, value)| Some((what, value?)))
    .collect()
}
