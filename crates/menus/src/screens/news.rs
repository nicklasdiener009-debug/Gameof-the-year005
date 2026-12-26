//! What happened a moment ago, in one list with what the team says, low on the left.
//! Each line has a colour at its edge: gold for good news, red for what can't wait.

use crate::fine;
use crate::kit::*;
use crate::look::*;
use crate::words::Words;
use egui::{pos2, vec2, Color32, Painter, Rect};
use serde_json::{json, Value};
use std::collections::BTreeMap;

/// Seconds a line stays, and what can't wait.
const STAYS: f64 = 12.0;
const BAD_STAYS: f64 = 20.0;
/// Seconds a line takes to go.
const FADES: f64 = 0.6;
const SHOWN: usize = 6;
const WIDE: f32 = 420.0;
const EDGE: f32 = 3.0;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Mood {
    Plain,
    Good,
    Bad,
}

#[derive(Clone, Debug)]
pub struct Line {
    pub words: String,
    pub mood: Mood,
    /// The same news again takes the place of the line before.
    same: String,
    n: f64,
    at: f64,
}

#[derive(Default)]
pub struct News {
    lines: Vec<Line>,
    /// The players of the team, for when one leaves.
    names: BTreeMap<u64, String>,
}

fn mood(what: &str) -> Mood {
    match what {
        "raiders" | "wall_attacked" | "part_stolen" | "part_lost" | "alarm" | "alarm_seen" | "was_false"
        | "alarm_by" | "spiked" | "snared" | "stray" | "cart_robbed" | "trip_lost" | "hunted" | "danger_high" => {
            Mood::Bad
        }
        "unlocked" | "stage" | "finished" | "raid_on" | "raiding" | "part_back" | "wall_stands" | "trip_home"
        | "find_foretold" | "find_fell" | "find_ours" | "call_foretold" | "call_began" | "call_ours" => Mood::Good,
        _ => Mood::Plain,
    }
}

impl News {
    /// Adds a line and gives it back; none for what isn't worth one.
    pub fn hear(&mut self, w: &Words, news: &Value, now: f64) -> Option<Line> {
        let what = text_of(&news["what"]);
        let mut news = news.clone();
        let player = news["player"].as_u64().unwrap_or(0);
        if what == "joined" {
            self.names.insert(player, text_of(&news["name"]).to_owned());
            if yes(&news["me"]) {
                return None;
            }
        }
        if what == "left" {
            // Whoever isn't known is of another team.
            news["name"] = json!(self.names.remove(&player)?);
        }
        let about = ["item", "unlock", "stage", "name", "find", "call"].map(|k| text_of(&news[k])).concat();
        // Each alarm that rings is told, so that one can see which way they go.
        let about = if what == "alarm_by" { format!("{about}{}", news["at"]["entity"]) } else { about };
        // Goods made or taken one after another are one line that counts, and so are the voices for a raid.
        let same = if what == "left" { format!("joined{about}") } else { format!("{what}{about}{}", news["hour"]) };
        let before = self.lines.iter().position(|l| l.same == same && now - l.at < STAYS).map(|n| self.lines.remove(n));
        let mut n = num(&news["n"]);
        if matches!(what, "crafted" | "in_sack") {
            n += before.map_or(0.0, |l| l.n);
        }
        let line = Line { words: said(w, what, &news, n), mood: mood(what), same, n, at: now };
        self.lines.push(line.clone());
        // More than enough for a busy raid.
        let old = self.lines.len().saturating_sub(4 * SHOWN);
        self.lines.drain(..old);
        Some(line)
    }

    /// `talk` is what the team said, each with its `age`; `looked` is when that was asked.
    pub fn show(&self, p: &Painter, talk: &Value, looked: f64, screen: Rect, now: f64) {
        let news = self.lines.iter().rev().map(|l| {
            let (colour, stays) = match l.mood {
                Mood::Plain => (SOFT, STAYS),
                Mood::Good => (GOLD, STAYS),
                Mood::Bad => (BAD, BAD_STAYS),
            };
            (now - l.at, l.words.clone(), colour, stays)
        });
        let said = list(&talk["lines"]).iter().map(|l| {
            let words = format!("{}: {}", text_of(&l["name"]), text_of(&l["text"]));
            (num(&l["age"]) + now - looked, words, CALM, STAYS)
        });
        let mut all: Vec<(f64, String, Color32, f64)> = news.chain(said).filter(|l| l.0 < l.3).collect();
        all.sort_by(|a, b| a.0.total_cmp(&b.0));
        let mut foot = screen.bottom() - 150.0;
        for (age, words, colour, stays) in all.into_iter().take(SHOWN) {
            let mut p = p.clone();
            p.multiply_opacity(((stays - age) / FADES).clamp(0.0, 1.0) as f32);
            let galley = p.layout(words, Weight::Medium.font(SMALL), TEXT, WIDE);
            let size = galley.size() + vec2(18.0 + EDGE, 8.0);
            let on = Rect::from_min_size(pos2(screen.left() + 16.0, foot - size.y), size);
            p.rect_filled(on, 0.0, fine::DEEP.gamma_multiply(0.8));
            p.rect_filled(Rect::from_min_size(on.min, vec2(EDGE, size.y)), 0.0, colour);
            p.galley(on.min + vec2(9.0 + EDGE, 4.0), galley, TEXT);
            foot = on.top() - 5.0;
        }
    }
}

