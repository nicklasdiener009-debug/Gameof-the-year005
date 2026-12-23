//! What to fight with and what to wear. A change holds at once; the core refuses it while a sword is drawn nearby.

use crate::kit::*;
use crate::look::*;
use crate::{Door, Next, Screen};
use egui::{vec2, Ui};
use serde_json::json;

/// The rows with their names in `text/gear.json`, as `ff-combat` counts them.
const ROWS: [(&str, &[&str], usize, u64); 5] = [
    // name, choices, which of the four it sets, the number of its first choice
    ("gear.weapon", WEAPONS, 0, 0),
    ("gear.sorcery", STAVES, 0, 7),
    ("gear.head", MAKES, 1, 0),
    ("gear.body", MAKES, 2, 0),
    ("gear.limbs", MAKES, 3, 0),
];
const STAVES: &[&str] = &["gear.gale", "gear.frost", "gear.ember"];
const WEAPONS: &[&str] =
    &["gear.longsword", "gear.axe", "gear.mace", "gear.dagger", "gear.fists", "gear.bow", "gear.shield"];
const MAKES: &[&str] = &["gear.work", "gear.padded", "gear.riveted", "gear.plate"];

#[derive(Default)]
pub struct Gear {
    /// Weapon, head, body, limbs.
    worn: [u64; 4],
}

impl Gear {
    pub fn refresh(&mut self, door: &dyn Door) {
        let answer = door.ask(&json!({"ask": "gear"}));
        self.worn = std::array::from_fn(|i| answer["gear"][i].as_u64().unwrap_or(0));
    }

    pub fn show(&self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("gear.title"), vec2(880.0, 680.0));
        let mut next = if w.closed { Next::Open(Screen::Health) } else { Next::Stay };
        let mut room = w.room;
        for (row, (name, choices, sets, first)) in ROWS.iter().enumerate() {
            let line = cut_top(&mut room, 82.0);
            let p = ui.painter().clone();
            kit.write(&p, line.min, egui::Align2::LEFT_TOP, &kit.say(name), 18.0, HEAD, Weight::Bold);
            let wide = (line.width() / choices.len() as f32).min(170.0);
            for (i, choice) in choices.iter().enumerate() {
                let at = line.min + vec2(i as f32 * wide, 30.0);
                let place = egui::Rect::from_min_size(at, vec2(wide - 8.0, 40.0));
                let chosen = self.worn[*sets] == first + i as u64;
                let kind = if chosen { Kind::Main } else { Kind::Plain };
                // the same words stand in three rows
                let pressed = ui.push_id(row, |ui| kit.button_at(ui, place, &kit.say(choice), kind, true)).inner;
                if pressed.clicked() && !chosen {
                    let mut gear = self.worn;
                    gear[*sets] = first + i as u64;
                    next = Next::Wishes(vec![json!({"do": "equip", "gear": gear})]);
                }
            }
        }
        let p = ui.painter();
        let about = p.layout(kit.say("gear.about"), Weight::Regular.font(BODY), SOFT, room.width());
        p.galley(room.min, about, SOFT);
        next
    }
}
