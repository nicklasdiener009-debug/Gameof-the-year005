//! The bag with making by hand beside it, or a chest with the bag beside it.

use crate::fine;
use crate::kit::*;
use crate::look::*;
use crate::{Door, Next};
use egui::{pos2, vec2, Align2, Color32, Id, Rect, Response, Sense, Ui, Vec2};
use serde_json::{json, Value};

const SIDE: f32 = 60.0;
const STEP: f32 = SIDE + 7.0;
const BAG_COLUMNS: usize = 8;
/// Beside each other when a chest is open, in both together.
const MOST_COLUMNS: usize = 16;
const FEWEST_COLUMNS: usize = 6;
const MOST_ROWS: usize = 7;
const HEAD_ROOM: f32 = 38.0;

/// What was last asked for all at once, to say when a part of it stayed behind.
#[derive(Clone, Copy, PartialEq, Eq)]
enum All {
    Taken,
    Stored,
}

#[derive(Default)]
pub struct Bag {
    /// The chest that is open, or none for the bag alone.
    chest_id: Option<u64>,
    bag: Value,
    chest: Value,
    /// The clock and the safe pocket of an expedition, or null at home.
    trip: Value,
    item: String,
    recipe: String,
    /// The kind of things that the shelf of crafts shows, or all.
    kind: Option<usize>,
    all: Option<All>,
    /// The cart rounds are shown instead of the yard's load.
    rounds: bool,
    /// The horse or cart shown was asked to go back into the bag.
    gave: bool,
    /// What is open turned out to be a parcel: once it is empty, it is gone, and the screen with it.
    parcel: bool,
    offer: super::rounds::Draft,
    /// What the villages make is shown instead of the chest, with what is searched for there.
    village: Option<String>,
    villages: Value,
    /// The order the player has put their things in, for as long as the game runs.
    order: Vec<String>,
}

impl Bag {
    /// Opens on a chest or on the bag alone; the player's own order of things stays.
    pub fn turn_to(&mut self, chest_id: Option<u64>) {
        let order = std::mem::take(&mut self.order);
        *self = Self { chest_id, order, ..Self::default() };
    }

    /// Puts the stacks as the player wants them. What is new stands at the end.
    fn arrange(&mut self) {
        let order = &self.order;
        if let Some(stacks) = self.bag["stacks"].as_array_mut() {
            stacks.sort_by_key(|s| order.iter().position(|i| s["item"] == i.as_str()).unwrap_or(usize::MAX));
        }
    }

    /// Moves a thing onto the place of another, or to the end.
    fn move_item(&mut self, item: &str, to: Option<&str>) {
        let stacks = list(&self.bag["stacks"]);
        let mut order: Vec<String> = items(stacks).into_iter().map(str::to_owned).collect();
        let Some(from) = order.iter().position(|i| i == item) else { return };
        let at = to.and_then(|to| order.iter().position(|i| i == to)).unwrap_or(order.len() - 1);
        let moved = order.remove(from);
        order.insert(at.min(order.len()), moved);
        self.order = order;
        self.arrange();
    }

    pub fn refresh(&mut self, door: &dyn Door) {
        self.bag = door.ask(&json!({"ask": "bag"}));
        self.trip = door.ask(&json!({"ask": "expedition"}));
        self.arrange();
        if let Some(entity) = self.chest_id {
            self.chest = door.ask(&json!({"ask": "chest", "entity": entity}));
            self.parcel |= yes(&self.chest["parcel"]);
            if self.village.is_some() {
                self.villages = door.ask(&json!({"ask": "village", "entity": entity}));
            }
        }
    }

    pub fn show(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        if self.chest_id.is_none() {
            return self.show_bag(ui, kit);
        }
        if self.parcel && !yes(&self.chest["parcel"]) {
            return Next::Close;
        }
        if self.chest["machine"].is_null() && !self.parcel {
            if self.gave {
                return Next::Close;
            }
            let w = kit.window(ui, &kit.say("bag.inside"), vec2(620.0, 220.0));
            kit.write_in(ui.painter(), w.room.min, w.room.width(), &kit.say("bag.gone"), BIG, TEXT, Weight::Medium);
            return if w.closed { Next::Close } else { Next::Stay };
        }
        if self.rounds && !self.chest["rounds"].is_null() {
            let yard = self.chest_id.unwrap_or_default();
            let (next, back) =
                super::rounds::show(ui, kit, yard, &self.chest["rounds"], &self.chest["stacks"], &mut self.offer);
            self.rounds = !back;
            return next;
        }
        if let Some(search) = self.village.as_mut().filter(|_| yes(&self.chest["village"])) {
            let chest = self.chest_id.unwrap_or_default();
            let (next, back) = super::village::show(ui, kit, chest, &self.villages, search);
            if back {
                self.village = None;
            }
            return next;
        }
        if num(&self.chest["slots"]) == 0.0 && !self.parcel {
            return self.show_tank(ui, kit);
        }
        self.show_chest(ui, kit)
    }

