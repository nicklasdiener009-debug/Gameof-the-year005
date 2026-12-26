//! What to fight with and what to wear: the player as they stand, what there is for one place of the body, and what
//! it does. A change holds at once; the core refuses it while a sword is drawn nearby.

use super::forge::{extras, line_name, name_of, tint, unpacked, Bench, Making, Suit, FITTINGS, GRIPS, HEADS, LINES};
use super::smith::{Looks, Pace, Smithing, Step};
use crate::kit::*;
use crate::look::*;
use crate::{Door, Next, Want};
use egui::{pos2, vec2, Align2, Color32, Painter, Rect, Sense, Stroke, Ui, Vec2};
use serde_json::{json, Value};

/// The four places in the order of the core, with their names in `text/gear.json`.
pub(super) const PLACES: [&str; 4] = ["weapon", "head", "body", "limbs"];
/// As `ff-combat` counts them: the name here, and the one in the balance data.
pub(super) const WEAPONS: [(&str, &str); 10] = [
    ("longsword", "weapon"),
    ("axe", "axe"),
    ("mace", "mace"),
    ("dagger", "dagger"),
    ("fists", "fists"),
    ("bow", "bow"),
    ("shield", "shield"),
    ("gale", "gale"),
    ("frost", "frost"),
    ("ember", "ember"),
];
pub(super) const MAKES: [&str; 4] = ["work", "padded", "riveted", "plate"];
/// What there is without making it.
const FREE: [&str; 4] = ["", "arms.work_cap", "arms.work_coat", "arms.work_hose"];
/// The bit of the weapon that says it is a fine one, as `ff-combat` sets it.
const FINE: u64 = 0x80;

#[derive(Default)]
pub struct Gear {
    /// Weapon, head, body, limbs.
    worn: [u64; 4],
    /// What lies under the armour of head, body and limbs.
    lines: [u8; 3],
    /// The weapon in the hand is a made one, and of these parts: head, grip and fitting as `ff-combat` counts them.
    fine: bool,
    parts: Parts,
    /// The weapons and the armour that the player owns, and the goods that new ones take, as the core answered.
    weapons: Vec<Value>,
    pub(super) goods: Value,
    /// What is being put together, while the workshop is open.
    making: Option<Making>,
    /// The piece in the fire or under the hammer.
    smith: Option<(Smithing, Looks)>,
    look: [u8; 3],
    /// What there is of every good that gear is put on from, as the core answered.
    armory: Vec<Value>,
    /// The balance numbers of fights.
    pub(super) numbers: Value,
    /// The place whose choices are shown.
    open: usize,
}

pub(super) type Parts = [u8; 3];

/// A weapon to compare: which one, and what it is made of. None: a plain one.
#[derive(Clone, Copy, PartialEq)]
pub(super) struct Way {
    pub weapon: u64,
    pub parts: Option<Parts>,
}

/// One line of numbers in the detail: its name, how long its bar is, that of what is worn now, and the number in words.
pub(super) struct Fact {
    name: &'static str,
    part: f64,
    now: f64,
    words: String,
    bad: bool,
}

impl Gear {
    pub fn refresh(&mut self, door: &dyn Door) {
        let mut answer = door.ask(&json!({"ask": "gear"}));
        self.worn = std::array::from_fn(|i| answer["gear"][i].as_u64().unwrap_or(0));
        (self.fine, self.worn[0]) = (self.worn[0] & FINE != 0, self.worn[0] & !FINE);
        // the parts of the weapon stand above the makes of the armour
        self.parts = std::array::from_fn(|i| (self.worn[i + 1] >> 4) as u8);
        self.lines = std::array::from_fn(|i| (self.worn[i + 1] >> 2 & 3) as u8);
        self.worn[1..].iter_mut().for_each(|make| *make &= 3);
        self.weapons = answer["weapons"].as_array().cloned().unwrap_or_default();
        self.goods = answer["goods"].take();
        self.armory = answer["armory"].as_array().cloned().unwrap_or_default();
        self.numbers = answer["numbers"].take();
        let answer = door.ask(&json!({"ask": "character"}));
        self.look = std::array::from_fn(|i| answer["look"][i].as_u64().unwrap_or(0) as u8);
    }

    /// What the core told of the goods that a choice takes. None: it is free.
    pub(super) fn of(&self, place: usize, choice: u64) -> Option<&Value> {
        self.armory.iter().find(|a| a["sets"] == place as u64 && a["choice"] == choice)
    }

