//! What the player has learned by doing: one row for each branch, its skills growing to the right.

use super::trades::said;
use crate::kit::*;
use crate::look::*;
use crate::{Door, Next};
use egui::{pos2, vec2, Color32, Pos2, Rect, Stroke, Ui};
use serde_json::{json, Value};

const GAP: f32 = 8.0;
/// The branch itself, left of its skills.
const HEAD_WIDE: f32 = 236.0;
/// Between a skill and the one behind it.
const REACH: f32 = 30.0;

#[derive(Default)]
pub struct Skills {
    about: Value,
}

impl Skills {
    pub fn refresh(&mut self, door: &dyn Door) {
        self.about = door.ask(&json!({"ask": "skills"}));
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("skills.title"), vec2(1140.0, 676.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let mut top = cut_top(&mut room, 32.0);
        let gaps = [("n", &*num(&self.about["have"]).to_string()), ("of", &*num(&self.about["most"]).to_string())];
        let have = cut_right(&mut top, 130.0);
        kit.write(
            ui.painter(),
            have.right_top(),
            egui::Align2::RIGHT_TOP,
            &kit.words.with("skills.have", &gaps),
            BODY,
            GOLD,
            Weight::Bold,
        );
        kit.write_in(ui.painter(), top.min, top.width(), &kit.say("skills.about"), BODY, TEXT, Weight::Medium);
        let branches = list(&self.about["branches"]);
        let tall = (room.height() + GAP) / branches.len().max(1) as f32 - GAP;
        for (i, branch) in branches.iter().enumerate() {
            let from = room.min + vec2(0.0, i as f32 * (tall + GAP));
            let mut row = Rect::from_min_size(from, vec2(room.width(), tall));
            kit.look.plate(ui.painter(), "sunk", row);
            row = row.shrink2(vec2(12.0, 6.0));
            let head = cut_left(&mut row, HEAD_WIDE);
            self.head(ui, kit, head, branch);
            row.min.x += 14.0;
            if let Some(wish) = tree(ui, kit, row, list(&branch["skills"])) {
                next = Next::Wish(wish);
            }
        }
        next
    }

    /// Its name, the rank with the way to the next, and what teaches it.
    fn head(&self, ui: &Ui, kit: &Kit, on: Rect, branch: &Value) {
        let (id, rank, open) = (text_of(&branch["id"]), num(&branch["rank"]), num(&branch["open"]));
        let p = ui.painter();
        kit.write_in(p, on.min, on.width(), &kit.say(&format!("skills.{id}")), BIG, HEAD, Weight::Bold);
        let last = rank >= list(&branch["skills"]).len() as f64;
        let words = kit.words.with(if last { "skills.top" } else { "skills.rank" }, &[("n", &rank.to_string())]);
        let words = if open > 0.0 { kit.words.with("skills.open", &[("n", &open.to_string())]) } else { words };
        let ink = if open > 0.0 { GOLD } else { SOFT };
        let right = pos2(on.right(), on.top() + 4.0);
        kit.write(p, right, egui::Align2::RIGHT_TOP, &words, SMALL, ink, Weight::Medium);
        let bar = Rect::from_min_size(on.min + vec2(0.0, 29.0), vec2(on.width(), 9.0));
        kit.bar(p, bar, if last { 1.0 } else { num(&branch["tenths"]) as f32 / 10.0 }, GOLD);
        let by = kit.say(&format!("skills.by.{id}"));
        let by = p.layout(by, Weight::Regular.font(SMALL), SOFT, on.width());
        p.galley(on.min + vec2(0.0, 42.0), by, SOFT);
    }
}

/// How many skills come before this one.
fn depth(all: &[Value], skill: &Value) -> usize {
    let before = all.iter().find(|s| s["id"] == skill["needs"]);
    before.map_or(0, |s| 1 + depth(all, s))
}

/// The skills of one branch, each to the right of the one it needs. A press learns one or gives it back.
fn tree(ui: &Ui, kit: &Kit, room: Rect, all: &[Value]) -> Option<Value> {
    let depths: Vec<usize> = all.iter().map(|s| depth(all, s)).collect();
    let columns = depths.iter().max().map_or(1, |d| d + 1) as f32;
    let wide = (room.width() - REACH * (columns - 1.0)) / columns;
    let tall = (room.height() - 5.0) / 2.0;
    let places: Vec<Rect> = (0..all.len())
        .map(|i| {
            let beside = depths.iter().filter(|d| **d == depths[i]).count() as f32;
            let nth = depths[..i].iter().filter(|d| **d == depths[i]).count() as f32;
            let y = room.center().y + (nth - (beside - 1.0) / 2.0) * (tall + 5.0);
            let x = room.left() + depths[i] as f32 * (wide + REACH);
            Rect::from_min_size(pos2(x, y - tall / 2.0), vec2(wide, tall))
        })
        .collect();
    for (skill, on) in all.iter().zip(&places) {
        if let Some(before) = all.iter().position(|s| s["id"] == skill["needs"]) {
            way(ui, places[before].right_center(), on.left_center(), yes(&all[before]["mine"]));
        }
    }
    let mut wish = None;
    for (skill, on) in all.iter().zip(&places) {
        let (id, name, why) = (text_of(&skill["id"]), text_of(&skill["name"]), text_of(&skill["why"]));
        let mine = yes(&skill["mine"]);
        let kind = match (mine, why) {
            (true, _) => Card::Chosen,
            (false, "") => Card::Plain,
            _ => Card::Off,
        };
        let card = kit.card(ui, *on, ui.scope_id().with(id), name, kind);
        let p = ui.painter();
        let ink = if mine {
            GOLD
        } else if why.is_empty() {
            HEAD
        } else {
            SOFT
        };
        let inner = on.shrink2(vec2(10.0, 0.0));
        let foot = on.center().y + 2.0;
        kit.write(p, pos2(inner.left(), foot), egui::Align2::LEFT_BOTTOM, name, BODY, ink, Weight::Bold);
        let changes = list(&skill["changes"]);
        let short = |c: &Value| {
            let n = num(&c["n"]);
            let number = format!("{}{}", if n > 0.0 { "+" } else { "-" }, kit.words.number(n.abs(), 0));
            kit.words.with(&format!("skills.of.{}", text_of(&c["of"])), &[("n", &number)])
        };
        let short: Vec<String> = changes.iter().map(short).collect();
        let ink = if kind == Card::Off { SOFT } else { TEXT };
        kit.write(
            p,
            pos2(inner.left(), foot - 3.0),
            egui::Align2::LEFT_TOP,
            &short.join(", "),
            SMALL,
            ink,
            Weight::Medium,
        );
        let state = match (mine, why) {
            (true, "") => kit.say("skills.give"),
            (false, "") => kit.say("skills.learn"),
            _ => {
                let gaps = [("stage", text_of(&skill["stage"])), ("needs", text_of(&skill["needs_name"]))];
                kit.words.with(&format!("skills.why.{why}"), &gaps)
            }
        };
        if card.clicked() && why.is_empty() {
            wish = Some(json!({"do": "set_skill", "skill": id, "on": !mine}));
        }
        let full: Vec<String> = changes.iter().map(|c| said(kit, c).0).collect();
        kit.tip(card, &format!("{}\n{}\n{state}", text_of(&skill["description"]), full.join("\n")));
    }
    wish
}

/// The way from a skill to the one behind it, bright once it is open.
fn way(ui: &Ui, from: Pos2, to: Pos2, open: bool) {
    let middle = (from.x + to.x) / 2.0;
    let points = vec![from, pos2(middle, from.y), pos2(middle, to.y), to];
    let ink: Color32 = if open { HEAD } else { SOFT.gamma_multiply(0.35) };
    ui.painter().line(points.clone(), Stroke::new(5.0, COAL));
    ui.painter().line(points, Stroke::new(2.0, ink));
}