    // The bag alone

    fn show_bag(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        let w = kit.window(ui, &kit.say("bag.title"), vec2(1180.0, 676.0));
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let mut left = cut_left(&mut room, BAG_COLUMNS as f32 * STEP + 6.0);
        room.min.x += 10.0;

        let stacks = list(&self.bag["stacks"]).to_vec();
        if total(&stacks, &self.item) == 0.0 {
            self.item = text_of(&stacks.first().unwrap_or(&Value::Null)["item"]).to_owned();
        }
        let rows = slots_of(&self.bag).div_ceil(BAG_COLUMNS).min(5);
        let grid = cut_top(&mut left, HEAD_ROOM + rows as f32 * STEP + 4.0);
        let touched = slots(ui, kit, grid, "bag.carry", &self.bag, BAG_COLUMNS, Some(&self.item), true);
        let sort = Rect::from_min_size(pos2(grid.right() - 228.0, grid.top() - 3.0), vec2(70.0, 26.0));
        if kit.button_at(ui, sort, &kit.say("bag.sort"), Kind::Plain, true).clicked() {
            let mut all: Vec<String> = items(list(&self.bag["stacks"])).into_iter().map(str::to_owned).collect();
            all.sort_by_key(|i| kit.words.name("item", i));
            self.order = all;
            self.arrange();
        }
        let near = touched.near.map(|i| text_of(&stacks[i]["item"]).to_owned());
        let moved = touched.moved.map(|(from, to)| {
            let item = |n: usize| stacks.get(n).map(|s| text_of(&s["item"]).to_owned());
            (item(from), item(to))
        });
        if let Some((i, _)) = touched.pressed {
            self.item = text_of(&stacks[i]["item"]).to_owned();
        }
        let shown = near.unwrap_or_else(|| self.item.clone());
        self.about_item(ui, kit, left, &shown);

        if let Some((Some(item), to)) = moved {
            self.move_item(&item, to.as_deref());
        }
        if !self.trip["pocket"].is_null() {
            next = self.on_a_trip(ui, kit, room).unwrap_or(next);
        } else if let Some(recipe) = self.crafts(ui, kit, &mut room) {
            next = recipe;
        }
        next
    }

    fn about_item(&mut self, ui: &mut Ui, kit: &Kit, place: Rect, item: &str) {
        let room = kit.hollow(ui.painter(), place);
        if item.is_empty() {
            inside(ui, room, "empty", |ui| {
                kit.text(ui, kit.say("bag.empty"), BIG, HEAD, Weight::Bold);
                kit.text(ui, kit.say("bag.empty_why"), BODY, TEXT, Weight::Regular);
            });
            return;
        }
        let same: Vec<&Value> = list(&self.bag["stacks"]).iter().filter(|s| s["item"] == item).collect();
        let amount: f64 = same.iter().map(|s| num(&s["amount"])).sum();
        let words = kit.words.with(
            if same.len() == 1 { "bag.have_one" } else { "bag.have" },
            &[
                ("amount", &kit.words.amount(item, amount)),
                ("stacks", &same.len().to_string()),
                ("stack", &kit.words.number(same.first().map_or(0.0, |s| num(&s["stack"])), 0)),
            ],
        );
        let p = ui.painter().clone();
        let picture = Rect::from_min_size(room.min, Vec2::splat(56.0));
        kit.draw_icon(&p, &format!("item.{item}"), picture, Color32::WHITE);
        let x = picture.right() + 14.0;
        let wide = room.right() - x;
        kit.write_in(&p, pos2(x, room.top() + 3.0), wide, &kit.words.name("item", item), BIG, HEAD, Weight::Bold);
        kit.write_in(&p, pos2(x, room.top() + 31.0), wide, &words, SMALL, SOFT, Weight::Regular);

        let uses: Vec<(String, String)> = list(&self.bag["by_hand"])
            .iter()
            .filter(|r| list(&r["inputs"]).iter().any(|i| i["item"] == item))
            .map(|r| (text_of(&r["recipe"]).to_owned(), text_of(&r["outputs"][0]["item"]).to_owned()))
            .collect();
        let foot = room.bottom() - if uses.is_empty() { 0.0 } else { 46.0 };
        let about = kit.words.text("item", item, "description");
        let mut job = egui::text::LayoutJob::simple(about.to_owned(), Weight::Regular.font(BODY), TEXT, room.width());
        job.wrap.max_rows = ((foot - picture.bottom() - 8.0) / 20.0).max(0.0) as usize;
        if job.wrap.max_rows > 0 {
            p.galley(pos2(room.left(), picture.bottom() + 8.0), p.layout_job(job), TEXT);
        }
        if uses.is_empty() {
            return;
        }
        let line = Rect::from_min_max(pos2(room.left(), foot + 4.0), room.max);
        let words = kit.say("bag.used_for");
        let wide = kit.write(&p, line.left_center(), Align2::LEFT_CENTER, &words, BODY, SOFT, Weight::Medium);
        let fits = ((line.width() - wide - 10.0) / 48.0) as usize;
        for (i, (recipe, makes)) in uses.iter().take(fits).enumerate() {
            let on =
                Rect::from_min_size(pos2(line.left() + wide + 12.0 + i as f32 * 48.0, line.top()), Vec2::splat(42.0));
            let r = small_slot(ui, kit, on, makes);
            if kit.tip(r, &kit.words.name("recipe", recipe)).clicked() {
                self.recipe.clone_from(recipe);
            }
        }
    }

