//! The workshop of the gear screen: a weapon is put together from a head, a grip and a fitting, a piece of armour from
//! its make and a lining. Each card says what it takes of the bag, and the page beside them what the piece will do, next
//! to the one in use. Then it is smithed, see `smith`.

use super::gear::{Gear, Parts, Way, MAKES, PLACES, WEAPONS};
use super::smith::{Looks, Smithing};
use crate::kit::*;
use crate::look::*;
use egui::{pos2, vec2, Align2, Color32, Rect, Ui, Vec2};

/// As `ff-combat` counts them and the balance data names them.
pub(super) const HEADS: [&str; 7] = ["steel", "oak", "iron", "bronze", "crucible", "damask", "sky"];
pub(super) const GRIPS: [&str; 4] = ["plain", "bound", "long", "short"];
pub(super) const FITTINGS: [&str; 4] = ["plain", "counterweight", "heavy", "broad"];
pub(super) const LINES: [&str; 4] = ["plain", "leather", "quilted", "strapped"];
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
    Make(Smithing),
}

/// What is being put together.
#[derive(Clone, Copy)]
pub(super) enum Making {
    Weapon(Way),
    Armour(Suit),
}

/// A piece of armour: its place from 1, its make and its lining.
#[derive(Clone, Copy, PartialEq)]
pub(super) struct Suit {
    pub place: usize,
    pub make: u64,
    pub line: u8,
}

impl Suit {
    /// As the core counts what is made, above the weapons.
    pub fn what(self) -> u64 {
        16 | (self.place as u64 - 1) << 2 | self.make
    }
}

/// The goods that a choice takes, how many, and how many there are.
type Takes<'a> = Option<(&'a str, f64, f64)>;
const GAP: f32 = 9.0;

fn split(line: Rect, n: usize, of: usize) -> Rect {
    let wide = (line.width() - GAP * (of as f32 - 1.0)) / of as f32;
    Rect::from_min_size(line.min + vec2(n as f32 * (wide + GAP), 0.0), vec2(wide, line.height()))
}

fn title(ui: &Ui, kit: &Kit, room: &mut Rect, key: &str) {
    let head = cut_top(room, 26.0);
    kit.write(ui.painter(), head.min, Align2::LEFT_TOP, &kit.say(key), 17.0, HEAD, Weight::Bold);
    crate::fine::rod(ui.painter(), head.min + vec2(0.0, 22.0), head.width() - 4.0);
}

