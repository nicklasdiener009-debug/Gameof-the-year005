//! The raid hour while it goes on, in sight during play: how long it lasts, where to go,
//! what is in the sack, and what the hands are busy with. Afterwards for a moment how it went.

use crate::kit::*;
use crate::look::*;
use crate::screens::map;
use crate::{Door, Play};
use egui::{pos2, vec2, Align2, Color32, Painter, Rect};
use serde_json::{json, Value};

const WIDE: f32 = 420.0;
const LINE: f32 = 22.0;
/// Below the season.
const TOP: f32 = 84.0;
/// Seconds that the outcome stays, and that it takes to go.
const OVER: f64 = 25.0;
const FADES: f64 = 1.0;
/// Goods that are named of what was won or lost.
const NAMED: usize = 3;

#[derive(Default)]
pub struct RaidHud {
    now: Value,
    looked: f64,
    /// The seconds the pull had left when it began.
    pull: f64,
    /// A raid was seen, and nobody has told yet how it went.
    waits: bool,
    report: Value,
    told: f64,
}

impl RaidHud {
    pub fn refresh(&mut self, door: &dyn Door, now: f64) {
        self.now = door.ask(&json!({"ask": "raid_sight"}));
        // Whoever knows nothing of raids says so in words.
        if self.now["ends_s"].is_null() {
            self.now = Value::Null;
        }
        self.looked = now;
        let pull = num(&self.now["attack"]["pull_s"]);
        self.pull = if pull > 0.0 { self.pull.max(pull) } else { 0.0 };
        if !self.now.is_null() {
            (self.waits, self.report) = (true, Value::Null);
        } else if self.waits {
            let report = door.ask(&json!({"ask": "raid_report"}));
            if !report.is_null() {
                (self.waits, self.report, self.told) = (false, report, now);
            }
        }
    }

    /// Says whether it drew something at the top.
    pub fn show(&self, p: &Painter, kit: &Kit, play: &Play, screen: Rect, now: f64) -> bool {
        if self.now.is_null() {
            return self.outcome(p, kit, play, screen, now);
        }
        let since = now - self.looked;
        let left = |v: &Value| (num(v) - since).max(0.0);
        let w = &kit.words;
        let whole = |s: f64| w.number(s.ceil(), 0);
        let (r, a) = (&self.now, &self.now["attack"]);
        let mut lines: Vec<(String, Color32)> = vec![];
        if !a.is_null() {
            let (foes, wait) = (text_of(&r["foes"]), left(&a["from_s"]));
            let carries = text_of(&a["carries"]);
            lines.push(match () {
                () if yes(&a["fell"]) => (w.say("raid.now.fell"), SOFT),
                () if !carries.is_empty() => (w.with("raid.now.carry", &[("item", &w.name("item", carries))]), GOLD),
                () if yes(&a["inside"]) && foes.is_empty() => (w.say("raid.now.inside_far"), TEXT),
                () if yes(&a["inside"]) => (w.with("raid.now.inside", &[("foes", foes)]), TEXT),
                () if yes(&a["full"]) => (w.say("raid.now.full"), SOFT),
                () if a["to"].is_null() => {
                    let key = play.keys.get("raid").map_or("", String::as_str);
                    (w.with("raid.now.far", &[("key", key)]), TEXT)
                }
                () => {
                    let to = vec2(num(&a["to"]["dx"]) as f32, num(&a["to"]["dz"]) as f32);
                    let (distance, way) = (map::metres(kit, to.length()), map::way(kit, to));
                    let gaps = [("foes", foes), ("distance", &*distance), ("way", &*way)];
                    (w.with("raid.now.their_land", &gaps), TEXT)
                }
            });
            if wait > 0.0 && !yes(&a["fell"]) {
                let (say, colour) = if yes(&a["inside"]) { ("raid.now.held", BAD) } else { ("raid.now.wait", SOFT) };
                lines.push((w.with(say, &[("n", &whole(wait))]), colour));
            }
        }
        let stolen = text_of(&r["stolen"]);
        if !r["lies_s"].is_null() {
            lines.push((w.with("raid.now.lies", &[("n", &whole(left(&r["lies_s"])))]), GOLD));
        } else if !stolen.is_empty() {
            lines.push((w.with("raid.now.stolen", &[("item", &w.name("item", stolen))]), BAD));
        } else if yes(&r["raided"]) {
            lines.push((w.say("raid.now.defend"), SOFT));
        }
        let sack = yes(&a["inside"]).then(|| num(&a["sack_pct"]).min(100.0));
        let title = w.with("raid.now", &[("time", &clock(left(&r["ends_s"])))]);
        let tall = card(p, kit, screen, &title, &lines, if sack.is_some() { 24.0 } else { 0.0 });
        if let Some(pct) = sack {
            let from = pos2(screen.center().x - WIDE / 2.0 + 16.0, screen.top() + TOP + tall - 26.0);
            let words = w.with("raid.now.sack", &[("n", &w.number(pct, 0))]);
            kit.write(p, from + vec2(0.0, 7.0), Align2::LEFT_CENTER, &words, SMALL, TEXT, Weight::Medium);
            let bar = Rect::from_min_size(from + vec2(150.0, 0.0), vec2(WIDE - 182.0, 13.0));
            kit.bar(p, bar, pct as f32 / 100.0, GOLD);
        }
        self.work(p, kit, screen, left(&a["pull_s"]));
        true
    }