    // On an expedition

    /// The safe pocket, and what can be done with the chosen things: nobody makes anything by hand out there.
    fn on_a_trip(&self, ui: &mut Ui, kit: &Kit, mut room: Rect) -> Option<Next> {
        let pocket = &self.trip["pocket"];
        let wish = |what: &str, item: &str, amount: f64| {
            Some(Next::Wish(json!({"do": what, "item": item, "amount": amount as u64})))
        };
        let mut next = None;
        let grid = cut_top(&mut room, HEAD_ROOM + STEP + 6.0);
        let touched = slots(ui, kit, grid, "bag.pocket", pocket, BAG_COLUMNS, None, false);
        if let Some((i, half)) = touched.pressed {
            let stack = &pocket["stacks"][i];
            let amount = num(&stack["amount"]);
            next = wish("unpocket", text_of(&stack["item"]), if half { (amount / 2.0).ceil() } else { amount });
        }
        let about = cut_top(&mut room, 76.0);
        inside(ui, about, "pocket_about", |ui| {
            kit.text(ui, kit.say("bag.pocket.about"), BODY, TEXT, Weight::Regular);
        });
        if self.item.is_empty() {
            return next;
        }
        let have = total(list(&self.bag["stacks"]), &self.item);
        let stack = list(&self.bag["stacks"]).iter().find(|s| s["item"] == self.item.as_str());
        let one = stack.map_or(1.0, |s| num(&s["amount"]));
        let head = cut_top(&mut room, 40.0);
        inside(ui, head, "chosen", |ui| kit.heading(ui, &kit.words.name("item", &self.item)));
        let wide = (room.width() - 12.0) / 2.0;
        for (what, words) in [("pocket", "bag.pocket.in"), ("drop", "bag.drop")] {
            let mut row = cut_top(&mut room, 44.0);
            let left = Rect::from_min_size(row.min, vec2(wide, 34.0));
            row.min.x += wide + 12.0;
            let right = Rect::from_min_size(row.min, vec2(wide, 34.0));
            let amount = |n: f64| [("amount", kit.words.amount(&self.item, n))];
            for (place, n) in [(left, one), (right, have)] {
                // when the first stack is all there is, one button does
                if place == right && have <= one {
                    continue;
                }
                let gaps = amount(n);
                let words = kit.words.with(words, &[(gaps[0].0, &gaps[0].1)]);
                if kit
                    .button_at(ui, place, &words, if what == "pocket" { Kind::Main } else { Kind::Plain }, true)
                    .clicked()
                {
                    next = wish(what, &self.item, n);
                }
            }
        }
        inside(ui, room, "drop_about", |ui| {
            kit.text(ui, kit.say("bag.drop.about"), SMALL, SOFT, Weight::Regular);
        });
        next
    }

    // Making by hand

