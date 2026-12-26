//! Before the game: a large dial whose hand points to what the player looks at, and beside it the
//! worlds they know, a new one, or the invitation of a friend.

use crate::fine;
use crate::kit::*;
use crate::look::*;
use crate::screens::link;
use crate::{Door, Next, Screen, Want};
use egui::{pos2, vec2, Align2, Color32, Pos2, Rect, Sense, Stroke, Ui, Vec2};
use serde_json::{json, Value};

/// The longest name that can be typed, in letters.
const LONGEST: usize = 24;
/// An invitation is about 100 letters; a whole message of a friend may come along.
const LONGEST_MESSAGE: usize = 2000;
/// The dial, and where its middle lies left of the edge of the screen.
const DIAL: f32 = 296.0;
const HUB: f32 = -64.0;
/// Between two things on the dial, in radians.
const STEP: f32 = 0.235;

#[derive(Clone, Copy, PartialEq, Eq, Default)]
enum Page {
    #[default]
    None,
    Worlds,
    /// What can be done with the chosen world of our own.
    Manage,
    /// The moments that the chosen world can go back to.
    Older,
    Begin,
    Join,
}

#[derive(Default)]
pub struct Start {
    about: Value,
    link: Value,
    page: Page,
    chosen: u64,
    /// The world that the player was asked about before it is forgotten.
    sure: u64,
    /// When they were asked.
    asked: f64,
    /// Asked for when the page opens: the door reads files for it.
    older: Option<Value>,
    /// The step that is chosen there.
    moment: u64,
    /// The new name of the chosen world.
    renamed: String,
    /// The player's own name, once it came from the door.
    name: Option<String>,
    world: String,
    friends: bool,
    far: bool,
    open: bool,
    invitation: String,
    /// What the invitation says, and for which text.
    read: (String, Value),
}

impl Start {
    pub fn refresh(&mut self, door: &dyn Door) {
        self.about = door.ask(&json!({"ask": "start"}));
        self.link = door.ask(&json!({"ask": "link"}));
        if self.name.is_none() {
            self.name = Some(text_of(&self.about["name"]).to_owned());
        }
        if self.page != Page::Older {
            self.older = None;
        } else if self.older.is_none() {
            self.older = Some(door.ask(&json!({"ask": "older", "world": self.chosen})));
        }
        if self.read.0 != self.invitation {
            let read = door.ask(&json!({"ask": "invitation", "text": self.invitation}));
            self.read = (self.invitation.clone(), read);
        }
        let worlds = list(&self.about["worlds"]);
        if !worlds.iter().any(|w| w["id"] == self.chosen) {
            self.sure = 0;
            self.chosen = worlds.first().and_then(|w| w["id"].as_u64()).unwrap_or(0);
        }
    }

    /// Text from the clipboard. False: this screen has no use for it.
    pub fn paste(&mut self, text: &str) -> bool {
        let ours = self.page == Page::Join;
        if ours {
            self.invitation = text.trim().chars().take(LONGEST_MESSAGE).collect();
        }
        ours
    }

    /// Escape goes back to the dial alone.
    pub fn back(&mut self) {
        self.page = Page::None;
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let screen = ui.ctx().content_rect();
        shade(ui, screen);
        let busy = text_of(&self.link["state"]);
        let busy = matches!(busy, "connecting" | "ended");
        let mut next = self.dial(ui, kit, screen, !busy);
        let left = HUB + DIAL + 268.0;
        let right = (screen.right() - 48.0).min(left + 660.0);
        let place = Rect::from_min_max(pos2(left, screen.top() + 104.0), pos2(right, screen.bottom() - 48.0));
        if busy {
            let middle = pos2(place.center().x, screen.center().y + 26.0);
            let high = if yes(&self.link["mend"]) { 380.0 } else { 330.0 };
            let tall = Rect::from_center_size(middle, vec2(place.width(), high));
            return link::page(ui, kit, tall, &self.link, false).unwrap_or(next);
        }
        if self.page == Page::None {
            return next;
        }
        let tall = match self.page {
            Page::Worlds => 196.0 + 72.0 * list(&self.about["worlds"]).len() as f32,
            Page::Manage => 440.0,
            Page::Older => 240.0 + 54.0 * list(self.older.as_ref().unwrap_or(&Value::Null)).len().max(1) as f32,
            Page::Begin => 516.0,
            _ => 482.0,
        };
        let middle = pos2(place.center().x, screen.center().y + 26.0);
        let place = Rect::from_center_size(middle, vec2(place.width(), tall.min(place.height()))).intersect(place);
        fine::window(ui.painter(), place);
        let room = place.shrink2(vec2(34.0, 26.0));
        let acted = match self.page {
            Page::None => Next::Stay,
            Page::Worlds => self.worlds(ui, kit, room),
            Page::Manage => self.manage(ui, kit, room),
            Page::Older => self.older(ui, kit, room),
            Page::Begin => self.begin(ui, kit, room),
            Page::Join => self.join(ui, kit, room),
        };
        if acted != Next::Stay {
            next = acted;
        }
        next
    }

