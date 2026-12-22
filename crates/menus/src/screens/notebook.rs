//! The notebook found in the ruins: one page for each step taken. The lesson of a page comes
//! first, because it holds the rule; the old builder's words under it hold the story.

use crate::kit::*;
use crate::look::*;
use crate::{Door, Next};
use egui::{pos2, vec2, Align2, Rect, Sense, Stroke, Ui};
use serde_json::{json, Value};

/// How the page is found that tells how a stage began.
const STAGE: &str = "stage:";

#[derive(Default)]
pub struct Notebook {
    pages: Value,
    stage: String,
    chosen: String,
    seen: bool,
}

impl Notebook {
    pub fn refresh(&mut self, door: &dyn Door) {
        let mut answer = door.ask(&json!({"ask": "notebook"}));
        self.stage = text_of(&answer["stage"]).to_owned();
        self.pages = answer["pages"].take();
        if self.chosen.is_empty() {
            // The page of the lesson that runs, else the newest.
            let lesson = door.ask(&json!({"ask": "lesson"}));
            let newest = list(&self.pages).last().map_or("", |p| text_of(&p["unlock"]));
            let now = text_of(&lesson["unlock"]);
            self.chosen = if now.is_empty() { newest } else { now }.to_owned();
        }
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("notebook.title"), vec2(1080.0, 664.0));
        let mut room = w.room;
        let left = cut_left(&mut room, 288.0);
        self.contents(ui, kit, left);
        let x = room.left() + 2.0;
        ui.painter().vline(x, room.y_range(), Stroke::new(1.0, SOFT.gamma_multiply(0.3)));
        room.min.x += 34.0;
        room.max.x -= 24.0;
        self.page(ui, kit, room);
        if w.closed {
            Next::Close
        } else {
            Next::Stay
        }
    }

    fn contents(&mut self, ui: &mut Ui, kit: &Kit, place: Rect) {
        let mut chosen = None;
        scrolled(ui, place, "pages", |ui| {
            ui.spacing_mut().item_spacing.y = 2.0;
            let mut stage = "";
            for page in list(&self.pages) {
                if page["stage"] != stage {
                    stage = text_of(&page["stage"]);
                    ui.add_space(4.0);
                    kit.heading(ui, &kit.words.name("stage", stage));
                    ui.spacing_mut().item_spacing.y = 2.0;
                    self.row(ui, kit, &format!("{STAGE}{stage}"), &kit.say("notebook.beginning"), &mut chosen);
                }
                let id = text_of(&page["unlock"]);
                self.row(ui, kit, id, &kit.words.name("unlock", id), &mut chosen);
            }
        });
        self.seen = true;
        if let Some(id) = chosen {
            self.chosen = id;
        }
    }

    fn row(&self, ui: &mut Ui, kit: &Kit, id: &str, words: &str, chosen: &mut Option<String>) {
        let (on, r) = ui.allocate_exact_size(vec2(ui.available_width() - 6.0, 31.0), Sense::click());
        let hot = id == self.chosen;
        let near = r.hovered() || r.has_focus();
        let p = ui.painter();
        if hot || near {
            p.rect_filled(on, 3.0, GOLD.gamma_multiply(if hot { 0.17 } else { 0.07 }));
        }
        if hot {
            p.rect_filled(Rect::from_min_size(on.min, vec2(3.0, on.height())), 1.0, GOLD);
        }
        let weight = if hot { Weight::Bold } else { Weight::Regular };
        kit.write_in(p, on.min + vec2(13.0, 5.0), on.width() - 18.0, words, BODY, TEXT, weight);
        kit.speak(&r, words, true);
        if hot && !self.seen {
            r.scroll_to_me(Some(egui::Align::Center));
        }
        if r.clicked() {
            *chosen = Some(id.to_owned());
        }
    }

    fn page(&self, ui: &mut Ui, kit: &Kit, place: Rect) {
        // Each page starts at its own top.
        scrolled(ui, place, &format!("page {}", self.chosen), |ui| {
            if self.chosen.is_empty() {
                kit.text(ui, kit.say("notebook.empty"), BODY, SOFT, Weight::Regular);
                return;
            }
            let headline = |ui: &mut Ui, words: &str| {
                let (on, _) = ui.allocate_exact_size(vec2(ui.available_width(), 48.0), Sense::hover());
                let p = ui.painter();
                kit.write(p, on.left_center(), Align2::LEFT_CENTER, words, 38.0, HEAD, Weight::Title);
                p.hline(on.x_range(), on.bottom(), Stroke::new(1.0, HEAD.gamma_multiply(0.35)));
                ui.add_space(8.0);
            };
            // Old writing, larger and with room to breathe.
            let story = |ui: &mut Ui, words: &str| {
                kit.text(ui, words, 23.0, TEXT.gamma_multiply(0.92), Weight::Title);
                ui.add_space(8.0);
            };
            if let Some(stage) = self.chosen.strip_prefix(STAGE) {
                headline(ui, &kit.words.name("stage", stage));
                story(ui, kit.words.text("stage", stage, "goal"));
                if stage != self.stage {
                    story(ui, kit.words.text("stage", stage, "done"));
                }
                return;
            }
            headline(ui, &kit.words.name("unlock", &self.chosen));
            let lesson = kit.words.text("unlock", &self.chosen, "lesson").to_owned();
            let wide = ui.available_width() - 6.0;
            let galley = ui.painter().layout(lesson, Weight::Regular.font(19.0), TEXT, wide - 40.0);
            let (on, _) = ui.allocate_exact_size(vec2(wide, galley.size().y + 30.0), Sense::hover());
            kit.look.plate(ui.painter(), "sunk", on);
            ui.painter().galley(pos2(on.left() + 20.0, on.top() + 14.0), galley, TEXT);
            ui.add_space(12.0);
            story(ui, kit.words.text("unlock", &self.chosen, "story"));
        });
    }
}
