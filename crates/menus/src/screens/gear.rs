//! What to fight with and what to wear: the player as they stand, what there is for one place of the body, and what
//! it does. A change holds at once; the core refuses it while a sword is drawn nearby.

use crate::kit::*;
use crate::look::*;
use crate::{Door, Next};
use egui::{pos2, vec2, Align2, Color32, Painter, Rect, Sense, Stroke, Ui, Vec2};
use serde_json::{json, Value};

/// The four places in the order of the core, with their names in `text/gear.json`.
const PLACES: [&str; 4] = ["weapon", "head", "body", "limbs"];
/// As `ff-combat` counts them: the name here, and the one in the balance data.
const WEAPONS: [(&str, &str); 10] = [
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
const MAKES: [&str; 4] = ["work", "padded", "riveted", "plate"];
/// What there is without making it.
const FREE: [&str; 4] = ["", "arms.work_cap", "arms.work_coat", "arms.work_hose"];
/// The bit of the weapon that says it is a fine one, as `ff-combat` sets it.
const FINE: u64 = 0x80;

#[derive(Default)]
pub struct Gear {
    /// Weapon, head, body, limbs.
    worn: [u64; 4],
    /// The weapon in the hand is a fine one.
    fine: bool,
    look: [u8; 3],
    /// What there is of every good that gear is put on from, as the core answered.
    armory: Vec<Value>,
    /// The balance numbers of fights.
    numbers: Value,
    /// The place whose choices are shown.
    open: usize,
}

/// One line of numbers in the detail: its name, how long its bar is, that of what is worn now, and the number in words.
struct Fact {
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
        self.armory = answer["armory"].as_array().cloned().unwrap_or_default();
        self.numbers = answer["numbers"].take();
        let answer = door.ask(&json!({"ask": "character"}));
        self.look = std::array::from_fn(|i| answer["look"][i].as_u64().unwrap_or(0) as u8);
    }

    /// What the core told of the goods that a choice takes. None: it is free.
    fn of(&self, place: usize, choice: u64) -> Option<&Value> {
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
        let gaps = [("left", number("left")), ("n", number("bag")), ("team", number("mark"))];
        let gaps = gaps.each_ref().map(|(gap, words)| (*gap, words.as_str()));
        let key = match (num(&of["own"]) > 0.0, num(&of["mark"]) > 0.0, num(&of["bag"]) > 0.0) {
            (true, true, _) => "gear.theirs",
            (true, false, _) => "gear.own",
            (false, _, true) => "gear.bag",
            _ if place == 0 => "gear.plain",
            _ => "gear.none",
        };
        Some(kit.words.with(key, &gaps))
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

    fn name(&self, kit: &Kit, place: usize, choice: u64) -> String {
        match self.of(place, choice).filter(|_| place != 0 || self.made(place, choice).is_some()) {
            Some(of) => kit.words.name("item", text_of(&of["item"])),
            None if place != 0 && choice == 0 => kit.say(&format!("gear.free.{}", PLACES[place])),
            None => Self::short(kit, place, choice),
        }
    }

    fn picture(&self, place: usize, choice: u64) -> String {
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
        kit.write_in(&p, foot.min + vec2(0.0, 8.0), whole, &kit.say("gear.about"), SMALL, SOFT, Weight::Regular);
        let figure = cut_left(&mut room, whole * 0.215);
        let places = cut_left(&mut room, whole * 0.185);
        let detail = cut_right(&mut room, whole * 0.275);
        self.figure(ui, kit, figure);
        self.places(ui, kit, places);
        room.max.x -= 8.0;
        let (shown, chosen) = self.cards(ui, kit, room);
        if let Some(choice) = chosen {
            let mut gear = self.worn;
            gear[self.open] = choice;
            next = Next::Wishes(vec![json!({"do": "equip", "gear": gear})]);
        }
        if let Some(item) = self.detail(ui, kit, detail, shown) {
            next = Next::Wishes(vec![json!({"do": "mend", "item": item})]);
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
            .filter_map(|m| self.number(&format!("armour_{}_weight_pct", MAKES[*m as usize % 4])))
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
            kit.draw_icon(p, &key, picture, Color32::WHITE);
            let words = if plain { Self::short(kit, i, self.worn[i]) } else { self.name(kit, i, self.worn[i]) };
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

    /// How much of the piece in use is left. None: it doesn't wear.
    fn left(&self, place: usize) -> Option<f32> {
        let of = self.of(place, self.worn[place]).filter(|of| num(&of["own"]) > 0.0)?;
        let full = if place == 0 { "gear_wear_weapon" } else { "gear_wear_armour" };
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
            let missing = self.open != 0 && self.of(self.open, n).is_some() && self.made(self.open, n).is_none();
            let kind = match (worn, missing) {
                (true, _) => Card::Chosen,
                (_, true) => Card::Off,
                _ => Card::Plain,
            };
            let r = kit.card(ui, on, ui.scope_id().with(("choice", self.open, n)), &short, kind);
            if r.hovered() || r.has_focus() {
                shown = n;
            }
            // choosing the plain weapon again takes up a fine one that has come into the bag
            let better = self.open == 0 && worn && !self.fine && self.made(0, n).is_some();
            if r.clicked() && (!worn || better) {
                taken = Some(n);
            }
            let holds = self.holds(kit, self.open, n).filter(|_| self.open != 0 || self.made(0, n).is_some());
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

    /// What the shown choice does, beside what is worn now. Gives the goods to mend when that was pressed.
    fn detail(&self, ui: &mut Ui, kit: &Kit, place: Rect, shown: u64) -> Option<String> {
        let mut room = kit.hollow(ui.painter(), place);
        let mut mend = None;
        let on = self.of(self.open, shown).filter(|_| shown == self.worn[self.open] && (self.open != 0 || self.fine));
        if let Some((item, cost)) = on.and_then(|of| mending(kit, of)) {
            let foot = cut_bottom(&mut room, 64.0);
            let words = kit.words.with("gear.mend_for", &[("cost", &cost)]);
            kit.write_in(ui.painter(), foot.min, foot.width(), &words, SMALL, SOFT, Weight::Regular);
            let button = Rect::from_min_max(pos2(foot.left(), foot.bottom() - 38.0), foot.max);
            if kit.button_at(ui, button, &kit.say("gear.mend"), Kind::Plain, true).clicked() {
                mend = Some(item);
            }
        }
        let p = ui.painter().clone();
        let how = if self.open == 0 { WEAPONS[shown as usize % 10].0 } else { MAKES[shown as usize % 4] };
        let words = p.layout(kit.say(&format!("gear.how.{how}")), Weight::Regular.font(BODY), TEXT, room.width());
        let facts = if self.open == 0 { self.of_weapon(kit, shown) } else { self.of_make(kit, shown) };
        // The picture gives way where many numbers meet large letters.
        let below = 95.0 + words.size().y + 38.0 * facts.len() as f32;
        let tall = (room.height() - below).clamp(56.0, 128.0);
        let picture = cut_top(&mut room, tall);
        let key = self.picture(self.open, shown);
        kit.draw_icon(&p, &key, Rect::from_center_size(picture.center(), Vec2::splat(tall - 4.0)), Color32::WHITE);
        let name = self.name(kit, self.open, shown);
        let head = cut_top(&mut room, 30.0);
        kit.write_in(&p, head.min, head.width(), &name, 24.0, HEAD, Weight::Title);
        if let Some(words) = self.holds(kit, self.open, shown) {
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
        mend
    }

    fn of_weapon(&self, kit: &Kit, shown: u64) -> Vec<Fact> {
        let mut out = vec![];
        let of = |choice: u64, id: &str| self.number(&format!("{}_{id}", WEAPONS[choice as usize % 10].1));
        // The number of one weapon, made better where a fine one is at hand.
        let damage = |n: u64, fine: bool| {
            let more = if fine { self.number("fine_damage_pct").unwrap_or(100.0) } else { 100.0 };
            Some((of(n, "full_damage")? * more / 100.0).round())
        };
        let fine = self.made(0, shown).is_some() || self.fine && shown == self.worn[0];
        let worn = self.worn[0];
        let tell = |n: f64, digits| kit.words.number(n, digits);
        let unit = |key: &str, n: &str| kit.words.with(key, &[("n", n)]);
        if let Some(n) = damage(shown, fine) {
            let now = damage(worn, self.fine).unwrap_or(0.0);
            out.push(Fact { name: "damage", part: n / 30.0, now: now / 30.0, words: tell(n, 0), bad: false });
        }
        let mut add = |name, id: &str, most: f64, words: &dyn Fn(f64) -> String| {
            if let Some(n) = of(shown, id) {
                out.push(Fact {
                    name,
                    part: n / most,
                    now: of(worn, id).unwrap_or(0.0) / most,
                    words: words(n),
                    bad: false,
                });
            }
        };
        let seconds = |n: f64| unit("gear.seconds", &tell(n / 60.0, 1));
        let metres = |n: f64| unit("gear.metres", &tell(n / 1000.0, 2));
        let percent = |n: f64| unit("gear.percent", &tell(n, 0));
        match shown {
            5 => {
                add("draw", "draw_steps", 120.0, &seconds);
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
                if let (Some(n), Some(now)) = (of(shown, "pace_pct"), of(worn, "pace_pct")) {
                    // A pace of 80 says that a blow takes 80 percent of the usual time.
                    let fast = |n: f64| 10_000.0 / n.max(1.0);
                    let words = percent(fast(n));
                    out.push(Fact { name: "fast", part: fast(n) / 180.0, now: fast(now) / 180.0, words, bad: false });
                }
            }
        }
        let mut add = |name, id: &str, most: f64| {
            if let Some(n) = of(shown, id).filter(|n| *n != 100.0) {
                let now = of(worn, id).unwrap_or(100.0) / most;
                out.push(Fact { name, part: n / most, now, words: percent(n), bad: false });
            }
        };
        add("walking", "step_pct", 180.0);
        if shown != 5 && shown < 7 {
            add("back", "back_pct", 200.0);
            add("crush", "crush_pct", 200.0);
            add("cover", "cover_pct", 200.0);
        }
        out
    }

    /// How much of each kind of blow it keeps off.
    fn of_make(&self, kit: &Kit, shown: u64) -> Vec<Fact> {
        let of = |choice: u64, id: &str| self.number(&format!("armour_{}_{id}", MAKES[choice as usize % 4]));
        let worn = self.worn[self.open];
        let rows = [("cut", "cut_pct"), ("stab", "stab_pct"), ("blunt", "blunt_pct"), ("slows", "weight_pct")];
        let one = |(name, id): (&'static str, &str)| {
            let stops = |n: f64| if name == "slows" { n } else { 100.0 - n };
            let most = if name == "slows" { 10.0 } else { 60.0 };
            let (n, now) = (stops(of(shown, id)?), stops(of(worn, id)?));
            let words = kit.words.with("gear.percent", &[("n", &kit.words.number(n, 0))]);
            Some(Fact { name, part: n / most, now: now / most, words, bad: n < 0.0 })
        };
        rows.into_iter().filter_map(one).collect()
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