    /// The player has the made piece, worn before or in the bag.
    fn made(&self, place: usize, choice: u64) -> Option<&Value> {
        self.of(place, choice).filter(|of| num(&of["own"]) + num(&of["bag"]) > 0.0)
    }

    fn number(&self, id: &str) -> Option<f64> {
        self.numbers[format!("fight_{id}")].as_f64()
    }

    /// What there is of the goods it takes, in words. None: nothing is needed, or a plain weapon.
    fn holds(&self, kit: &Kit, place: usize, choice: u64) -> Option<String> {
        let of = self.of(place, choice)?;
        let number = |key: &str| num(&of[key]).to_string();
        if num(&of["own"]) > 1.0 {
            return Some(kit.words.with("gear.several", &[("n", &number("own"))]));
        }
        let gaps = [("left", number("left")), ("n", number("bag")), ("team", number("mark"))];
        let gaps = gaps.each_ref().map(|(gap, words)| (*gap, words.as_str()));
        let key = match (num(&of["own"]) > 0.0, num(&of["mark"]) > 0.0, num(&of["bag"]) > 0.0) {
            (true, true, _) => "gear.theirs",
            (true, false, _) => "gear.own",
            (false, _, true) => "gear.bag",
            _ if place == 0 && self.free() => "gear.plain",
            _ => "gear.make_it",
        };
        Some(kit.words.with(key, &gaps))
    }

    /// Plain weapons are for everybody. Else only bare hands are.
    fn free(&self) -> bool {
        self.number("weapons_are_made").unwrap_or(0.0) == 0.0
    }

    /// What is in the hand.
    fn held(&self) -> Way {
        Way { weapon: self.worn[0], parts: self.fine.then_some(self.parts) }
    }

    /// What the core shall be told that is worn: `weapon` in the hand, or as it is.
    fn wish(&self, weapon: Option<Way>) -> [u64; 4] {
        let way = weapon.unwrap_or_else(|| self.held());
        let mut gear = self.worn;
        gear[0] = way.weapon | if way.parts.is_some() { FINE } else { 0 };
        for (n, part) in way.parts.unwrap_or_default().into_iter().enumerate() {
            gear[n + 1] |= u64::from(self.lines[n]) << 2 | u64::from(part) << 4;
        }
        gear
    }

    /// The same for the open place, which is one of armour.
    fn dress(&self, make: u64, line: u8) -> Next {
        let mut gear = self.wish(None);
        gear[self.open] = gear[self.open] & !15 | make | u64::from(line) << 2;
        Next::Wishes(vec![json!({"do": "equip", "gear": gear})])
    }

    fn choices(place: usize) -> usize {
        if place == 0 {
            WEAPONS.len()
        } else {
            MAKES.len()
        }
    }

    fn short(kit: &Kit, place: usize, choice: u64) -> String {
        let name = if place == 0 { WEAPONS[choice as usize % 10].0 } else { MAKES[choice as usize % 4] };
        kit.say(&format!("gear.{name}"))
    }

    pub(super) fn name(&self, kit: &Kit, place: usize, choice: u64) -> String {
        match self.of(place, choice).filter(|_| place != 0 || self.made(place, choice).is_some()) {
            Some(of) => kit.words.name("item", text_of(&of["item"])),
            None if place != 0 && choice == 0 => kit.say(&format!("gear.free.{}", PLACES[place])),
            None => Self::short(kit, place, choice),
        }
    }