/// A line of cards that say what they take. Gives the one that was pressed and the one the pointer is on.
fn goods_cards(
    ui: &Ui,
    kit: &Kit,
    line: Rect,
    of: &str,
    cards: &[(String, Takes)],
    chosen: usize,
) -> (Option<usize>, Option<usize>) {
    let p = ui.painter();
    let (mut pressed, mut over) = (None, None);
    for (n, (words, takes)) in cards.iter().enumerate() {
        let on = split(line, n, cards.len());
        let card = if chosen == n { Card::Chosen } else { Card::Plain };
        let r = kit.card(ui, on, ui.scope_id().with((of, n)), words, card);
        pressed = r.clicked().then_some(n).or(pressed);
        over = (r.hovered() || r.has_focus()).then_some(n).or(over);
        let inner = on.shrink2(vec2(6.0, 7.0));
        let (told, ink) = match takes {
            Some((item, need, have)) => {
                let side = (inner.height() - 40.0).clamp(20.0, 72.0);
                let middle = pos2(on.center().x, inner.top() + (inner.height() - 38.0) / 2.0);
                let icon = Rect::from_center_size(middle, Vec2::splat(side));
                kit.draw_icon(p, &format!("item.{item}"), icon, Color32::WHITE);
                let gaps = [("need", need.to_string()), ("have", have.to_string())];
                let gaps = gaps.each_ref().map(|(gap, words)| (*gap, words.as_str()));
                (kit.words.with("gear.make.takes", &gaps), if have >= need { SOFT } else { BAD })
            }
            None => (kit.say("gear.make.nothing"), SOFT),
        };
        let at = inner.center_bottom() - vec2(0.0, 17.0);
        kit.write(p, at, Align2::CENTER_BOTTOM, words, BODY, TEXT, Weight::Bold);
        kit.write(p, inner.center_bottom(), Align2::CENTER_BOTTOM, &told, 13.0, ink, Weight::Medium);
    }
    (pressed, over)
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

pub(super) fn line_name(kit: &Kit, line: u8) -> String {
    kit.say(&format!("gear.line.{}", LINES[usize::from(line) % 4]))
}

impl Gear {
    fn takes(&self, weapon: u64, row: usize, choice: usize) -> Takes<'_> {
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
        title(ui, kit, &mut room, "gear.make.weapon");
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
            title(ui, kit, &mut room, &format!("gear.make.{of}"));
            let left = (ROWS.len() - row) as f32;
            // under every title and every line of cards there is a gap of 12
            let tall = (room.height() - 50.0 * (left - 1.0)) / left;
            let line = cut_top(&mut room, tall.clamp(70.0, 128.0));
            let one = |n| (part_name(kit, row, n as u8), self.takes(way.weapon, row, n));
            let cards: Vec<_> = (0..names.len()).map(one).collect();
            let (pressed, over) = goods_cards(ui, kit, line, of, &cards, parts[row].into());
            if let Some(n) = pressed {
                parts[row] = n as u8;
            }
            if let Some(n) = over {
                about = format!("gear.{of}.{}.how", names[n]);
            }
        }
        way.parts = Some(parts);
        (way, kit.say(&about))
    }

    /// The goods that a make of armour takes in this place, and those of a lining.
    fn makes(&self, place: usize, make: u64) -> Takes<'_> {
        let good = &self.goods[4][make as usize];
        let need = self.numbers[format!("forge_{}_{}", MAKES[make as usize % 4], PLACES[place])].as_f64()?;
        Some((good["item"].as_str()?, need, num(&good["amount"])))
    }

    fn lines(&self, line: usize) -> Takes<'_> {
        let good = &self.goods[5][line];
        Some((good["item"].as_str()?, self.numbers["forge_lining"].as_f64()?, num(&good["amount"])))
    }

    /// The bag has it all, also when make and lining are of the same goods.
    fn enough_for(&self, suit: Suit) -> bool {
        let Some((item, need, have)) = self.makes(suit.place, suit.make) else { return false };
        self.lines(suit.line.into())
            .is_none_or(|(other, lining, there)| there >= lining && (other != item || have >= need + lining))
            && have >= need
    }

    /// The same for armour: its place, its make and its lining.
    pub(super) fn armoury(&self, ui: &Ui, kit: &Kit, mut room: Rect, mut suit: Suit) -> (Suit, String) {
        let p = ui.painter().clone();
        let mut about = format!("gear.how.{}", MAKES[suit.make as usize % 4]);
        title(ui, kit, &mut room, "gear.make.place");
        let line = cut_top(&mut room, 118.0);
        for (n, place) in PLACES.iter().enumerate().skip(1) {
            let on = split(line, n - 1, 3);
            let name = kit.say(&format!("gear.{place}"));
            let card = if suit.place == n { Card::Chosen } else { Card::Plain };
            if kit.card(ui, on, ui.scope_id().with(("place", n)), &name, card).clicked() {
                suit.place = n;
            }
            let inner = on.shrink2(vec2(4.0, 7.0));
            let icon = Rect::from_center_size(pos2(on.center().x, inner.top() + 40.0), Vec2::splat(78.0));
            kit.draw_icon(&p, &self.picture(n, suit.make), icon, Color32::WHITE);
            kit.write(&p, inner.center_bottom(), Align2::CENTER_BOTTOM, &name, BODY, TEXT, Weight::Bold);
        }
        title(ui, kit, &mut room, "gear.make.make");
        let line = cut_top(&mut room, 128.0);
        let one = |make: u64| (kit.say(&format!("gear.{}", MAKES[make as usize])), self.makes(suit.place, make));
        let cards: Vec<_> = (1..4).map(one).collect();
        let (pressed, over) = goods_cards(ui, kit, line, "make", &cards, suit.make as usize - 1);
        if let Some(n) = over {
            about = format!("gear.how.{}", MAKES[n + 1]);
        }
        title(ui, kit, &mut room, "gear.make.line");
        let line = cut_top(&mut room, 128.0);
        let one = |n: usize| (line_name(kit, n as u8), self.lines(n));
        let cards: Vec<_> = (0..4).map(one).collect();
        let (lined, over) = goods_cards(ui, kit, line, "line", &cards, suit.line.into());
        if let Some(n) = over {
            about = format!("gear.line.{}.how", LINES[n]);
        }
        suit.make = pressed.map_or(suit.make, |n| n as u64 + 1);
        suit.line = lined.map_or(suit.line, |n| n as u8);
        (suit, kit.say(&about))
    }

    /// How the piece looks on the anvil, and what is put to it at the end.
    pub(super) fn looks(&self, kit: &Kit, making: Making) -> Looks {
        let item = |takes: Takes| takes.map(|(item, ..)| item.to_owned());
        match making {
            Making::Weapon(way) => {
                let [_, grip, fitting] = way.parts.unwrap_or_default();
                let salt = if way.weapon >= 7 { self.takes(way.weapon, 3, 0) } else { None };
                let all = [self.takes(way.weapon, 1, grip.into()), self.takes(way.weapon, 2, fitting.into()), salt];
                Looks {
                    name: name_of(kit, way),
                    picture: self.picture_of(way),
                    tint: tint(way),
                    parts: all.into_iter().filter_map(item).collect(),
                }
            }
            Making::Armour(suit) => Looks {
                name: self.name(kit, suit.place, suit.make),
                picture: self.picture(suit.place, suit.make),
                tint: Color32::WHITE,
                parts: item(self.lines(suit.line.into())).into_iter().collect(),
            },
        }
    }

    /// The page beside the cards: what it will do, what a staff takes besides, and the two buttons.
    pub(super) fn bench(&self, ui: &Ui, kit: &Kit, place: Rect, making: Making) -> Option<Bench> {
        let mut room = kit.hollow(ui.painter(), place);
        let foot = cut_bottom(&mut room, 38.0);
        let mut pressed = None;
        let (left, right) = (foot.with_max_x(foot.left() + foot.width() * 0.36), foot);
        if kit.button_at(ui, left, &kit.say("gear.make.back"), Kind::Plain, true).clicked() {
            pressed = Some(Bench::Back);
        }
        let mut salt = None;
        let (ready, smithing) = match making {
            Making::Weapon(way) => {
                let parts = way.parts.unwrap_or_default();
                salt = if way.weapon >= 7 { self.takes(way.weapon, 3, 0) } else { None };
                let ready = salt.is_none_or(|(_, need, have)| have >= need);
                let all = (0..3).all(|row| self.enough(way.weapon, row, parts[row].into()));
                (ready && all, Smithing::new(way.weapon, packed(parts), false))
            }
            // the first make is sewn
            Making::Armour(suit) => (self.enough_for(suit), Smithing::new(suit.what(), suit.line, suit.make == 1)),
        };
        let right = right.with_min_x(left.right() + 8.0);
        if kit.button_at(ui, right, &kit.say("gear.make.now"), Kind::Main, ready).clicked() {
            pressed = Some(Bench::Make(smithing));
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
        match making {
            Making::Weapon(way) => {
                self.describe(ui, kit, room, way, Some(extras(kit, way.parts.unwrap_or_default())));
            }
            Making::Armour(suit) => self.describe_armour(ui, kit, room, suit, Some(line_name(kit, suit.line))),
        }
        pressed
    }
}