    /// Name and choices around a large dial that reaches out of the left edge.
    fn dial(&mut self, ui: &mut Ui, kit: &Kit, screen: Rect, on: bool) -> Next {
        let p = ui.painter().clone();
        let hub = pos2(screen.left() + HUB, screen.center().y + 26.0);
        let at = |a: f32, r: f32| hub + vec2(a.cos(), a.sin()) * r;
        // In a low window the dial reaches up beside the title, which then makes room.
        let up = hub.y - screen.top() - 92.0;
        let rim = hub.x + ((DIAL + 14.0).powi(2) - up * up).max(0.0).sqrt() + 18.0;
        let title = rim.max(screen.left() + 48.0);
        kit.write(
            &p,
            pos2(title, screen.top() + 58.0),
            Align2::LEFT_CENTER,
            &kit.say("start.title"),
            54.0,
            HEAD,
            Weight::Title,
        );
        fine::rod(&p, pos2(title, screen.top() + 92.0), 330.0);

        let last = list(&self.about["worlds"]).iter().find(|w| w["days"].is_number() && w["deleted"].is_null());
        let mut items: Vec<(&str, Option<Page>)> = vec![
            ("worlds", Some(Page::Worlds)),
            ("begin", Some(Page::Begin)),
            ("join", Some(Page::Join)),
            ("settings", None),
            ("leave", None),
        ];
        if last.is_some() {
            items.insert(0, ("play_on", None));
        }
        let middle = (items.len() - 1) as f32 / 2.0;
        let mut next = Next::Stay;
        // Those two are reached from the worlds.
        let shown = if matches!(self.page, Page::Manage | Page::Older) { Page::Worlds } else { self.page };
        let mut aim = items.iter().position(|(_, page)| page.is_some_and(|page| page == shown));
        let mut rows = vec![];
        for (i, (id, page)) in items.iter().enumerate() {
            let a = (i as f32 - middle) * STEP;
            let from = at(a, DIAL + 34.0);
            let words = kit.say(&format!("start.{id}"));
            let big = p.layout_no_wrap(words.clone(), Weight::Medium.font(25.0), Color32::PLACEHOLDER);
            let place = Rect::from_min_size(from - vec2(8.0, 25.0), vec2(big.size().x.max(150.0) + 20.0, 50.0));
            let sense = if on { Sense::click() } else { Sense::hover() };
            let r = ui.interact(place, ui.scope_id().with(*id), sense);
            kit.speak(&r, &words, on);
            let near = on && (r.hovered() || r.has_focus());
            if near {
                aim = Some(i);
            }
            if on && r.clicked() {
                match (page, *id) {
                    (Some(page), _) => {
                        self.page = *page;
                        self.sure = 0;
                    }
                    (_, "settings") => next = Next::Open(Screen::Settings),
                    (_, "leave") => next = Next::Want(Want::Leave),
                    _ => next = Next::Wish(json!({"do": "play_world", "world": last.map(|w| &w["id"])})),
                }
            }
            let here = page.is_some_and(|page| page == shown);
            rows.push((from, big, near || here));
        }
        let aim = aim.unwrap_or(0);
        let hand = ui.ctx().animate_value_with_time(ui.scope_id().with("hand"), (aim as f32 - middle) * STEP, 0.22);
        face(&p, hub, hand, middle * STEP + 0.12, on);
        for (from, words, lit) in rows {
            let colour = match (on, lit) {
                (false, _) => SOFT.gamma_multiply(0.5),
                (_, true) => fine::OPEN,
                _ => TEXT,
            };
            p.galley(from - vec2(0.0, words.size().y / 2.0), words, colour);
        }
        if let Some(w) = last {
            let a = -middle * STEP;
            let below = at(a, DIAL + 34.0) + vec2(1.0, 21.0);
            let name = name_of(kit, w);
            kit.write_in(&p, below - vec2(0.0, 7.0), 200.0, &name, SMALL, SOFT, Weight::Regular);
        }
        next
    }