    /// Below the middle, where the eyes are: the pull at a key part, or the wall one looks at.
    fn work(&self, p: &Painter, kit: &Kit, screen: Rect, pull: f64) {
        let w = &kit.words;
        let wall = &self.now["wall"];
        let (words, part, colour) = if pull > 0.0 {
            let words = w.with("raid.now.pull", &[("n", &w.number(pull.ceil(), 0))]);
            (words, 1.0 - pull / self.pull.max(pull), GOLD)
        } else if !wall.is_null() {
            let (name, pct) = (w.name("structure", text_of(&wall["id"])), num(&wall["pct"]));
            let words = w.with("raid.now.wall", &[("name", &name), ("n", &w.number(pct, 0))]);
            (words, pct / 100.0, if pct < 40.0 { BAD } else { GOLD })
        } else {
            return self.defence(p, kit, screen);
        };
        let on = Rect::from_center_size(screen.center() + vec2(0.0, 96.0), vec2(340.0, 48.0));
        kit.look.plate(p, "leaf", on.expand(3.0));
        let mid = pos2(on.center().x, on.top() + 15.0);
        kit.write(p, mid, Align2::CENTER_CENTER, &words, SMALL, TEXT, Weight::Medium);
        let bar = Rect::from_min_size(on.min + vec2(14.0, 28.0), vec2(on.width() - 28.0, 13.0));
        kit.bar(p, bar, part as f32, colour);
    }

    /// What helps against the defence one looks at, and whether one has it along.
    fn defence(&self, p: &Painter, kit: &Kit, screen: Rect) {
        let (d, w) = (&self.now["defence"], &kit.words);
        if d.is_null() {
            return;
        }
        let name = w.name(text_of(&d["kind"]), text_of(&d["id"]));
        let helps = text_of(&d["helps"]);
        let (say, colour) = match (helps, yes(&d["have"])) {
            ("soft_boots", true) => ("raid.now.quiet", GOLD),
            (_, true) => ("raid.now.beat", GOLD),
            (_, false) => ("raid.now.lacks", SOFT),
        };
        let words = w.with(say, &[("name", &name), ("item", &w.name("item", helps))]);
        let size = p.layout_no_wrap(words.clone(), Weight::Medium.font(SMALL), TEXT).size();
        let on = Rect::from_center_size(screen.center() + vec2(0.0, 96.0), size + vec2(32.0, 16.0));
        kit.look.plate(p, "leaf", on.expand(3.0));
        kit.write(p, on.center(), Align2::CENTER_CENTER, &words, SMALL, colour, Weight::Medium);
    }

    /// How the hour went, right after it.
    fn outcome(&self, p: &Painter, kit: &Kit, play: &Play, screen: Rect, now: f64) -> bool {
        let age = now - self.told;
        if self.report.is_null() || age >= OVER {
            return false;
        }
        let (r, w) = (&self.report, &kit.words);
        let mut lines = vec![];
        for (key, side, good) in [("won", "raided", GOLD), ("lost", "raided_by", BAD)] {
            let far = if side == "raided" { "at_far" } else { "by_far" };
            if text_of(&r[side]).is_empty() && !yes(&r[far]) {
                continue;
            }
            let goods = goods(kit, &r[key]);
            lines.push(match goods.is_empty() {
                true => (w.say(&format!("raid.over.{key}_none")), if key == "lost" { GOLD } else { SOFT }),
                false => (w.with(&format!("raid.over.{key}"), &[("goods", &goods)]), good),
            });
        }
        let key = play.keys.get("raid").map_or("", String::as_str);
        lines.push((w.with("raid.over.read", &[("key", key)]), SOFT));
        let mut p = p.clone();
        p.multiply_opacity(((OVER - age) / FADES).clamp(0.0, 1.0) as f32);
        card(&p, kit, screen, &w.say("raid.over"), &lines, 0.0);
        true
    }
}

/// A leaf at the top in the middle, `more` higher than its lines need. Gives back how tall it is.
fn card(p: &Painter, kit: &Kit, screen: Rect, title: &str, lines: &[(String, Color32)], more: f32) -> f32 {
    let tall = 42.0 + lines.len() as f32 * LINE + more;
    let on = Rect::from_min_size(pos2(screen.center().x - WIDE / 2.0, screen.top() + TOP), vec2(WIDE, tall));
    kit.look.plate(p, "leaf", on.expand(4.0));
    let mid = |y: f32| pos2(on.center().x, on.top() + y);
    kit.write(p, mid(18.0), Align2::CENTER_CENTER, title, BIG, HEAD, Weight::Title);
    for (n, (words, colour)) in lines.iter().enumerate() {
        let at = on.min + vec2(16.0, 34.0 + n as f32 * LINE);
        kit.write_in(p, at, WIDE - 32.0, words, SMALL, *colour, Weight::Medium);
    }
    tall
}

/// "60 × Bronze Bar, Pumped Heart and 2 more", key parts first.
fn goods(kit: &Kit, loot: &Value) -> String {
    let w = &kit.words;
    let mut all: Vec<&Value> = list(loot).iter().collect();
    all.sort_by_key(|l| text_of(&l["how"]) != "part");
    let named: Vec<String> = all
        .iter()
        .take(NAMED)
        .map(|l| {
            let (name, n) = (w.name("item", text_of(&l["item"])), num(&l["amount"]));
            if n > 1.0 {
                format!("{} × {name}", w.number(n, 0))
            } else {
                name
            }
        })
        .collect();
    let named = named.join(", ");
    match all.len().saturating_sub(NAMED) {
        0 => named,
        n => w.with("raid.over.more", &[("goods", &named), ("n", &w.number(n as f64, 0))]),
    }
}

/// Seconds as minutes and seconds.
fn clock(s: f64) -> String {
    let s = s.ceil() as u64;
    format!("{}:{:02}", s / 60, s % 60)
}
