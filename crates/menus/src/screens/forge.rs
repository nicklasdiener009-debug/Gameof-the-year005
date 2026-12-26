//! The workshop of the gear screen: a weapon is put together from a head, a grip and a fitting. Each card says what it
//! takes of the bag, and the page beside them what the weapon will do, next to the one in the hand.

use super::gear::{Gear, Parts, Way, WEAPONS};
use crate::kit::*;
use crate::look::*;
use egui::{pos2, vec2, Align2, Color32, Rect, Ui, Vec2};
use serde_json::{json, Value};

/// As `ff-combat` counts them and the balance data names them.
pub(super) const HEADS: [&str; 7] = ["steel", "oak", "iron", "bronze", "crucible", "damask", "sky"];
pub(super) const GRIPS: [&str; 4] = ["plain", "bound", "long", "short"];
pub(super) const FITTINGS: [&str; 4] = ["plain", "counterweight", "heavy", "broad"];
/// The colours of the heads on their pictures.
const TINTS: [[u8; 3]; 7] = [
    [255, 255, 255],
    [205, 155, 100],
    [175, 172, 178],
    [235, 180, 100],
    [195, 212, 245],
    [180, 180, 225],
    [150, 222, 245],
];
/// The three lists of cards: what they set, and how it is called in the texts.
const ROWS: [(&str, &[&str]); 3] = [("head", &HEADS), ("grip", &GRIPS), ("fitting", &FITTINGS)];

/// What was pressed beside the workshop.
pub(super) enum Bench {
    Back,
    Make(Value),
}

/// In 7 bits, as the core has them.
fn packed([head, grip, fitting]: Parts) -> u8 {
    head | grip << 3 | fitting << 5
}

pub(super) fn unpacked(n: u8) -> Parts {
    [n & 7, n >> 3 & 3, n >> 5]
}

pub(super) fn tint(way: Way) -> Color32 {
    let [r, g, b] = way.parts.map_or(TINTS[0], |[head, ..]| TINTS[usize::from(head) % 7]);
    Color32::from_rgb(r, g, b)
}

fn part_name(kit: &Kit, row: usize, choice: u8) -> String {
    let (of, names) = ROWS[row];
    kit.say(&format!("gear.{of}.{}", names[usize::from(choice) % names.len()]))
}

/// "Oak Longsword", or only "Longsword" for a plain one.
pub(super) fn name_of(kit: &Kit, way: Way) -> String {
    let weapon = kit.say(&format!("gear.{}", WEAPONS[way.weapon as usize % 10].0));
    match way.parts {
        Some([head, ..]) => kit.words.with("gear.made", &[("head", &part_name(kit, 0, head)), ("weapon", &weapon)]),
        None => weapon,
    }
}

/// Its grip and its fitting in words.
pub(super) fn extras(kit: &Kit, [_, grip, fitting]: Parts) -> String {
    format!("{}, {}", part_name(kit, 1, grip), part_name(kit, 2, fitting))
}

impl Gear {
    /// The goods that one part takes, how many, and how many there are.
    fn takes(&self, weapon: u64, row: usize, choice: usize) -> Option<(&str, f64, f64)> {
        let good = &self.goods[row][choice];
        let need = match row {
            0 => format!("forge_{}_head", WEAPONS[weapon as usize % 10].1),
            1 => "forge_grip".into(),
            2 => "forge_fitting".into(),
            _ => "forge_salt".into(),
        };
        Some((good["item"].as_str()?, self.numbers[need].as_f64()?, num(&good["amount"])))
    }

    fn enough(&self, weapon: u64, row: usize, choice: usize) -> bool {
        self.takes(weapon, row, choice).is_none_or(|(_, need, have)| have >= need)
    }

    /// What of each part there is enough for in the bag, to begin with.
    pub(super) fn at_hand(&self, weapon: u64) -> Parts {
        std::array::from_fn(|row| {
            let first = (0..ROWS[row].1.len()).find(|n| self.enough(weapon, row, *n));
            // what the woods give, when there is nothing yet
            first.unwrap_or(usize::from(row == 0)) as u8
        })
    }