    fn worlds(&mut self, ui: &mut Ui, kit: &Kit, mut room: Rect) -> Next {
        head(ui, kit, &mut room, "start.worlds");
        let worlds = list(&self.about["worlds"]).to_vec();
        if worlds.is_empty() {
            inside(ui, room, "none", |ui| kit.text(ui, kit.say("start.no_worlds"), BODY, SOFT, Weight::Regular));
            return Next::Stay;
        }
        let foot = cut_bottom(&mut room, 40.0);
        room.max.y -= 12.0;
        let mut next = Next::Stay;
        scrolled(ui, room, "worlds", |ui| {
            ui.spacing_mut().item_spacing.y = 10.0;
            for w in &worlds {
                let id = w["id"].as_u64().unwrap_or(0);
                let (on, _) = ui.allocate_exact_size(vec2(ui.available_width() - 12.0, 62.0), Sense::hover());
                let name = name_of(kit, w);
                let kind = if id == self.chosen { Card::Chosen } else { Card::Plain };
                let r = kit.card(ui, on, ui.scope_id().with(id), &name, kind);
                if r.clicked() {
                    self.chosen = id;
                    self.sure = 0;
                }
                let left = w["deleted"].as_u64();
                if r.double_clicked() && left.is_none() {
                    next = Next::Wish(json!({"do": "play_world", "world": id}));
                }
                let p = ui.painter();
                let wide = on.width() - 190.0;
                kit.write_in(p, on.min + vec2(18.0, 8.0), wide, &name, 19.0, fine::NAME, Weight::Bold);
                let place = match left {
                    Some(1) => kit.say("start.deleted_last"),
                    Some(n) => kit.words.with("start.deleted", &[("n", &n.to_string())]),
                    None if yes(&w["mine"]) => kit.say("start.here"),
                    None => kit.words.with("start.there", &[("host", text_of(&w["host"]))]),
                };
                kit.write_in(p, on.min + vec2(18.0, 33.0), wide, &place, SMALL, SOFT, Weight::Regular);
                let side = on.right_center() - vec2(18.0, 0.0);
                kit.write(p, side, Align2::RIGHT_CENTER, &when(kit, &w["days"]), SMALL, TEXT, Weight::Regular);
            }
        });
        let Some(w) = worlds.iter().find(|w| w["id"] == self.chosen) else { return next };
        let play = Rect::from_min_max(pos2(foot.right() - 170.0, foot.top()), foot.max);
        if w["deleted"].is_number() {
            if kit.button_at(ui, play, &kit.say("start.restore"), Kind::Main, true).clicked() {
                self.sure = 0;
                return Next::Wish(json!({"do": "restore_world", "world": self.chosen}));
            }
            let place = Rect::from_min_size(foot.min, vec2(200.0, foot.height()));
            if self.twice(ui, kit, place, "start.for_good", Kind::Plain, true) {
                return Next::Wish(json!({"do": "delete_world", "world": self.chosen, "for_good": true}));
            }
            return next;
        }
        if kit.button_at(ui, play, &kit.say("start.play"), Kind::Main, true).clicked() {
            next = Next::Wish(json!({"do": "play_world", "world": self.chosen}));
        }
        if yes(&w["mine"]) {
            let more = Rect::from_min_max(pos2(play.left() - 142.0, foot.top()), pos2(play.left() - 12.0, foot.max.y));
            if kit.button_at(ui, more, &kit.say("start.manage"), Kind::Plain, true).clicked() {
                (self.page, self.sure) = (Page::Manage, 0);
                self.renamed = text_of(&w["name"]).to_owned();
            }
            let place = Rect::from_min_max(foot.min + vec2(0.0, 6.0), pos2(more.left() - 12.0, foot.max.y));
            let friends = yes(&w["friends"]);
            if inside(ui, place, "friends", |ui| kit.check(ui, &kit.say("start.friends"), friends)).clicked() {
                next = Next::Wish(json!({"do": "let_friends_in", "world": self.chosen, "friends": !friends}));
            }
        } else {
            let place = Rect::from_min_size(foot.min, vec2(150.0, foot.height()));
            if self.twice(ui, kit, place, "start.forget", Kind::Plain, true) {
                next = Next::Wish(json!({"do": "forget_world", "world": self.chosen}));
            }
        }
        next
    }

