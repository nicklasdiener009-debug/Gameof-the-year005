//! The bar beside every page: which pages there are, their keys, and the tabs of pages that belong together.
//! A page that stands here gets one place and one size from [`Kit::window`], so nothing jumps between two of them.

use crate::fine;
use crate::kit::*;
use crate::look::*;
use crate::Screen;
use egui::{pos2, vec2, Align2, Color32, Rect, Sense, Ui, Vec2};
use std::collections::BTreeMap;

/// How wide the bar is, and the space between it and the page.
pub const WIDE: f32 = 86.0;
pub const BESIDE: f32 = 8.0;
const MOST_TALL: f32 = 62.0;

pub struct Entry {
    /// Its sign in `fine.rs`; its name is `rail.<sign>`.
    sign: &'static str,
    /// The action whose key opens it, as in `FFKeys.cpp`. "": none has.
    action: &'static str,
    /// The first one opens. More than one are tabs, with these names.
    pages: &'static [(Screen, &'static str)],
}

const fn one(sign: &'static str, action: &'static str, pages: &'static [(Screen, &'static str)]) -> Entry {
    Entry { sign, action, pages }
}

pub const RAIL: [Entry; 11] = [
    one("bag", "bag", &[(Screen::Bag, "")]),
    one(
        "player",
        "health",
        &[
            (Screen::Health, "rail.health"),
            (Screen::Gear, "rail.gear"),
            (Screen::Skills, "rail.skills"),
            (Screen::Trades, "rail.trades"),
            (Screen::Character, "rail.look"),
        ],
    ),
    one("hammer", "build_menu", &[(Screen::Build, "")]),
    one("planner", "planner", &[(Screen::Planner, "")]),
    one("scroll", "blueprints", &[(Screen::Blueprints, "")]),
    one("map", "map", &[(Screen::Map, "")]),
    one(
        "path",
        "stage",
        &[
            (Screen::Stage, "rail.unlocks"),
            (Screen::Guild, "rail.guilds"),
            (Screen::Clocks, "rail.clocks"),
            (Screen::Contract, "rail.contract"),
        ],
    ),
    one("team", "team", &[(Screen::Team, "rail.here"), (Screen::Friends, "rail.friends")]),
    // The report is the other side of the same page.
    one("raid", "raid", &[(Screen::Raid, ""), (Screen::RaidReport, "")]),
    one("book", "help", &[(Screen::Notebook, "")]),
    one("power", "menu", &[(Screen::Settings, "")]),
];

/// The entry that a page belongs to. None: it is about one thing in the world and has no bar.
pub fn entry(of: Screen) -> Option<&'static Entry> {
    RAIL.iter().find(|e| e.pages.iter().any(|(page, _)| *page == of))
}

/// The page that a key of this action leads to, from the page that is open. The key of the open page closes it.
pub fn by_key(action: &str, open: Screen) -> Option<Option<Screen>> {
    let here = entry(open)?;
    if action == "contract" {
        return Some((open != Screen::Contract).then_some(Screen::Contract));
    }
    let to = RAIL.iter().find(|e| e.action == action)?;
    Some((to.action != here.action).then_some(to.pages[0].0))
}

/// Where the bar and the page stand.
pub fn places(screen: Rect) -> (Rect, Rect) {
    let all = vec2(1264.0, 692.0).min(screen.size() - vec2(16.0, 26.0));
    let all = Rect::from_center_size(screen.center() + vec2(0.0, 4.0), all);
    let bar = Rect::from_min_size(all.min, vec2(WIDE, all.height()));
    (bar, Rect::from_min_max(pos2(bar.right() + BESIDE, all.top()), all.max))
}

/// Draws the bar, and the tabs into `top`. Says which other page was pressed.
pub fn show(ui: &mut Ui, kit: &Kit, open: Screen, top: Rect, keys: &BTreeMap<String, String>) -> Option<Screen> {
    let here = entry(open)?;
    let (bar, _) = places(ui.ctx().content_rect());
    let p = ui.painter().clone();
    fine::panel(&p, bar);
    let inner = bar.shrink(6.0);
    let tall = (inner.height() / RAIL.len() as f32).min(MOST_TALL + 6.0);
    let mut to = None;
    for (i, e) in RAIL.iter().enumerate() {
        // The settings stand apart, at the foot.
        let y = if i + 1 == RAIL.len() { inner.bottom() - tall } else { inner.top() + i as f32 * tall };
        let on = Rect::from_min_size(pos2(inner.left(), y), vec2(inner.width(), tall)).shrink2(vec2(0.0, 1.5));
        let r = ui.interact(on, egui::Id::unique(("rail", e.sign)), Sense::click());
        let chosen = e.action == here.action;
        let near = r.hovered() || r.has_focus();
        if chosen {
            kit.look.plate(&p, "slot_hot", on.expand(4.0));
        } else if near {
            kit.look.plate(&p, "card_over", on.expand(3.0));
        }
        let ink = if chosen || near { fine::OPEN } else { SOFT };
        let tint = if chosen || near { Color32::WHITE } else { Color32::from_white_alpha(170) };
        let sign = Rect::from_center_size(pos2(on.center().x, on.top() + tall * 0.38), Vec2::splat(tall * 0.42));
        kit.look.icon(&p, &format!("ui.{}", e.sign), sign, tint);
        let name = kit.say(&format!("rail.{}", e.sign));
        let foot = pos2(on.center().x, on.bottom() - 4.0);
        kit.write(&p, foot, Align2::CENTER_BOTTOM, &name, 14.0, ink, Weight::Medium);
        let key = keys.get(e.action).map_or("", String::as_str);
        // A long name such as "Escape" has no room here; the tip says it.
        if (1..=3).contains(&key.chars().count()) {
            let corner = on.right_top() + vec2(-5.0, 3.0);
            kit.write(&p, corner, Align2::RIGHT_TOP, key, 12.0, SOFT, Weight::Regular);
        }
        kit.speak(&r, &name, true);
        if r.clicked() && !chosen {
            to = Some(e.pages[0].0);
        }
        if !key.is_empty() {
            kit.tip(r, &kit.words.with("rail.key", &[("name", &name), ("key", key)]));
        }
    }
    if here.pages.iter().any(|(_, name)| !name.is_empty()) {
        let names: Vec<String> = here.pages.iter().map(|(_, name)| kit.say(name)).collect();
        let now = here.pages.iter().position(|(page, _)| *page == open);
        let pressed = kit.tabs(ui, top, &names, now).filter(|n| Some(*n) != now);
        to = pressed.map(|n| here.pages[n].0).or(to);
    }
    to
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_bar_uses_the_keys_of_the_engine() {
        let engine = include_str!("../../../../unreal/Source/FFPlayer/Private/FFKeys.cpp");
        for e in &RAIL {
            assert!(engine.contains(&format!("{{TEXT(\"{}\")", e.action)), "the engine has no action {}", e.action);
        }
    }

    #[test]
    fn a_key_opens_its_page_and_closes_it_again() {
        assert_eq!(by_key("map", Screen::Bag), Some(Some(Screen::Map)));
        assert_eq!(by_key("map", Screen::Map), Some(None));
        assert_eq!(by_key("stage", Screen::Guild), Some(None));
        assert_eq!(by_key("contract", Screen::Guild), Some(Some(Screen::Contract)));
        assert_eq!(by_key("jump", Screen::Map), None);
        assert_eq!(by_key("map", Screen::Machine(1)), None);
    }
}