    pub(super) fn picture(&self, place: usize, choice: u64) -> String {
        match self.of(place, choice).filter(|_| place != 0 || self.made(place, choice).is_some()) {
            Some(of) => format!("item.{}", text_of(&of["item"])),
            None if place == 0 => format!("arms.{}", WEAPONS[choice as usize % 10].0),
            None => FREE[place].to_owned(),
        }
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("gear.title"), vec2(1140.0, 676.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let whole = room.width();
        let foot = cut_bottom(&mut room, 26.0);
        let p = ui.painter().clone();
        if let Some((smithing, looks)) = &mut self.smith {
            kit.write_in(&p, foot.min + vec2(0.0, 8.0), whole, &kit.say("smith.about"), SMALL, SOFT, Weight::Regular);
            match smithing.show(ui, kit, room, &Pace::read(&self.numbers), looks) {
                Step::Goes => {}
                Step::Sounds(sound) => next = Next::Want(Want::Sound(sound)),
                Step::Made(work) => {
                    let wish = json!({"do": "forge", "weapon": smithing.what, "parts": smithing.parts, "work": work});
                    next = Next::Wishes(vec![wish]);
                }
                Step::Over => (self.smith, self.making) = (None, None),
                Step::Left => self.smith = None,
            }
            return next;
        }
        if let Some(making) = self.making {
            let detail = cut_right(&mut room, whole * 0.275);
            room.max.x -= 14.0;
            let (making, about) = match making {
                Making::Weapon(way) => {
                    let (way, about) = self.workshop(ui, kit, room, way);
                    (Making::Weapon(way), about)
                }
                Making::Armour(suit) => {
                    let (suit, about) = self.armoury(ui, kit, room, suit);
                    (Making::Armour(suit), about)
                }
            };
            self.making = Some(making);
            kit.write_in(&p, foot.min + vec2(0.0, 8.0), whole, &about, SMALL, SOFT, Weight::Regular);
            match self.bench(ui, kit, detail, making) {
                Some(Bench::Back) => self.making = None,
                Some(Bench::Make(smithing)) => self.smith = Some((smithing, self.looks(kit, making))),
                None => {}
            }
            return next;
        }
        kit.write_in(&p, foot.min + vec2(0.0, 8.0), whole, &kit.say("gear.about"), SMALL, SOFT, Weight::Regular);
        let figure = cut_left(&mut room, whole * 0.215);
        let places = cut_left(&mut room, whole * 0.185);
        let detail = cut_right(&mut room, whole * 0.275);
        self.figure(ui, kit, figure);
        self.places(ui, kit, places);
        room.max.x -= 8.0;
        let (shown, chosen) = self.cards(ui, kit, room);
        if let Some(choice) = chosen {
            if self.open != 0 && (self.of(self.open, choice).is_none() || self.made(self.open, choice).is_some()) {
                next = self.dress(choice, self.likely_line(choice));
            } else if self.open != 0 {
                self.making = Some(Making::Armour(Suit { place: self.open, make: choice, line: 0 }));
            } else if self.free() || self.of(0, choice).is_none() || self.made(0, choice).is_some() {
                let gear = self.wish(Some(Way { weapon: choice, parts: None }));
                next = Next::Wishes(vec![json!({"do": "equip", "gear": gear})]);
            } else {
                self.making = Some(Making::Weapon(Way { weapon: choice, parts: Some(self.at_hand(choice)) }));
            }
        }
        match self.detail(ui, kit, detail, shown) {
            Some(Pressed::Mend(item)) => next = Next::Wishes(vec![json!({"do": "mend", "item": item})]),
            Some(Pressed::Take(way)) => {
                next = Next::Wishes(vec![json!({"do": "equip", "gear": self.wish(Some(way))})]);
            }
            Some(Pressed::Line(make, line)) => next = self.dress(make, line),
            Some(Pressed::Workshop(making)) => self.making = Some(making),
            None => {}
        }
        next
    }

    fn figure(&mut self, ui: &Ui, kit: &Kit, room: Rect) {
        let p = ui.painter();
        kit.look.plate(p, "sunk", room);
        let mut inner = room.shrink2(vec2(6.0, 10.0));
        let foot = cut_bottom(&mut inner, 26.0);
        let slows: f64 = self.worn[1..]
            .iter()
            .zip(self.lines)
            .filter_map(|(make, line)| self.of_armour(*make, line, "weight_pct"))
            .sum();
        let words = if slows > 0.0 {
            kit.words.with("gear.slows", &[("n", &slows.to_string())])
        } else {
            kit.say("gear.light")
        };
        kit.write(p, foot.center_bottom(), Align2::CENTER_BOTTOM, &words, SMALL, SOFT, Weight::Medium);
        let on = kit.look.figure.place(inner);
        crate::fine::glow(p, on.center(), on.size() * 0.62, GOLD.gamma_multiply(0.16));
        kit.look.figure.paint(p, on, self.look, [self.worn[1], self.worn[2], self.worn[3]], 1.0);
        // A press on the body shows what there is for that part of it.
        let touch = ui.interact(on, ui.scope_id().with("figure"), Sense::click());
        if let Some(at) = touch.interact_pointer_pos().filter(|_| touch.clicked()) {
            self.open = match (at.y - on.top()) / on.height() {
                y if y < 0.19 => 1,
                y if y < 0.56 => 2,
                _ => 3,
            };
        }
    }

    /// The four places, each with what is on it.
    fn places(&mut self, ui: &Ui, kit: &Kit, room: Rect) {
        let room = room.shrink2(vec2(12.0, 0.0));
        let tall = (room.height() - 30.0) / 4.0;
        for (i, place) in PLACES.into_iter().enumerate() {
            let on = Rect::from_min_size(room.min + vec2(0.0, i as f32 * (tall + 10.0)), vec2(room.width(), tall));
            let kind = if self.open == i { Card::Chosen } else { Card::Plain };
            let name = kit.say(&format!("gear.{place}"));
            if kit.card(ui, on, ui.scope_id().with(("place", place)), &name, kind).clicked() {
                self.open = i;
            }
            let p = ui.painter();
            let inner = on.shrink2(vec2(10.0, 7.0));
            kit.write_in(p, inner.min, inner.width(), &name, SMALL, SOFT, Weight::Medium);
            let size = (tall - 58.0).min(inner.width());
            let picture =
                Rect::from_center_size(pos2(on.center().x, inner.top() + 20.0 + size / 2.0), Vec2::splat(size));
            let plain = i == 0 && !self.fine;
            let key = if plain {
                format!("arms.{}", WEAPONS[self.worn[0] as usize % 10].0)
            } else {
                self.picture(i, self.worn[i])
            };
            let tint = if i == 0 { tint(self.held()) } else { Color32::WHITE };
            kit.draw_icon(p, &key, picture, tint);
            let words = match i {
                0 => name_of(kit, self.held()),
                _ => self.name(kit, i, self.worn[i]),
            };
            let foot = pos2(inner.left(), inner.bottom() - 24.0);
            kit.write_in(p, foot, inner.width(), &words, BODY, TEXT, Weight::Bold);
            if let Some(part) = self.left(i).filter(|_| !plain) {
                let bar = Rect::from_min_max(
                    pos2(inner.left(), inner.bottom() - 2.0),
                    pos2(inner.right(), inner.bottom() + 2.0),
                );
                kit.bar(p, bar, part, if part < 0.25 { BAD } else { GOLD });
            }
        }
    }

    /// The place of the body that an own piece is for: armour counts from 16, four for each place.
    fn place_of(&self, piece: &Value) -> usize {
        match num(&piece["weapon"]) as usize {
            what @ 16.. => (what - 16) / 4 + 1,
            _ => 0,
        }
    }

    /// How much of the piece in use is left. None: it doesn't wear.
    fn left(&self, place: usize) -> Option<f32> {
        let used = |w: &&Value| w["held"] == true && self.place_of(w) == place;
        if let Some(used) = self.weapons.iter().find(used) {
            return Some((num(&used["left"]) / num(&used["full"]).max(1.0)).clamp(0.0, 1.0) as f32);
        }
        let of = self.of(place, self.worn[place]).filter(|of| num(&of["own"]) > 0.0)?;
        let full = "gear_wear_armour";
        Some((num(&of["left"]) / self.numbers[full].as_f64()?.max(1.0)).clamp(0.0, 1.0) as f32)
    }

    /// What there is for the open place. Says which one is looked at, and which one was taken.
    fn cards(&self, ui: &Ui, kit: &Kit, mut room: Rect) -> (u64, Option<u64>) {
        let head = cut_top(&mut room, 30.0);
        let p = ui.painter().clone();
        let words = kit.say(&format!("gear.for.{}", PLACES[self.open]));
        kit.write(&p, head.min, Align2::LEFT_TOP, &words, 18.0, HEAD, Weight::Bold);
        crate::fine::rod(&p, head.min + vec2(0.0, 24.0), head.width() - 4.0);
        room.min.y += 8.0;
        let count = Self::choices(self.open);
        let (across, down) = if self.open == 0 { (3, 4) } else { (2, 2) };
        let gap = 10.0;
        let size = vec2(
            (room.width() - gap * (across as f32 - 1.0)) / across as f32,
            ((room.height() - gap * (down as f32 - 1.0)) / down as f32).min(210.0),
        );
        let (mut shown, mut taken) = (self.worn[self.open], None);
        for n in 0..count as u64 {
            let (x, y) = ((n as usize % across) as f32, (n as usize / across) as f32);
            let on = Rect::from_min_size(room.min + vec2(x * (size.x + gap), y * (size.y + gap)), size);
            let short = Self::short(kit, self.open, n);
            let worn = self.worn[self.open] == n;
            let kind = if worn { Card::Chosen } else { Card::Plain };
            let r = kit.card(ui, on, ui.scope_id().with(("choice", self.open, n)), &short, kind);
            if r.hovered() || r.has_focus() {
                shown = n;
            }
            // choosing the plain weapon again takes up a fine one that has come into the bag
            let better = self.open == 0 && worn && !self.fine && self.made(0, n).is_some();
            let missing = (self.open != 0 || !self.free())
                && self.of(self.open, n).is_some()
                && self.made(self.open, n).is_none();
            if r.clicked() && (!worn || better) {
                taken = Some(n);
            }
            let holds =
                self.holds(kit, self.open, n).filter(|_| self.open != 0 || !self.free() || self.made(0, n).is_some());
            let inner = on.shrink2(vec2(8.0, 6.0));
            let under = if holds.is_some() { 38.0 } else { 22.0 };
            let side = (inner.height() - under).min(inner.width());
            let middle = pos2(on.center().x, inner.top() + (inner.height() - under) / 2.0);
            let tint = if missing { Color32::from_white_alpha(70) } else { Color32::WHITE };
            kit.draw_icon(&p, &self.picture(self.open, n), Rect::from_center_size(middle, Vec2::splat(side)), tint);
            let name = pos2(on.center().x, inner.bottom() - under + 20.0);
            let ink = if missing { SOFT } else { TEXT };
            let size = if size.x < 100.0 { SMALL } else { BODY };
            kit.write(&p, name, Align2::CENTER_BOTTOM, &short, size, ink, Weight::Bold);
            if let Some(words) = holds {
                kit.write(&p, inner.center_bottom(), Align2::CENTER_BOTTOM, &words, 13.0, SOFT, Weight::Regular);
            }
        }
        (shown, taken)
    }

    /// What the shown choice does, beside what is worn now.
    fn detail(&self, ui: &mut Ui, kit: &Kit, place: Rect, shown: u64) -> Option<Pressed> {
        let mut room = kit.hollow(ui.painter(), place);
        let mut pressed = None;
        let worn = shown == self.worn[self.open];
        if self.open == 0 && (worn || self.made(0, shown).is_some()) {
            let foot = cut_bottom(&mut room, 38.0);
            // whoever has bare hands begins with a longsword
            let weapon = if self.of(0, shown).is_some() { shown } else { 0 };
            if kit.button_at(ui, foot, &kit.say("gear.workshop"), Kind::Main, true).clicked() {
                let way = Way { weapon, parts: Some(self.at_hand(weapon)) };
                pressed = Some(Pressed::Workshop(Making::Weapon(way)));
            }
            room.max.y -= 8.0;
        }
        if self.open != 0 {
            let foot = cut_bottom(&mut room, 38.0);
            if kit.button_at(ui, foot, &kit.say("gear.armoury"), Kind::Main, true).clicked() {
                let suit = Suit { place: self.open, make: shown.max(1), line: 0 };
                pressed = Some(Pressed::Workshop(Making::Armour(suit)));
            }
            room.max.y -= 8.0;
        }
        let on = self.of(self.open, shown).filter(|_| worn && (self.open != 0 || self.fine));
        if let Some((item, cost)) = on.and_then(|of| mending(kit, of)) {
            let foot = cut_bottom(&mut room, 60.0);
            let words = kit.words.with("gear.mend_for", &[("cost", &cost)]);
            kit.write_in(ui.painter(), foot.min, foot.width(), &words, SMALL, SOFT, Weight::Regular);
            let button = Rect::from_min_max(pos2(foot.left(), foot.bottom() - 36.0), foot.max);
            if kit.button_at(ui, button, &kit.say("gear.mend"), Kind::Plain, true).clicked() {
                pressed = Some(Pressed::Mend(item));
            }
            room.max.y -= 6.0;
        }
        if self.open == 0 {
            pressed = self.own(ui, kit, &mut room, shown).or(pressed);
            let way = if worn { self.held() } else { self.likely(shown) };
            let holds = self.holds(kit, 0, shown);
            self.describe(ui, kit, room, way, holds);
            return pressed;
        }
        let line = if worn { self.lines[self.open - 1] } else { self.likely_line(shown) };
        let suit = Suit { place: self.open, make: shown, line };
        if shown != 0 {
            pressed = self.own(ui, kit, &mut room, suit.what()).or(pressed);
        }
        let mut holds = self.holds(kit, self.open, shown);
        if line != 0 {
            holds = holds.map(|words| format!("{}, {words}", line_name(kit, line)));
        }
        self.describe_armour(ui, kit, room, suit, holds);
        pressed
    }

    /// A piece of armour and what it does, beside what is worn there.
    pub(super) fn describe_armour(&self, ui: &Ui, kit: &Kit, room: Rect, suit: Suit, holds: Option<String>) {
        let words = kit.say(&format!("gear.how.{}", MAKES[suit.make as usize % 4]));
        let picture = (self.picture(suit.place, suit.make), Color32::WHITE);
        let name = self.name(kit, suit.place, suit.make);
        told(ui, kit, room, picture, &name, holds, words, self.of_make(kit, suit));
    }

    /// The lining of the most worn own piece of this make for the open place. What comes from the bag has none.
    fn likely_line(&self, make: u64) -> u8 {
        let what = Suit { place: self.open, make, line: 0 }.what();
        let own = self.weapons.iter().filter(|w| w["weapon"] == what);
        own.min_by_key(|w| num(&w["left"]) as u64).map_or(0, |w| num(&w["parts"]) as u8 & 3)
    }

    pub(super) fn picture_of(&self, way: Way) -> String {
        let made = way.parts.and_then(|_| self.of(0, way.weapon)).map(|of| format!("item.{}", text_of(&of["item"])));
        made.unwrap_or_else(|| format!("arms.{}", WEAPONS[way.weapon as usize % 10].0))
    }

    /// A weapon and what it does, beside what is in the hand.
    pub(super) fn describe(&self, ui: &Ui, kit: &Kit, room: Rect, way: Way, holds: Option<String>) {
        let kind = WEAPONS[way.weapon as usize % 10].0;
        let picture = (self.picture_of(way), tint(way));
        let words = kit.say(&format!("gear.how.{kind}"));
        told(ui, kit, room, picture, &name_of(kit, way), holds, words, self.of_weapon(kit, way));
    }

    /// The most worn weapon of this kind that the player has, which is the one that comes to hand. Else one from the
    /// factory, or a plain one.
    fn likely(&self, weapon: u64) -> Way {
        let own = self.weapons.iter().filter(|w| w["weapon"] == weapon);
        let own = own.min_by_key(|w| num(&w["left"]) as u64).map(|w| unpacked(num(&w["parts"]) as u8));
        let made = self.of(0, weapon).is_some() && (!self.free() || self.made(0, weapon).is_some());
        Way { weapon, parts: own.or(made.then_some([0; 3])) }
    }

    /// The own pieces of this kind at the foot of `room`, to choose from: a weapon, or armour as `Suit::what` has it.
    fn own(&self, ui: &Ui, kit: &Kit, room: &mut Rect, what: u64) -> Option<Pressed> {
        let own: Vec<&Value> = self.weapons.iter().filter(|w| w["weapon"] == what).collect();
        let mut pressed = None;
        if own.len() < 2 {
            return None;
        }
        let mut list = cut_bottom(room, own.len() as f32 * 46.0 + 4.0);
        for (n, w) in own.into_iter().enumerate() {
            let on = cut_top(&mut list, 40.0);
            list.min.y -= 6.0;
            let packed = num(&w["parts"]) as u8;
            let (words, take) = if what < 16 {
                let parts = unpacked(packed);
                let way = Way { weapon: what, parts: Some(parts) };
                (format!("{}, {}", name_of(kit, way), extras(kit, parts)), Pressed::Take(way))
            } else {
                (line_name(kit, packed), Pressed::Line(what & 3, packed & 3))
            };
            let held = w["held"] == true;
            let kind = if held { Card::Chosen } else { Card::Plain };
            if kit.card(ui, on, ui.scope_id().with(("own", n)), &words, kind).clicked() && !held {
                pressed = Some(take);
            }
            let p = ui.painter();
            let inner = on.shrink2(vec2(8.0, 5.0));
            kit.write_in(p, inner.min, inner.width(), &words, SMALL, TEXT, Weight::Bold);
            let bar = Rect::from_min_max(pos2(inner.left(), inner.bottom() - 5.0), inner.max);
            let part = (num(&w["left"]) / num(&w["full"]).max(1.0)) as f32;
            kit.bar(p, bar, part, if part < 0.25 { BAD } else { GOLD });
        }
        pressed
    }

    pub(super) fn of_weapon(&self, kit: &Kit, way: Way) -> Vec<Fact> {
        let mut out = vec![];
        let held = self.held();
        let base = |way: Way, id: &str| self.number(&format!("{}_{id}", WEAPONS[way.weapon as usize % 10].1));
        // Each number is changed by the parts that change it, as the core does.
        let of = |way: Way, id: &str| {
            let n = base(way, id)?;
            let Some([head, grip, fitting]) = way.parts else { return Some(n) };
            let on =
                |what: &str, name: &str, id: &str| self.number(&format!("{what}_{name}_{id}")).unwrap_or(100.0) / 100.0;
            let head = |id: &str| on("head", HEADS[usize::from(head) % 7], id);
            let grip = |id: &str| on("grip", GRIPS[usize::from(grip) % 4], id);
            let fitting = |id: &str| on("fitting", FITTINGS[usize::from(fitting) % 4], id);
            Some(match id {
                "full_damage" => n * head("damage_pct"),
                "length" | "speed_mm_s" => n * grip("length_pct"),
                "pace_pct" => n * head(id) * grip(id),
                "draw_steps" | "cast_steps" => n * head("pace_pct") * grip("pace_pct"),
                "cost" | "cost_pct" => n * head("cost_pct") * grip("cost_pct") * fitting("cost_pct"),
                "reload_steps" => n * fitting("reload_pct"),
                "crush_pct" => n * head(id) * fitting(id),
                "cover_pct" => n * fitting(id),
                "step_pct" => n * grip(id),
                _ => n,
            })
        };
        let tell = |n: f64, digits| kit.words.number(n, digits);
        let unit = |key: &str, n: &str| kit.words.with(key, &[("n", n)]);
        let mut add = |name, id: &str, most: f64, words: &dyn Fn(f64) -> String| {
            if let Some(n) = of(way, id) {
                let now = of(held, id).unwrap_or(0.0) / most;
                out.push(Fact { name, part: n / most, now, words: words(n), bad: false });
            }
        };
        let seconds = |n: f64| unit("gear.seconds", &tell(n / 60.0, 1));
        let metres = |n: f64| unit("gear.metres", &tell(n / 1000.0, 2));
        let percent = |n: f64| unit("gear.percent", &tell(n, 0));
        if way.weapon < 7 {
            add("damage", "full_damage", 30.0, &|n| tell(n, 0));
        }
        match way.weapon {
            5 => {
                add("draw", "draw_steps", 120.0, &seconds);
                add("again", "reload_steps", 120.0, &seconds);
                add("breath", "cost", 40.0, &|n| tell(n, 0));
            }
            7.. => {
                add("call", "cast_steps", 120.0, &seconds);
                add("wide", "radius_mm", 3000.0, &|n| metres(2.0 * n));
                add("breath", "cost", 40.0, &|n| tell(n, 0));
                add("salt", "salt", 4.0, &|n| tell(n, 0));
            }
            _ => {
                add("reach", "length", 1000.0, &metres);
                if let (Some(n), Some(now)) = (of(way, "pace_pct"), of(held, "pace_pct")) {
                    // A pace of 80 says that a blow takes 80 percent of the usual time.
                    let fast = |n: f64| 10_000.0 / n.max(1.0);
                    let words = percent(fast(n));
                    out.push(Fact { name: "fast", part: fast(n) / 180.0, now: fast(now) / 180.0, words, bad: false });
                }
            }
        }
        let mut add = |name, id: &str, most: f64| {
            if let Some(n) = of(way, id).map(f64::round).filter(|n| *n != 100.0) {
                let now = of(held, id).unwrap_or(100.0) / most;
                out.push(Fact { name, part: n / most, now, words: percent(n), bad: false });
            }
        };
        if way.weapon != 5 && way.weapon < 7 {
            add("tires", "cost_pct", 200.0);
        }
        add("walking", "step_pct", 180.0);
        if way.weapon != 5 && way.weapon < 7 {
            add("back", "back_pct", 200.0);
            add("crush", "crush_pct", 300.0);
            add("cover", "cover_pct", 200.0);
        }
        let lasts = |way: Way| {
            let of = format!("head_{}_wear_pct", HEADS[usize::from(way.parts?[0]) % 7]);
            Some(self.numbers["gear_wear_weapon"].as_f64()? * self.number(&of).unwrap_or(100.0) / 100.0)
        };
        if let Some(n) = lasts(way) {
            let now = lasts(held).unwrap_or(0.0) / 150.0;
            out.push(Fact { name: "lasts", part: n / 150.0, now, words: tell(n.floor(), 0), bad: false });
        }
        out
    }

    /// What this armour lets through of a kind of blow, or how much it slows, with what lies under it.
    fn of_armour(&self, make: u64, line: u8, id: &str) -> Option<f64> {
        let n = self.number(&format!("armour_{}_{id}", MAKES[make as usize % 4]))?;
        let lining = self.number(&format!("line_{}_{id}", LINES[usize::from(line) % 4]));
        Some(if id == "weight_pct" { n + lining.unwrap_or(0.0) } else { (n * lining.unwrap_or(100.0) / 100.0).floor() })
    }

    /// How much of each kind of blow it keeps off.
    fn of_make(&self, kit: &Kit, suit: Suit) -> Vec<Fact> {
        let of = |suit: Suit, id: &str| self.of_armour(suit.make, suit.line, id);
        let worn = Suit { make: self.worn[suit.place], line: self.lines[suit.place - 1], ..suit };
        let rows = [("cut", "cut_pct"), ("stab", "stab_pct"), ("blunt", "blunt_pct"), ("slows", "weight_pct")];
        let one = |(name, id): (&'static str, &str)| {
            let stops = |n: f64| if name == "slows" { n } else { 100.0 - n };
            let most = if name == "slows" { 10.0 } else { 60.0 };
            let (n, now) = (stops(of(suit, id)?), stops(of(worn, id)?));
            let words = kit.words.with("gear.percent", &[("n", &kit.words.number(n, 0))]);
            Some(Fact { name, part: n / most, now: now / most, words, bad: n < 0.0 })
        };
        rows.into_iter().filter_map(one).collect()
    }
}

/// What was pressed beside the choices.
enum Pressed {
    Mend(String),
    Take(Way),
    /// Armour of this make with this lining.
    Line(u64, u8),
    Workshop(Making),
}

/// A choice in full: its picture, its name, what there is of it, how it is and its numbers.
fn told(
    ui: &Ui,
    kit: &Kit,
    mut room: Rect,
    picture: (String, Color32),
    name: &str,
    holds: Option<String>,
    words: String,
    facts: Vec<Fact>,
) {
    let p = ui.painter().clone();
    let words = p.layout(words, Weight::Regular.font(BODY), TEXT, room.width());
    // The picture gives way where many numbers meet large letters.
    let below = 95.0 + words.size().y + 38.0 * facts.len() as f32;
    let tall = (room.height() - below).clamp(48.0, 128.0);
    let on = cut_top(&mut room, tall);
    kit.draw_icon(&p, &picture.0, Rect::from_center_size(on.center(), Vec2::splat(tall - 4.0)), picture.1);
    let head = cut_top(&mut room, 30.0);
    kit.write_in(&p, head.min, head.width(), name, 24.0, HEAD, Weight::Title);
    if let Some(words) = holds {
        let line = cut_top(&mut room, 21.0);
        kit.write_in(&p, line.min, line.width(), &words, SMALL, SOFT, Weight::Medium);
    }
    let line = cut_top(&mut room, words.size().y + 8.0);
    p.galley(line.min, words, TEXT);
    // Each strip is followed by a gap of 12.
    let step = (room.height() / facts.len().max(1) as f32 - 12.0).clamp(22.0, 34.0);
    for fact in facts {
        if room.height() < 20.0 {
            break;
        }
        let line = cut_top(&mut room, step);
        row(&p, kit, line, &fact);
    }
}

/// A line of numbers: a small mark on its bar stands where the piece in use is.
fn row(p: &Painter, kit: &Kit, line: Rect, fact: &Fact) {
    let name = kit.say(&format!("gear.fact.{}", fact.name));
    let ink = if fact.bad { BAD } else { TEXT };
    kit.write(p, line.min, Align2::LEFT_TOP, &name, SMALL, SOFT, Weight::Medium);
    kit.write(p, line.right_top(), Align2::RIGHT_TOP, &fact.words, SMALL, ink, Weight::Bold);
    let bar = Rect::from_min_size(line.min + vec2(0.0, 20.0), vec2(line.width(), 6.0));
    kit.bar(p, bar, fact.part.clamp(0.0, 1.0) as f32, GOLD);
    if (fact.now - fact.part).abs() > 0.004 {
        let x = bar.left() + bar.width() * fact.now.clamp(0.0, 1.0) as f32;
        p.line_segment([pos2(x, bar.top() - 3.0), pos2(x, bar.bottom() + 3.0)], Stroke::new(2.0, TEXT));
    }
}

/// The goods of a piece that can be mended, and what that costs, in words.
fn mending(kit: &Kit, of: &Value) -> Option<(String, String)> {
    let cost = of["cost"].as_array()?.iter().filter_map(|s| {
        let item = s["item"].as_str()?;
        let amount = s["amount"].as_u64()?;
        Some(format!("{amount} {}", kit.words.name("item", item)))
    });
    let cost = cost.collect::<Vec<_>>().join(", ");
    (!cost.is_empty()).then_some((of["item"].as_str()?.to_owned(), cost))
}