    /// A button that asks once more, with the words of `key` and `key_sure`. True at the second press,
    /// unless it was a double click.
    fn twice(&mut self, ui: &mut Ui, kit: &Kit, place: Rect, key: &str, kind: Kind, on: bool) -> bool {
        let sure = self.sure == self.chosen;
        let words = if sure { kit.say(&format!("{key}_sure")) } else { kit.say(key) };
        let now = ui.input(|i| i.time);
        if !kit.button_at(ui, place, &words, kind, on).clicked() || (sure && now < self.asked + 0.6) {
            return false;
        }
        (self.sure, self.asked) = if sure { (0, 0.0) } else { (self.chosen, now) };
        sure
    }

    fn manage(&mut self, ui: &mut Ui, kit: &Kit, mut room: Rect) -> Next {
        head(ui, kit, &mut room, "start.manage_world");
        let foot = cut_bottom(&mut room, 40.0);
        let leave = Rect::from_min_size(foot.min, vec2(150.0, foot.height()));
        if kit.button_at(ui, leave, &kit.say("start.back"), Kind::Plain, true).clicked() {
            (self.page, self.sure) = (Page::Worlds, 0);
        }
        let Some(w) = list(&self.about["worlds"]).iter().find(|w| w["id"] == self.chosen) else { return Next::Stay };
        let name = text_of(&w["name"]).to_owned();
        let mut next = Next::Stay;
        // Each thing with its button at the right.
        let row = |room: &mut Rect, high: f32| {
            let mut line = cut_top(room, high);
            let button = cut_right(&mut line, 170.0);
            line.max.x -= 18.0;
            (line, Rect::from_min_size(button.min, vec2(button.width(), 40.0)))
        };
        label(ui, kit, &mut room, "start.world_name");
        let (line, button) = row(&mut room, 40.0);
        let entered = field(ui, kit, line, &mut self.renamed, "start.world_name_hint", LONGEST);
        let new = !self.renamed.trim().is_empty() && self.renamed.trim() != name;
        if kit.button_at(ui, button, &kit.say("start.rename"), Kind::Plain, new).clicked() || (entered && new) {
            next = Next::Wish(json!({"do": "rename_world", "world": self.chosen, "name": self.renamed}));
        }
        room.min.y += 24.0;
        let (line, button) = row(&mut room, 72.0);
        inside(ui, line, "older", |ui| kit.text(ui, kit.say("start.older_offer"), BODY, SOFT, Weight::Regular));
        if kit.button_at(ui, button, &kit.say("start.older"), Kind::Plain, true).clicked() {
            (self.page, self.moment, self.sure, self.older) = (Page::Older, 0, 0, None);
            return Next::Ask;
        }
        room.min.y += 10.0;
        let (line, button) = row(&mut room, 72.0);
        inside(ui, line, "delete", |ui| kit.text(ui, kit.say("start.delete_about"), BODY, SOFT, Weight::Regular));
        if self.twice(ui, kit, button, "start.delete", Kind::Plain, true) {
            self.page = Page::Worlds;
            next = Next::Wish(json!({"do": "delete_world", "world": self.chosen}));
        }
        next
    }