/// The line itself, with where it is when that is known: "A wall is under attack, 40 m north".
fn said(w: &Words, what: &str, news: &Value, n: f64) -> String {
    let mut name = text_of(&news["name"]).to_owned();
    for kind in ["item", "unlock", "stage"] {
        let id = text_of(&news[kind]);
        if !id.is_empty() {
            name = w.name(kind, id);
        }
    }
    for kind in ["find", "call"] {
        let id = text_of(&news[kind]);
        if !id.is_empty() {
            name = w.say(&format!("{kind}.{id}"));
        }
    }
    if name.is_empty() && !text_of(&news["at"]["id"]).is_empty() {
        name = w.name(text_of(&news["at"]["kind"]), text_of(&news["at"]["id"]));
    }
    let hour = format!("{:02}:00", num(&news["hour"]) as u64);
    let gaps = [("name", &*name), ("n", &w.number(n, 0)), ("of", &w.number(num(&news["of"]), 0)), ("hour", &hour)];
    let words = w.with(&format!("news.{what}"), &gaps);
    let at = &news["at"];
    if at["m"].is_null() {
        return words;
    }
    let way = w.say(&format!("notebook.way.{}", num(&at["eighth"])));
    w.with("glance.place", &[("name", &words), ("m", &w.number(num(&at["m"]), 0)), ("way", &way)])
}

#[cfg(test)]
mod tests {
    use super::{Mood, News};
    use crate::words::Words;
    use serde_json::json;

    #[test]
    fn the_same_news_is_one_line_and_strangers_leave_unseen() {
        let w = Words::new(json!({"texts": {"item.peg.name": "Peg"}}));
        let mut news = News::default();
        let peg = json!({"what": "crafted", "item": "peg", "n": 4});
        assert_eq!(news.hear(&w, &peg, 1.0).unwrap().words, "Made 4 × Peg");
        assert_eq!(news.hear(&w, &peg, 2.0).unwrap().words, "Made 8 × Peg");
        assert_eq!(news.lines.len(), 1);
        assert_eq!(news.hear(&w, &peg, 60.0).unwrap().words, "Made 4 × Peg", "that was long ago");

        let wall = json!({"what": "wall_attacked", "at": {"m": 40.2, "eighth": 0}});
        let line = news.hear(&w, &wall, 61.0).unwrap();
        assert_eq!((line.words.as_str(), line.mood), ("A wall is under attack, 40 m north", Mood::Bad));

        let snare = |entity, m| json!({"what": "alarm_by", "at": {"kind": "structure", "id": "snare", "entity": entity, "m": m, "eighth": 2}});
        let w = Words::new(json!({"texts": {"structure.snare.name": "Snare"}}));
        assert_eq!(news.hear(&w, &snare(1, 12.0), 61.0).unwrap().words, "Alarm! Snare, 12 m east");
        let before = news.lines.len();
        news.hear(&w, &snare(2, 30.0), 61.5);
        assert_eq!(news.lines.len(), before + 1, "another one rings too");
        let star = json!({"what": "find_fell", "find": "fallen_star", "at": {"m": 145.0, "eighth": 1}});
        assert_eq!(news.hear(&w, &star, 61.6).unwrap().words, "It is down: The Fallen Star, 145 m north-east");

        let joined = |player, me| json!({"what": "joined", "player": player, "name": "Ash", "me": me});
        assert!(news.hear(&w, &joined(1, true), 62.0).is_none(), "oneself");
        assert_eq!(news.hear(&w, &joined(2, false), 62.0).unwrap().words, "Ash joined");
        assert_eq!(news.hear(&w, &json!({"what": "left", "player": 2}), 63.0).unwrap().words, "Ash left");
        assert!(news.hear(&w, &json!({"what": "left", "player": 9}), 63.0).is_none(), "of another team");
    }
}
