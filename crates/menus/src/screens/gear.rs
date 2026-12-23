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
/// The bit of the weapon that says it is a fine one, as `ff-combat` sets it.
const FINE: u64 = 0x80;
const STAVES: &[&str] = &["gear.gale", "gear.frost", "gear.ember"];
const WEAPONS: &[&str] =
    &["gear.longsword", "gear.axe", "gear.mace", "gear.dagger", "gear.fists", "gear.bow", "gear.shield"];
const MAKES: &[&str] = &["gear.work", "gear.padded", "gear.riveted", "gear.plate"];

#[derive(Default)]
pub struct Gear {
    /// Weapon, head, body, limbs.
    worn: [u64; 4],
    /// The weapon in the hand is a fine one.
    fine: bool,
    /// What there is of every good that gear is put on from, as the core answered.
    armory: Vec<serde_json::Value>,
}

impl Gear {
    pub fn refresh(&mut self, door: &dyn Door) {
        let answer = door.ask(&json!({"ask": "gear"}));
        self.worn = std::array::from_fn(|i| answer["gear"][i].as_u64().unwrap_or(0));
        (self.fine, self.worn[0]) = (self.worn[0] & FINE != 0, self.worn[0] & !FINE);
        self.armory = answer["armory"].as_array().cloned().unwrap_or_default();
    }

    /// What the core told of the goods that a choice takes.
    fn of(&self, sets: usize, choice: u64) -> Option<&serde_json::Value> {
        self.armory.iter().find(|a| a["sets"] == sets as u64 && a["choice"] == choice)
    }

    /// The line under a choice: what there is of the goods it takes. `None` for the free ones.
    fn holds(&self, kit: &Kit, sets: usize, choice: u64) -> Option<String> {
        let of = self.of(sets, choice)?;
        let number = |key: &str| of[key].as_u64().unwrap_or(0).to_string();
        let gaps = [("left", number("left")), ("n", number("bag")), ("team", number("mark"))];
        let gaps = gaps.each_ref().map(|(gap, words)| (*gap, words.as_str()));
        let key = if of["own"] != 0 {
            if of["mark"] != 0 {
                "gear.theirs"
            } else {
                "gear.own"
            }
        } else if of["bag"] != 0 {
            "gear.bag"
        } else if sets == 0 {
            return None;
        } else {
            "gear.none"
        };
        Some(kit.words.with(key, &gaps))
    }

    pub fn show(&self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("gear.title"), vec2(880.0, 680.0));
        let mut next = if w.closed { Next::Open(Screen::Health) } else { Next::Stay };
        let mut room = w.room;
        for (row, (name, choices, sets, first)) in ROWS.iter().enumerate() {
            let line = cut_top(&mut room, 82.0);
            let p = ui.painter().clone();
            kit.write(&p, line.min, egui::Align2::LEFT_TOP, &kit.say(name), 18.0, HEAD, Weight::Bold);
            // the piece that is on can be mended beside the name of its row
            let on = self.of(*sets, self.worn[*sets]).filter(|_| *sets != 0 || self.fine);
            if let Some((item, cost)) = on.and_then(|of| mending(kit, of)) {
                let place = egui::Rect::from_min_size(line.min + vec2(200.0, -4.0), vec2(line.width() - 200.0, 30.0));
                let words = kit.words.with("gear.mend", &[("cost", &cost)]);
                if ui.push_id(("mend", row), |ui| kit.button_at(ui, place, &words, Kind::Plain, true)).inner.clicked() {
                    next = Next::Wishes(vec![json!({"do": "mend", "item": item})]);
                }
            }
            let wide = (line.width() / choices.len() as f32).min(170.0);
            for (i, choice) in choices.iter().enumerate() {
                let at = line.min + vec2(i as f32 * wide, 30.0);
                let place = egui::Rect::from_min_size(at, vec2(wide - 8.0, 40.0));
                let chosen = self.worn[*sets] == first + i as u64;
                let kind = if chosen { Kind::Main } else { Kind::Plain };
                // the same words stand in three rows
                let pressed = ui.push_id(row, |ui| kit.button_at(ui, place, &kit.say(choice), kind, true)).inner;
                if let Some(words) = self.holds(kit, *sets, first + i as u64) {
                    let under = egui::pos2(place.center().x, place.bottom() + 2.0);
                    kit.write(&p, under, egui::Align2::CENTER_TOP, &words, 13.0, SOFT, Weight::Regular);
                }
                // choosing the plain weapon again takes up a fine one that has come into the bag
                let better = *sets == 0 && !self.fine && self.holds(kit, 0, first + i as u64).is_some();
                if pressed.clicked() && (!chosen || better) {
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

/// The goods of a piece that can be mended, and what that costs, in words.
fn mending(kit: &Kit, of: &serde_json::Value) -> Option<(String, String)> {
    let cost = of["cost"].as_array()?.iter().filter_map(|s| {
        let item = s["item"].as_str()?;
        let amount = s["amount"].as_u64()?;
        Some(format!("{amount} {}", kit.words.name("item", item)))
    });
    let cost = cost.collect::<Vec<_>>().join(", ");
    (!cost.is_empty()).then_some((of["item"].as_str()?.to_owned(), cost))
}