    fn older(&mut self, ui: &mut Ui, kit: &Kit, mut room: Rect) -> Next {
        head(ui, kit, &mut room, "start.older");
        let Some(older) = self.older.clone() else { return Next::Ask };
        let foot = cut_bottom(&mut room, 40.0);
        let leave = Rect::from_min_size(foot.min, vec2(150.0, foot.height()));
        if kit.button_at(ui, leave, &kit.say("start.keep"), Kind::Plain, true).clicked() {
            (self.page, self.sure) = (Page::Manage, 0);
        }
        let about = if list(&older).is_empty() { "start.no_older" } else { "start.older_about" };
        let place = cut_top(&mut room, 48.0);
        inside(ui, place, "about", |ui| kit.text(ui, kit.say(about), BODY, SOFT, Weight::Regular));
        scrolled(ui, room, "older", |ui| {
            ui.spacing_mut().item_spacing.y = 8.0;
            for m in list(&older) {
                let step = m["step"].as_u64().unwrap_or(0);
                let (on, _) = ui.allocate_exact_size(vec2(ui.available_width() - 12.0, 46.0), Sense::hover());
                let minutes = m["minutes"].as_u64().unwrap_or(0);
                let (h, left) = ((minutes / 60).to_string(), (minutes % 60).to_string());
                let ago = match minutes {
                    0..60 => kit.words.with("start.ago_minutes", &[("m", &left)]),
                    _ => kit.words.with("start.ago_hours", &[("h", &h), ("m", &left)]),
                };
                let kind = if step == self.moment { Card::Chosen } else { Card::Plain };
                if kit.card(ui, on, ui.scope_id().with(step), &ago, kind).clicked() {
                    (self.moment, self.sure) = (step, 0);
                }
                let p = ui.painter();
                let at = on.left_center() + vec2(18.0, 0.0);
                kit.write(p, at, Align2::LEFT_CENTER, &ago, BODY, fine::NAME, Weight::Bold);
                let day = match m["days"].as_u64() {
                    Some(0) | None => kit.say("start.written_today"),
                    Some(1) => kit.say("start.written_yesterday"),
                    Some(n) => kit.words.with("start.written_days", &[("n", &n.to_string())]),
                };
                let side = on.right_center() - vec2(18.0, 0.0);
                kit.write(p, side, Align2::RIGHT_CENTER, &day, SMALL, TEXT, Weight::Regular);
            }
        });
        let chosen = list(&older).iter().any(|m| m["step"] == self.moment);
        let go = Rect::from_min_max(pos2(foot.right() - 200.0, foot.top()), foot.max);
        if self.twice(ui, kit, go, "start.go_back", Kind::Main, chosen) {
            self.page = Page::Worlds;
            return Next::Wish(json!({"do": "play_world", "world": self.chosen, "back_to": self.moment}));
        }
        Next::Stay
    }

    fn begin(&mut self, ui: &mut Ui, kit: &Kit, mut room: Rect) -> Next {
        head(ui, kit, &mut room, "start.begin");
        let button = foot(&mut room);
        self.own_name(ui, kit, &mut room);
        label(ui, kit, &mut room, "start.world_name");
        let place = cut_top(&mut room, 38.0);
        let entered = field(ui, kit, place, &mut self.world, "start.world_name_hint", LONGEST);
        room.min.y += 14.0;
        let tick = cut_top(&mut room, 30.0);
        if inside(ui, tick, "friends", |ui| kit.check(ui, &kit.say("start.friends"), self.friends)).clicked() {
            self.friends = !self.friends;
        }
        room.min.y += 4.0;
        let tick = cut_top(&mut room, 30.0);
        if self.friends && inside(ui, tick, "far", |ui| kit.check(ui, &kit.say("start.far"), self.far)).clicked() {
            self.far = !self.far;
        }
        room.min.y += 4.0;
        let tick = cut_top(&mut room, 30.0);
        if self.friends && inside(ui, tick, "open", |ui| kit.check(ui, &kit.say("start.open"), self.open)).clicked() {
            self.open = !self.open;
        }
        room.min.y += 14.0;
        // Beside the button there is room for all of it.
        let place = Rect::from_min_max(room.min, pos2(button.left() - 18.0, button.bottom()));
        inside(ui, place, "about", |ui| kit.text(ui, kit.say("start.begin_about"), BODY, SOFT, Weight::Regular));
        if kit.button_at(ui, button, &kit.say("start.begin_now"), Kind::Main, true).clicked() || entered {
            return self
                .go(json!({"do": "start_world", "name": self.world, "friends": self.friends, "far": self.far, "open": self.open}));
        }
        Next::Stay
    }