    /// Making by hand: a shelf of pictures, sorted by what one looks for, and below it the chosen
    /// thing with all it takes.
    fn crafts(&mut self, ui: &mut Ui, kit: &Kit, room: &mut Rect) -> Option<Next> {
        let all = list(&self.bag["by_hand"]);
        let kinds: Vec<usize> = (0..KINDS.len()).filter(|k| all.iter().any(|r| kind_of(r) == *k)).collect();
        if self.kind.is_some_and(|k| !kinds.contains(&k)) {
            self.kind = None;
        }
        let mut shown: Vec<&Value> = all.iter().filter(|r| self.kind.is_none_or(|k| kind_of(r) == k)).collect();
        // What can be made now stands first.
        shown.sort_by_key(|r| num(&r["times"]) < 1.0);
        if !shown.iter().any(|r| r["recipe"] == self.recipe.as_str()) {
            self.recipe = shown.first().map_or("", |r| text_of(&r["recipe"])).to_owned();
        }
        let of = all.iter().find(|r| r["recipe"] == self.recipe.as_str());
        let detail = of.map(|_| cut_bottom(room, DETAIL));
        let head = cut_top(room, 32.0);
        inside(ui, head, "by_hand", |ui| kit.heading(ui, &kit.say("bag.by_hand")));
        let stop = Rect::from_min_size(head.right_top() - vec2(96.0, 0.0), vec2(92.0, 26.0));
        let stopped = kit.button_at(ui, stop, &kit.say("bag.stop"), Kind::Plain, true).clicked();

        if kinds.len() > 1 {
            let row = cut_top(room, 34.0);
            let wide = ((row.width() + 6.0) / (kinds.len() + 1) as f32 - 6.0).min(150.0);
            for (i, kind) in std::iter::once(None).chain(kinds.iter().map(|k| Some(*k))).enumerate() {
                let on = Rect::from_min_size(row.min + vec2(i as f32 * (wide + 6.0), 0.0), vec2(wide, 28.0));
                let words = kit.say(kind.map_or("bag.kind.all", |k| KINDS[k].0));
                let look = if self.kind == kind { Kind::Main } else { Kind::Plain };
                if kit.button_at(ui, on, &words, look, true).clicked() {
                    self.kind = kind;
                }
            }
        }

        let mut chosen = None;
        scrolled(ui, *room, "crafts", |ui| {
            if all.is_empty() {
                kit.text(ui, kit.say("bag.no_recipes"), BODY, TEXT, Weight::Regular);
                return;
            }
            let room = ui.available_width() - 8.0;
            let columns = ((room + 8.0) / (TILE.x + 8.0)).floor().max(2.0) as usize;
            let tile = vec2((room + 8.0) / columns as f32 - 8.0, TILE.y);
            ui.spacing_mut().item_spacing = vec2(8.0, 8.0);
            for row in shown.chunks(columns) {
                ui.horizontal(|ui| {
                    for r in row {
                        if craft_tile(ui, kit, r, tile, r["recipe"] == self.recipe.as_str()).clicked() {
                            chosen = Some(text_of(&r["recipe"]).to_owned());
                        }
                    }
                });
            }
        });
        let next = of.zip(detail).and_then(|(r, on)| craft_detail(ui, kit, r, on));
        if let Some(recipe) = chosen {
            self.recipe = recipe;
        }
        if stopped {
            return Some(Next::Wish(json!({"do": "stop_crafting"})));
        }
        next
    }

    // A chest and the bag

