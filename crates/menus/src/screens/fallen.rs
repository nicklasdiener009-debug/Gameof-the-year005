//! Struck down: by whom, how long it takes to stand again, and where. It opens by itself and goes by itself.

use crate::kit::*;
use crate::look::*;
use crate::{Door, Next};
use egui::{pos2, vec2, Align2, Sense, Ui};
use serde_json::{json, Value};

#[derive(Default)]
pub struct Fallen {
    now: Value,
    /// Since when it is open.
    since: f64,
}

/// Seconds in which a click still belongs to the fight.
const FIGHTS_ON: f64 = 0.5;

impl Fallen {
    pub fn opened(now: f64) -> Self {
        Self { since: now, ..Self::default() }
    }

    pub fn refresh(&mut self, door: &dyn Door) {
        self.now = door.ask(&json!({"ask": "fallen"}));
    }

    /// `left`: seconds until they stand again, as the fight tells it with every picture.
    pub fn show(&self, ui: &mut Ui, kit: &Kit, left: f32, now: f64) -> Next {
        let w = kit.window(ui, &kit.say("fallen.title"), vec2(620.0, 520.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let by = text_of(&self.now["by"]);
        if !by.is_empty() {
            let line = cut_top(&mut room, 28.0);
            let words = kit.say(&format!("fallen.by.{by}"));
            kit.write(ui.painter(), line.left_center(), Align2::LEFT_CENTER, &words, BODY, SOFT, Weight::Regular);
        }
        let line = cut_top(&mut room, 40.0);
        let words = kit.words.with("fallen.up", &[("n", &kit.words.number(f64::from(left.max(0.0).ceil()), 0))]);
        kit.write(ui.painter(), line.left_center(), Align2::LEFT_CENTER, &words, BIG, HEAD, Weight::Bold);
        let line = cut_top(&mut room, 30.0);
        let words = kit.say("fallen.where");
        kit.write(ui.painter(), line.left_center(), Align2::LEFT_CENTER, &words, BODY, TEXT, Weight::Bold);

        let beds = list(&self.now["beds"]);
        if beds.is_empty() {
            let line = cut_bottom(&mut room, 28.0);
            let words = kit.say("fallen.no_beds");
            kit.write_in(ui.painter(), line.min, line.width(), &words, SMALL, SOFT, Weight::Regular);
        }
        let start = (kit.say("fallen.start"), &self.now["start"], Value::Null);
        let beds = beds.iter().map(|b| (kit.say("fallen.bed"), b, b["entity"].clone()));
        scrolled(ui, room, "fallen", |ui| {
            for (name, at, entity) in std::iter::once(start).chain(beds) {
                let (on, _) = ui.allocate_exact_size(vec2(ui.available_width() - 14.0, 52.0), Sense::hover());
                let chosen = self.now["chosen"] == entity;
                let kind = if chosen { Card::Chosen } else { Card::Plain };
                let id = ui.scope_id().with(entity.to_string());
                if kit.card(ui, on, id, &name, kind).clicked() && !chosen && now - self.since > FIGHTS_ON {
                    next = Next::Wish(json!({"do": "wake_at", "entity": entity}));
                }
                let (p, x, wide) = (ui.painter(), on.left() + 14.0, on.width() - 28.0);
                kit.write_in(p, pos2(x, on.top() + 7.0), wide, &name, BODY, TEXT, Weight::Bold);
                let way = kit.say(&format!("notebook.way.{}", num(&at["eighth"])));
                let far = kit.words.number(num(&at["m"]), 0);
                let mut about = kit.words.with("fallen.away", &[("m", &far), ("way", &way)]);
                if chosen {
                    about = format!("{} · {about}", kit.say("fallen.here"));
                }
                kit.write_in(p, pos2(x, on.top() + 29.0), wide, &about, SMALL, SOFT, Weight::Regular);
            }
        });
        next
    }
}