    fn join(&mut self, ui: &mut Ui, kit: &Kit, mut room: Rect) -> Next {
        head(ui, kit, &mut room, "start.join");
        let button = foot(&mut room);
        self.own_name(ui, kit, &mut room);
        label(ui, kit, &mut room, "start.invitation");
        let mut place = cut_top(&mut room, 38.0);
        let paste = cut_right(&mut place, 110.0);
        place.max.x -= 12.0;
        let entered = field(ui, kit, place, &mut self.invitation, "start.invitation_hint", LONGEST_MESSAGE);
        let mut next = Next::Stay;
        if kit.button_at(ui, paste, &kit.say("start.paste"), Kind::Plain, true).clicked() {
            next = Next::Want(Want::Paste);
        }
        room.min.y += 12.0;
        let line = cut_top(&mut room, 28.0);
        let known = self.read.0 == self.invitation;
        let good = known && yes(&self.read.1["ok"]);
        if !known {
            next = Next::Ask;
        } else if !self.invitation.is_empty() {
            let p = ui.painter();
            let sign = line.left_center() + vec2(11.0, 0.0);
            let words = match (good, yes(&self.read.1["known"]), yes(&self.read.1["team"])) {
                (false, ..) => "start.not_whole",
                (_, true, _) => "start.known",
                (_, _, true) => "start.into_team",
                _ => "start.own_team",
            };
            if good {
                fine::tick(p, sign, 16.0);
            } else {
                fine::seal(p, sign, 18.0);
            }
            let at = line.left_center() + vec2(30.0, 0.0);
            let colour = if good { TEXT } else { BAD };
            kit.write(p, at, Align2::LEFT_CENTER, &kit.say(words), BODY, colour, Weight::Regular);
        }
        room.min.y += 8.0;
        inside(ui, room, "about", |ui| kit.text(ui, kit.say("start.join_about"), BODY, SOFT, Weight::Regular));
        if kit.button_at(ui, button, &kit.say("start.join_now"), Kind::Main, good).clicked() || (entered && good) {
            return self.go(json!({"do": "join_world", "invitation": self.invitation}));
        }
        next
    }

    fn own_name(&mut self, ui: &mut Ui, kit: &Kit, room: &mut Rect) {
        label(ui, kit, room, "start.your_name");
        let place = cut_top(room, 38.0);
        let name = self.name.get_or_insert_default();
        field(ui, kit, place, name, "start.your_name_hint", LONGEST);
        room.min.y += 14.0;
    }

    /// The name goes first, because nobody comes in without one. If it is missing the second is
    /// refused, which says so.
    fn go(&self, wish: Value) -> Next {
        Next::Wishes(vec![json!({"do": "rename_player", "name": self.name}), wish])
    }
}

/// The world behind stays in sight on the right.
fn shade(ui: &Ui, screen: Rect) {
    let mut mesh = egui::Mesh::default();
    let dark = |a: u8| Color32::from_rgba_unmultiplied(7, 6, 6, a);
    for (part, a) in [(0.0, 235), (0.3, 190), (0.62, 90), (1.0, 60)] {
        let x = screen.left() + screen.width() * part;
        mesh.colored_vertex(pos2(x, screen.top()), dark(a));
        mesh.colored_vertex(pos2(x, screen.bottom()), dark(a));
    }
    for i in 0..3 {
        mesh.add_triangle(2 * i, 2 * i + 1, 2 * i + 2);
        mesh.add_triangle(2 * i + 1, 2 * i + 2, 2 * i + 3);
    }
    ui.painter().add(egui::Shape::mesh(mesh));
}