    fn show_chest(&mut self, ui: &mut Ui, kit: &Kit) -> Next {
        // With large letters there is room for fewer.
        let both = ((ui.ctx().content_rect().width() - 146.0) / STEP) as usize;
        let both = both.clamp(2 * FEWEST_COLUMNS, MOST_COLUMNS);
        let (columns, rows) = share_columns(slots_of(&self.chest), slots_of(&self.bag), both);
        let size = vec2(both as f32 * STEP + 126.0, HEAD_ROOM + rows as f32 * STEP + 212.0);
        // A horse or a hand cart is no chest, but opens the same way.
        let vehicle = self.chest["of"] == "transport";
        let of = if vehicle { "transport" } else { "machine" };
        let title = match self.parcel {
            true => kit.say("parcel.title"),
            false => kit.words.name(of, text_of(&self.chest["machine"])),
        };
        let w = kit.window(ui, &title, size);
        let mut next = if w.closed { Next::Close } else { Next::Stay };
        let mut room = w.room;
        let hint = cut_bottom(&mut room, 20.0);
        if !self.chest["rounds"].is_null() {
            let button = Rect::from_min_size(hint.left_top() - vec2(0.0, 8.0), vec2(150.0, 28.0));
            if kit
                .button_at(ui, button, &kit.say(super::rounds::title(&self.chest["rounds"])), Kind::Plain, true)
                .clicked()
            {
                self.rounds = true;
            }
        }
        if yes(&self.chest["village"]) {
            let place = Rect::from_min_size(hint.right_top() - vec2(170.0, 8.0), vec2(170.0, 28.0));
            if kit.button_at(ui, place, &kit.say("village.open"), Kind::Plain, true).clicked() {
                self.village = Some(String::new());
            }
        }
        if vehicle {
            let button = Rect::from_min_size(hint.left_top() - vec2(0.0, 8.0), vec2(150.0, 28.0));
            if kit.button_at(ui, button, &kit.say("bag.give_back"), Kind::Plain, true).clicked() {
                self.gave = true;
                next = Next::Wish(json!({"do": "give_back", "entity": self.chest_id}));
            }
        }
        let words = kit.say(if self.parcel { "parcel.hint" } else { "bag.hint" });
        kit.write(ui.painter(), hint.center(), Align2::CENTER_CENTER, &words, SMALL, SOFT, Weight::Regular);
        let mut inside_ = cut_left(&mut room, columns as f32 * STEP + 6.0);
        room = cut_right(&mut room, (both - columns) as f32 * STEP + 6.0);

        let inside_foot = cut_bottom(&mut inside_, 36.0);
        let bag_foot = cut_bottom(&mut room, 36.0);
        for (way, title, place, answer, columns) in
            [("take", "bag.inside", inside_, &self.chest, columns), ("put", "bag.bag", room, &self.bag, both - columns)]
        {
            let touched = slots(ui, kit, place, title, answer, columns, None, false);
            // Nothing can be put into a parcel.
            if let Some((i, half)) = touched.pressed.filter(|_| !(self.parcel && way == "put")) {
                let stack = &answer["stacks"][i];
                let amount = num(&stack["amount"]);
                let amount = if half { (amount / 2.0).ceil() } else { amount };
                next = Next::Wish(
                    json!({"do": way, "entity": self.chest_id, "item": stack["item"], "amount": amount as u64}),
                );
            }
        }

        let held = list(&self.chest["stacks"]);
        let carried = list(&self.bag["stacks"]);
        let shared: Vec<&str> =
            items(carried).into_iter().filter(|item| held.iter().any(|s| s["item"] == *item)).collect();
        // What was asked for all at once and is still there had no room.
        match self.all.take() {
            Some(All::Taken) if !held.is_empty() => {
                next = Next::Say(if self.parcel { "parcel.stayed" } else { "bag.some_stayed" })
            }
            Some(All::Stored) if !shared.is_empty() => next = Next::Say("bag.some_kept"),
            _ => {}
        }
        if kit.button_at(ui, inside_foot, &kit.say("bag.take_all"), Kind::Main, !held.is_empty()).clicked() {
            self.all = Some(All::Taken);
            next = self.each("take", &items(held), held);
        }
        if !self.parcel {
            let store = kit.button_at(ui, bag_foot, &kit.say("bag.store_same"), Kind::Plain, !shared.is_empty());
            if store.clicked() {
                self.all = Some(All::Stored);
                next = self.each("put", &shared, carried);
            } else if shared.is_empty() {
                kit.tip(store, &kit.say("bag.store_same_none"));
            }
        }
        next
    }

    fn each(&self, way: &str, what: &[&str], from: &[Value]) -> Next {
        let wish =
            |item: &&str| json!({"do": way, "entity": self.chest_id, "item": item, "amount": total(from, item) as u64});
        Next::Wishes(what.iter().map(wish).collect())
    }