    /// The cards. Gives what is chosen, and a line about what the pointer is on.
    pub(super) fn workshop(&self, ui: &Ui, kit: &Kit, mut room: Rect, mut way: Way) -> (Way, String) {
        let p = ui.painter().clone();
        let mut parts = way.parts.unwrap_or_default();
        let mut about = format!("gear.head.{}.how", HEADS[usize::from(parts[0]) % 7]);
        let title = |room: &mut Rect, key: &str| {
            let head = cut_top(room, 26.0);
            kit.write(&p, head.min, Align2::LEFT_TOP, &kit.say(key), 17.0, HEAD, Weight::Bold);
            crate::fine::rod(&p, head.min + vec2(0.0, 22.0), head.width() - 4.0);
        };
        let gap = 9.0;
        let split = |line: Rect, n: usize, of: usize| {
            let wide = (line.width() - gap * (of as f32 - 1.0)) / of as f32;
            Rect::from_min_size(line.min + vec2(n as f32 * (wide + gap), 0.0), vec2(wide, line.height()))
        };
        title(&mut room, "gear.make.weapon");
        let line = cut_top(&mut room, 78.0);
        let kinds: Vec<u64> = (0..WEAPONS.len() as u64).filter(|w| self.of(0, *w).is_some()).collect();
        for (n, &weapon) in kinds.iter().enumerate() {
            let on = split(line, n, kinds.len());
            let kind = WEAPONS[weapon as usize].0;
            let name = kit.say(&format!("gear.{kind}"));
            let card = if way.weapon == weapon { Card::Chosen } else { Card::Plain };
            let r = kit.card(ui, on, ui.scope_id().with(("kind", weapon)), &name, card);
            if r.clicked() {
                way.weapon = weapon;
            }
            if r.hovered() || r.has_focus() {
                about = format!("gear.how.{kind}");
            }
            let inner = on.shrink2(vec2(4.0, 6.0));
            let icon = Rect::from_center_size(pos2(on.center().x, inner.top() + 24.0), Vec2::splat(46.0));
            kit.draw_icon(&p, &format!("arms.{kind}"), icon, Color32::WHITE);
            kit.write(&p, inner.center_bottom(), Align2::CENTER_BOTTOM, &name, SMALL, TEXT, Weight::Bold);
        }
        for (row, (of, names)) in ROWS.into_iter().enumerate() {
            title(&mut room, &format!("gear.make.{of}"));
            let left = (ROWS.len() - row) as f32;
            // under every title and every line of cards there is a gap of 12
            let tall = (room.height() - 50.0 * (left - 1.0)) / left;
            let line = cut_top(&mut room, tall.clamp(70.0, 128.0));
            for (n, name) in names.iter().enumerate() {
                let on = split(line, n, names.len());
                let words = part_name(kit, row, n as u8);
                let card = if usize::from(parts[row]) == n { Card::Chosen } else { Card::Plain };
                let r = kit.card(ui, on, ui.scope_id().with((of, n)), &words, card);
                if r.clicked() {
                    parts[row] = n as u8;
                }
                if r.hovered() || r.has_focus() {
                    about = format!("gear.{of}.{name}.how");
                }
                let inner = on.shrink2(vec2(6.0, 7.0));
                let (item, takes, ink) = match self.takes(way.weapon, row, n) {
                    Some((item, need, have)) => {
                        let gaps = [("need", need.to_string()), ("have", have.to_string())];
                        let gaps = gaps.each_ref().map(|(gap, words)| (*gap, words.as_str()));
                        let ink = if have >= need { SOFT } else { BAD };
                        (Some(item), kit.words.with("gear.make.takes", &gaps), ink)
                    }
                    None => (None, kit.say("gear.make.nothing"), SOFT),
                };
                if let Some(item) = item {
                    let side = (inner.height() - 40.0).clamp(20.0, 72.0);
                    let icon = Rect::from_center_size(
                        pos2(on.center().x, inner.top() + (inner.height() - 38.0) / 2.0),
                        Vec2::splat(side),
                    );
                    kit.draw_icon(&p, &format!("item.{item}"), icon, Color32::WHITE);
                }
                let at = inner.center_bottom() - vec2(0.0, 17.0);
                kit.write(&p, at, Align2::CENTER_BOTTOM, &words, BODY, TEXT, Weight::Bold);
                kit.write(&p, inner.center_bottom(), Align2::CENTER_BOTTOM, &takes, 13.0, ink, Weight::Medium);
            }
        }
        way.parts = Some(parts);
        (way, kit.say(&about))
    }

    /// The page beside the cards: what it will do, what a staff takes besides, and the two buttons.
    pub(super) fn bench(&self, ui: &Ui, kit: &Kit, place: Rect, way: Way) -> Option<Bench> {
        let mut room = kit.hollow(ui.painter(), place);
        let parts = way.parts.unwrap_or_default();
        let foot = cut_bottom(&mut room, 38.0);
        let mut pressed = None;
        let (left, right) = (foot.with_max_x(foot.left() + foot.width() * 0.36), foot);
        if kit.button_at(ui, left, &kit.say("gear.make.back"), Kind::Plain, true).clicked() {
            pressed = Some(Bench::Back);
        }
        let salt = if way.weapon >= 7 { self.takes(way.weapon, 3, 0) } else { None };
        let mut ready = salt.is_none_or(|(_, need, have)| have >= need);
        ready &= (0..3).all(|row| self.enough(way.weapon, row, parts[row].into()));
        let right = right.with_min_x(left.right() + 8.0);
        if kit.button_at(ui, right, &kit.say("gear.make.now"), Kind::Main, ready).clicked() {
            pressed = Some(Bench::Make(json!({"do": "forge", "weapon": way.weapon, "parts": packed(parts)})));
        }
        if let Some((item, need, have)) = salt {
            let line = cut_bottom(&mut room, 28.0);
            let name = kit.words.name("item", item);
            let gaps = [("item", name), ("need", need.to_string()), ("have", have.to_string())];
            let gaps = gaps.each_ref().map(|(gap, words)| (*gap, words.as_str()));
            let ink = if have >= need { SOFT } else { BAD };
            let words = kit.words.with("gear.make.besides", &gaps);
            kit.write_in(ui.painter(), line.min, line.width(), &words, SMALL, ink, Weight::Medium);
        }
        room.max.y -= 8.0;
        self.describe(ui, kit, room, way, Some(extras(kit, parts)));
        pressed
    }
}