/// Rings, marks and the hand. `reach`: how far the scale goes to both sides.
fn face(p: &egui::Painter, hub: Pos2, hand: f32, reach: f32, on: bool) {
    let at = |a: f32, r: f32| hub + vec2(a.cos(), a.sin()) * r;
    p.circle(hub, DIAL + 14.0, Color32::from_rgba_unmultiplied(18, 16, 14, 225), fine::line(p, 0.7));
    p.circle_stroke(hub, DIAL - 22.0, fine::line(p, 0.35));
    p.circle_stroke(hub, 176.0, fine::line(p, 0.35));
    // Behind it a slow wheel, as in a tower clock.
    let turn = p.ctx().input(|i| i.time) as f32 * 0.02;
    for i in 0..24 {
        let a = turn + i as f32 / 24.0 * std::f32::consts::TAU;
        p.line_segment([at(a, 176.0), at(a, 186.0)], Stroke::new(5.0, fine::BRASS.gamma_multiply(0.22)));
        if i % 4 == 0 {
            p.line_segment([at(a, 70.0), at(a, 176.0)], Stroke::new(3.0, fine::BRASS.gamma_multiply(0.14)));
        }
    }
    let arc = |from: f32, to: f32| -> Vec<Pos2> {
        (0..=48).map(|i| at(from + (to - from) * i as f32 / 48.0, DIAL)).collect()
    };
    p.add(egui::Shape::line(arc(-reach, reach), Stroke::new(4.0, fine::EMPTY)));
    for i in -60..=60 {
        let a = i as f32 * STEP / 10.0;
        let long = if i % 5 == 0 { 9.0 } else { 5.0 };
        p.line_segment([at(a, DIAL + 14.0 - long), at(a, DIAL + 14.0)], fine::line(p, 0.8));
    }
    let light = if on { GOLD } else { SOFT.gamma_multiply(0.5) };
    p.add(egui::Shape::line(arc(hand - 0.07, hand + 0.07), Stroke::new(4.0, light)));
    let side = vec2(-hand.sin(), hand.cos()) * 3.5;
    let root = at(hand, 60.0);
    p.add(egui::Shape::convex_polygon(vec![root - side, at(hand, DIAL - 9.0), root + side], light, Stroke::NONE));
    fine::glow(p, at(hand, DIAL), Vec2::splat(46.0), light.gamma_multiply(0.25));
}

fn head(ui: &Ui, kit: &Kit, room: &mut Rect, words: &str) {
    let on = cut_top(room, 34.0);
    let p = ui.painter();
    kit.write(p, on.left_center(), Align2::LEFT_CENTER, &kit.say(words), 30.0, HEAD, Weight::Title);
    fine::rod(p, pos2(on.left(), on.bottom() + 6.0), on.width());
    room.min.y += 26.0;
}

/// The place of the one button at the bottom.
fn foot(room: &mut Rect) -> Rect {
    let on = cut_bottom(room, 40.0);
    room.max.y -= 8.0;
    Rect::from_min_max(pos2(on.right() - 190.0, on.top()), on.max)
}

fn label(ui: &Ui, kit: &Kit, room: &mut Rect, words: &str) {
    let on = cut_top(room, 24.0);
    kit.write(ui.painter(), on.left_top(), Align2::LEFT_TOP, &kit.say(words), SMALL, SOFT, Weight::Regular);
}

/// One line to write in. True when the player ends it with Enter.
pub(crate) fn field(ui: &mut Ui, kit: &Kit, place: Rect, text: &mut String, hint: &str, most: usize) -> bool {
    let words = kit.say(hint);
    kit.look.plate(ui.painter(), "sunk", place);
    if text.is_empty() {
        let at = place.left_center() + vec2(12.0, 0.0);
        kit.write(ui.painter(), at, Align2::LEFT_CENTER, &words, BODY, SOFT.gamma_multiply(0.7), Weight::Regular);
    }
    let edit = egui::TextEdit::singleline(text)
        .id_salt(hint)
        .char_limit(most)
        .font(Weight::Regular.font(BODY))
        .text_color(TEXT)
        .frame(egui::Frame::NONE)
        .align(Align2::LEFT_CENTER);
    let r = ui.put(place.shrink2(vec2(11.0, 4.0)), edit);
    kit.spoken.borrow_mut().push((words, place, true));
    if r.has_focus() {
        let line = Stroke::new(1.5, GOLD);
        ui.painter().line_segment([place.left_bottom(), place.right_bottom()], line);
    }
    r.lost_focus() && ui.input(|i| i.key_pressed(egui::Key::Enter))
}

fn name_of(kit: &Kit, world: &Value) -> String {
    match text_of(&world["name"]) {
        "" => kit.say("start.friends_world"),
        name => name.to_owned(),
    }
}

fn when(kit: &Kit, days: &Value) -> String {
    match days.as_u64() {
        None => kit.say("start.new"),
        Some(0) => kit.say("start.today"),
        Some(1) => kit.say("start.yesterday"),
        Some(n) => kit.words.with("start.days", &[("n", &n.to_string())]),
    }
}