    fn show_tank(&self, ui: &mut Ui, kit: &Kit) -> Next {
        let title = kit.words.name("machine", text_of(&self.chest["machine"]));
        let w = kit.window(ui, &title, vec2(700.0, 300.0));
        let most = num(&self.chest["tank_l"]);
        inside(ui, w.room, "tank", |ui| {
            let stacks = list(&self.chest["stacks"]);
            if stacks.is_empty() {
                kit.text(ui, kit.say("bag.tank_empty"), BIG, TEXT, Weight::Medium);
            }
            for s in stacks {
                let (item, amount) = (text_of(&s["item"]), num(&s["amount"]));
                let (on, _) = ui.allocate_exact_size(vec2(ui.available_width(), 84.0), Sense::hover());
                let p = ui.painter();
                let picture = Rect::from_center_size(on.left_center() + vec2(40.0, 0.0), Vec2::splat(76.0));
                kit.draw_icon(p, &format!("item.{item}"), picture, Color32::WHITE);
                let left = pos2(picture.right() + 16.0, on.top() + 12.0);
                let name = kit.words.name("item", item);
                kit.write(p, left, Align2::LEFT_TOP, &name, BIG, HEAD, Weight::Bold);
                let words = kit.words.with(
                    "bag.tank_of",
                    &[("amount", &kit.words.amount(item, amount)), ("most", &kit.words.amount(item, most))],
                );
                kit.write(p, pos2(on.right(), left.y + 2.0), Align2::RIGHT_TOP, &words, BODY, TEXT, Weight::Bold);
                let bar = Rect::from_min_size(left + vec2(0.0, 34.0), vec2(on.right() - left.x, 20.0));
                kit.bar(p, bar, (amount / most.max(1.0)) as f32, CALM);
            }
            ui.add_space(8.0);
            kit.text(ui, kit.say("bag.tank_hint"), BODY, SOFT, Weight::Regular);
        });
        if w.closed {
            Next::Close
        } else {
            Next::Stay
        }
    }
}

/// Which filled slot the pointer is over, and which was pressed: with Shift or the right
/// button only half of it is meant.
#[derive(Default)]
struct Touched {
    near: Option<usize>,
    pressed: Option<(usize, bool)>,
    /// A stack was dragged from one place to another.
    moved: Option<(usize, usize)>,
}

/// Heading, how many slots are used, and the slots: first what is there, then the empty places.
fn slots(
    ui: &mut Ui,
    kit: &Kit,
    mut place: Rect,
    title: &str,
    answer: &Value,
    columns: usize,
    chosen: Option<&str>,
    movable: bool,
) -> Touched {
    let stacks = list(&answer["stacks"]);
    let count = slots_of(answer);
    let head = cut_top(&mut place, HEAD_ROOM - 12.0);
    inside(ui, head, title, |ui| kit.heading(ui, &kit.say(title)));
    let used = kit.words.with("bag.used", &[("n", &stacks.len().to_string()), ("slots", &count.to_string())]);
    // A parcel has no slots to run out of.
    if !yes(&answer["parcel"]) {
        let at = head.right_top() + vec2(-6.0, 5.0);
        kit.write(ui.painter(), at, Align2::RIGHT_TOP, &used, SMALL, SOFT, Weight::Medium);
    }
    let mut touched = Touched::default();
    scrolled(ui, place, &format!("{title} slots"), |ui| {
        let rows = count.div_ceil(columns);
        let all = ui.allocate_exact_size(vec2(columns as f32 * STEP, rows as f32 * STEP), Sense::hover()).0;
        for i in 0..count {
            let step = vec2((i % columns) as f32, (i / columns) as f32) * STEP;
            let on = Rect::from_min_size(all.min + step + vec2(0.0, 2.0), Vec2::splat(SIDE));
            let Some(stack) = stacks.get(i) else {
                kit.look.plate(ui.painter(), "slot_empty", on);
                continue;
            };
            let item = text_of(&stack["item"]);
            let sense = if movable { Sense::click_and_drag() } else { Sense::click() };
            let r = ui.interact(on, ui.scope_id().with(i), sense);
            if let Some(at) = r.interact_pointer_pos().filter(|_| movable && r.drag_stopped()) {
                let within = at - all.min;
                let (column, row) = ((within.x / STEP).floor(), (within.y / STEP).floor());
                if column >= 0.0 && row >= 0.0 && (column as usize) < columns {
                    touched.moved = Some((i, row as usize * columns + column as usize));
                }
            }
            // What is being dragged hangs on the pointer.
            if let Some(at) = r.interact_pointer_pos().filter(|_| movable && r.dragged()) {
                let layer = egui::LayerId::new(egui::Order::Tooltip, Id::unique("dragged"));
                let held = Rect::from_center_size(at, Vec2::splat(SIDE - 8.0));
                kit.draw_icon(&ui.ctx().layer_painter(layer), &format!("item.{item}"), held, Color32::WHITE);
            }
            let p = ui.painter();
            let hot = chosen == Some(item);
            kit.look.plate(p, if hot { "slot_hot" } else { "slot" }, if hot { on.expand(4.0) } else { on });
            if r.hovered() || r.has_focus() {
                fine::glow(p, on.center(), Vec2::splat(SIDE * 0.5), EMBER.gamma_multiply(0.25));
                touched.near = Some(i);
            }
            kit.draw_icon(p, &format!("item.{item}"), on.shrink(8.0), Color32::WHITE);
            kit.count(p, on.right_bottom() - vec2(5.0, 2.0), &kit.words.amount(item, num(&stack["amount"])));
            let name = kit.words.name("item", item);
            kit.speak(&r, &format!("{title} {name}"), true);
            if r.clicked() || r.secondary_clicked() {
                touched.pressed = Some((i, r.secondary_clicked() || ui.input(|i| i.modifiers.shift)));
            }
            if chosen.is_none() {
                kit.tip(r, &name);
            }
        }
    });
    touched
}

fn small_slot(ui: &Ui, kit: &Kit, on: Rect, item: &str) -> Response {
    let r = ui.interact(on, Id::unique(("use", item)), Sense::click());
    kit.look.plate(ui.painter(), "slot", on);
    if r.hovered() || r.has_focus() {
        fine::glow(ui.painter(), on.center(), on.size() * 0.5, EMBER.gamma_multiply(0.25));
    }
    kit.draw_icon(ui.painter(), &format!("item.{item}"), on.shrink(5.0), Color32::WHITE);
    kit.speak(&r, &kit.words.name("item", item), true);
    r
}

/// The kinds of things made by hand, with the categories of the content that each holds.
const KINDS: [(&str, &[&str]); 4] = [
    ("bag.kind.material", &["metal", "material", "textile", "ore", "raw", "liquid"]),
    ("bag.kind.part", &["part", "frame", "mechanism"]),
    ("bag.kind.food", &["crop", "food", "drink", "treatment", "medicine"]),
    ("bag.kind.gear", &["tool", "weapon", "armour", "ammunition"]),
];
const TILE: egui::Vec2 = vec2(108.0, 104.0);
const DETAIL: f32 = 212.0;

/// A category that is in none of the lists counts as a part.
fn kind_of(r: &Value) -> usize {
    let category = text_of(&r["category"]);
    KINDS.iter().position(|(_, of)| of.contains(&category)).unwrap_or(1)
}

/// The picture and the name, and in the corner how often it can be made now. What can't is dim.
fn craft_tile(ui: &mut Ui, kit: &Kit, r: &Value, size: egui::Vec2, chosen: bool) -> Response {
    let (on, _) = ui.allocate_exact_size(size, Sense::hover());
    let id = text_of(&r["recipe"]);
    let name = kit.words.name("recipe", id);
    let card = kit.card(ui, on, ui.scope_id().with(id), &name, if chosen { Card::Chosen } else { Card::Plain });
    let p = ui.painter();
    let times = num(&r["times"]);
    let ready = times >= 1.0;
    let picture = Rect::from_center_size(pos2(on.center().x, on.top() + 37.0), Vec2::splat(56.0));
    let tint = if ready { Color32::WHITE } else { Color32::from_white_alpha(90) };
    kit.draw_icon(p, &format!("item.{}", text_of(&r["outputs"][0]["item"])), picture, tint);
    let colour = if ready { TEXT } else { SOFT };
    let mut job = egui::text::LayoutJob::simple(name, Weight::Medium.font(SMALL), colour, size.x - 10.0);
    job.halign = egui::Align::Center;
    job.wrap.max_rows = 2;
    let words = p.layout_job(job);
    p.galley(pos2(on.center().x, on.top() + 68.0), words, colour);
    if ready {
        let n = kit.words.number(times, 0);
        kit.write(p, on.right_top() + vec2(-7.0, 5.0), Align2::RIGHT_TOP, &n, SMALL, GOLD, Weight::Bold);
    }
    card
}

fn craft_detail(ui: &mut Ui, kit: &Kit, r: &Value, on: Rect) -> Option<Next> {
    let mut room = kit.hollow(ui.painter(), on);
    let outputs = list(&r["outputs"]);
    let gives: Vec<String> = outputs
        .iter()
        .map(|o| {
            let key = if yes(&o["by_product"]) { "bag.also" } else { "bag.gives" };
            let name = kit.words.name("item", text_of(&o["item"]));
            kit.words.with(key, &[("n", &kit.words.number(num(&o["amount"]), 0)), ("name", &name)])
        })
        .collect();
    let head = cut_top(&mut room, 50.0);
    let p = ui.painter().clone();
    let first = text_of(&outputs.first().unwrap_or(&Value::Null)["item"]);
    kit.draw_icon(&p, &format!("item.{first}"), Rect::from_min_size(head.min, Vec2::splat(50.0)), Color32::WHITE);
    let seconds = kit.words.with("bag.seconds", &[("n", &kit.words.number(num(&r["seconds"]), 1))]);
    let wide = kit.write(
        &p,
        pos2(head.right(), head.top() + 13.0),
        Align2::RIGHT_CENTER,
        &seconds,
        SMALL,
        SOFT,
        Weight::Regular,
    );
    let clock = Rect::from_center_size(pos2(head.right() - wide - 14.0, head.top() + 13.0), Vec2::splat(19.0));
    kit.draw_icon(&p, "ui.clock", clock, Color32::WHITE);
    let x = head.left() + 62.0;
    let name = kit.words.name("recipe", text_of(&r["recipe"]));
    kit.write_in(&p, pos2(x, head.top()), clock.left() - x - 8.0, &name, BIG, HEAD, Weight::Bold);
    kit.write_in(&p, pos2(x, head.top() + 28.0), head.right() - x, &gives.join(". "), SMALL, SOFT, Weight::Regular);

    let foot = cut_bottom(&mut room, 44.0);
    room.min.y += 8.0;
    let inputs = list(&r["inputs"]);
    let wide = (room.width() / inputs.len().max(1) as f32).min(170.0);
    for (n, i) in inputs.iter().enumerate() {
        let at = room.min + vec2(n as f32 * wide, 0.0);
        let item = text_of(&i["item"]);
        let (have, need) = (num(&i["have"]), num(&i["need"]));
        let picture = Rect::from_min_size(at, Vec2::splat(46.0));
        kit.draw_icon(&p, &format!("item.{item}"), picture, Color32::WHITE);
        let count = kit.words.have_of_need(have, need);
        let colour = if have >= need { TEXT } else { BAD };
        kit.write(&p, at + vec2(52.0, 8.0), Align2::LEFT_TOP, &count, BODY, colour, Weight::Bold);
        let name = kit.words.name("item", item);
        kit.write_in(&p, at + vec2(0.0, 52.0), wide - 8.0, &name, SMALL, SOFT, Weight::Regular);
    }
    let most = num(&r["times"]);
    let all = if most >= 1.0 {
        kit.words.with("bag.make_all", &[("n", &kit.words.number(most, 0))])
    } else {
        kit.say("bag.make_all_none")
    };
    let wide = (foot.width() - 20.0) / 3.0;
    let mut next = None;
    for (i, (words, times)) in
        [(kit.say("bag.make_one"), 1.0), (kit.say("bag.make_five"), 5.0), (all, most.max(1.0))].iter().enumerate()
    {
        let place = Rect::from_min_size(foot.min + vec2(i as f32 * (wide + 10.0), 0.0), vec2(wide, 36.0));
        let kind = if i == 0 { Kind::Main } else { Kind::Plain };
        if kit.button_at(ui, place, words, kind, most >= *times).clicked() {
            let wish = json!({"do": "craft_by_hand", "recipe": r["recipe"], "times": *times as u64});
            next = Some(Next::Wish(wish));
        }
    }
    next
}

/// Gives the fuller side more columns, so that both end up about as high. The columns of the
/// chest, and how many rows are in sight.
fn share_columns(chest: usize, bag: usize, both: usize) -> (usize, usize) {
    let rows = |c: usize| chest.div_ceil(c).max(bag.div_ceil(both - c));
    let best = (FEWEST_COLUMNS..=both - FEWEST_COLUMNS).min_by_key(|c| rows(*c)).unwrap_or(both / 2);
    (best, rows(best).clamp(3, MOST_ROWS))
}

fn slots_of(answer: &Value) -> usize {
    (num(&answer["slots"]) as usize).max(list(&answer["stacks"]).len())
}

fn total(stacks: &[Value], item: &str) -> f64 {
    stacks.iter().filter(|s| s["item"] == item).map(|s| num(&s["amount"])).sum()
}

/// Every item once, in their order.
fn items(stacks: &[Value]) -> Vec<&str> {
    let mut found = vec![];
    for s in stacks {
        let item = text_of(&s["item"]);
        if !found.contains(&item) {
            found.push(item);
        }
    }
    found
}
