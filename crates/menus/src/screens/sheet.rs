//! A plan as a master builder's drawing: raw materials on the left, the product on the right.
//! Drag to move, wheel to zoom.

use crate::kit::*;
use crate::look::*;
use egui::{pos2, vec2, Align2, Color32, Painter, Pos2, Rect, Sense, Shape, Stroke, Ui, Vec2};
use serde_json::Value;

const CARD: Vec2 = vec2(222.0, 76.0);
const APART: Vec2 = vec2(50.0, 18.0);
const CLOSEST: f32 = 1.3;
/// Smaller would make the names unreadable.
const FARTHEST: f32 = 0.5;
/// Large plans start readable, with the product in view.
const START_AT_LEAST: f32 = 0.85;

/// One step of a plan, in the words of the planner.
pub struct Step {
    pub machine: String,
    pub icon: String,
    pub title: String,
    pub line: String,
    pub foot: String,
    /// How many machines are missing, or empty.
    pub tag: String,
    pub bad: bool,
    /// How many steps before the product.
    pub rank: usize,
    /// How busy, 0 to 1.
    pub load: f32,
}

pub struct Sheet {
    at: Vec<Pos2>,
    all: Rect,
    zoom: f32,
    shift: Vec2,
    /// The view still has to be put on the plan.
    fresh: bool,
}

impl Default for Sheet {
    fn default() -> Self {
        Self { at: vec![], all: Rect::NOTHING, zoom: 1.0, shift: Vec2::ZERO, fresh: true }
    }
}

impl Sheet {
    /// `anew` puts the view on the plan; without it the view stays, for small changes.
    pub fn place(&mut self, steps: &[Step], flows: &[Value], anew: bool) {
        self.at = places(steps, flows);
        self.all = self.at.iter().fold(Rect::NOTHING, |r, at| r.union(Rect::from_min_size(*at, CARD)));
        self.fresh |= anew;
    }

    fn fit(&mut self, room: Rect, least: f32) {
        let free = room.size() - Vec2::splat(36.0);
        self.zoom = (free.x / self.all.width()).min(free.y / self.all.height()).clamp(least, 1.0);
        self.shift = room.center() - self.all.center().to_vec2() * self.zoom - Pos2::ZERO;
    }

    fn start(&mut self, room: Rect, steps: &[Step]) {
        self.fresh = false;
        self.fit(room, START_AT_LEAST);
        if self.all.width() * self.zoom > room.width() {
            self.shift.x = room.right() - 20.0 - self.all.right() * self.zoom;
            if let Some(n) = steps.iter().position(|s| s.rank == 0) {
                self.shift.y = room.center().y - (self.at[n].y + CARD.y / 2.0) * self.zoom;
            }
        }
    }

    fn to(&self, at: Pos2) -> Pos2 {
        (at.to_vec2() * self.zoom + self.shift).to_pos2()
    }

    /// Some of the drawing always stays in view.
    fn hold(&mut self, room: Rect) {
        let (from, to) = (self.to(self.all.min), self.to(self.all.max));
        self.shift.x += (room.left() + 90.0 - to.x).max(0.0) - (from.x - room.right() + 90.0).max(0.0);
        self.shift.y += (room.top() + 60.0 - to.y).max(0.0) - (from.y - room.bottom() + 60.0).max(0.0);
    }

    /// Draws the plan. Says when another step is chosen, or none.
    pub fn show(
        &mut self,
        ui: &mut Ui,
        kit: &Kit,
        room: Rect,
        steps: &[Step],
        flows: &[Value],
        chosen: Option<usize>,
        fit: bool,
    ) -> Option<Option<usize>> {
        if self.at.len() != steps.len() || steps.is_empty() {
            return None;
        }
        if self.fresh {
            self.start(room, steps);
        }
        if fit {
            self.fit(room, FARTHEST);
        }
        let r = ui.interact(room, ui.scope_id().with("sheet"), Sense::click_and_drag());
        if r.dragged() {
            self.shift += r.drag_delta();
        }
        if let Some(at) = r.hover_pos() {
            let (turned, pinched) = ui.input(|i| (i.smooth_scroll_delta().y, i.zoom_delta()));
            let zoom = (self.zoom * (turned / 420.0).exp() * pinched).clamp(FARTHEST, CLOSEST);
            self.shift = at.to_vec2() - (at.to_vec2() - self.shift) * zoom / self.zoom;
            self.zoom = zoom;
        }
        self.hold(room);

        kit.look.plate(ui.painter(), "sunk", room);
        let p = ui.painter().with_clip_rect(room.shrink(3.0));
        self.grid(&p, room);
        let boxes: Vec<Rect> = self.at.iter().map(|at| Rect::from_min_size(self.to(*at), CARD * self.zoom)).collect();
        let over = r.hover_pos().and_then(|at| boxes.iter().position(|b| b.contains(at)));
        let focus = over.or(chosen);
        // What belongs to the step in question lies on top.
        for lit in [false, true] {
            for flow in flows {
                for b in list(&flow["to"]) {
                    for a in list(&flow["from"]) {
                        let (from, to) = (num(&a["step"]) as usize, num(&b["step"]) as usize);
                        let on = focus.is_some_and(|f| from == f || to == f);
                        if on == lit && from < boxes.len() && to < boxes.len() {
                            let tag = (on && from == main_maker(flow)).then(|| num(&b["per_min"]));
                            self.link(kit, &p, [boxes[from], boxes[to]], flow, on, focus.is_some() && !on, tag);
                        }
                    }
                }
            }
        }
        for (i, step) in steps.iter().enumerate() {
            if boxes[i].intersects(room) {
                self.step(kit, &p, boxes[i], step, chosen == Some(i), over == Some(i));
                let part = ui.interact(boxes[i].intersect(room), ui.scope_id().with(("step", i)), Sense::hover());
                kit.speak(&part, &step.title, true);
            }
        }
        r.clicked().then_some(over)
    }

    /// Fine lines of drawing paper, which move with the plan.
    fn grid(&self, p: &Painter, room: Rect) {
        let step = 38.0 * self.zoom;
        let line = Stroke::new(1.0, SOFT.gamma_multiply(0.045));
        let mut x = room.left() + (self.shift.x - room.left()).rem_euclid(step);
        while x < room.right() {
            p.vline(x, room.y_range(), line);
            x += step;
        }
        let mut y = room.top() + (self.shift.y - room.top()).rem_euclid(step);
        while y < room.bottom() {
            p.hline(room.x_range(), y, line);
            y += step;
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn link(&self, kit: &Kit, p: &Painter, ends: [Rect; 2], flow: &Value, on: bool, dim: bool, tag: Option<f64>) {
        let z = self.zoom;
        let item = text_of(&flow["item"]);
        let (a, b) = (ends[0].right_center() + vec2(2.0 * z, 0.0), ends[1].left_center() - vec2(4.0 * z, 0.0));
        let points = way(a, b, z);
        let solid = kit.words.solid(item);
        let colour = if on {
            GOLD
        } else if solid {
            HEAD
        } else {
            CALM
        };
        let colour = colour.gamma_multiply(if dim {
            0.16
        } else if on {
            1.0
        } else {
            0.62
        });
        // A belt is two fine lines; water and other liquids run in one full pipe.
        let wide = (num(&flow["lanes"]).clamp(1.0, 5.0) as f32 + 3.0) * z;
        if solid {
            p.add(Shape::line(points.clone(), Stroke::new(wide, colour)));
            p.add(Shape::line(points.clone(), Stroke::new((wide - 2.2 * z.max(0.8)).max(0.5), COAL)));
        } else {
            p.add(Shape::line(points.clone(), Stroke::new(3.2 * z, colour)));
        }
        let tip = b + vec2(3.0 * z, 0.0);
        let back = tip - vec2(10.0 * z, 0.0);
        p.add(Shape::convex_polygon(
            vec![tip, back - vec2(0.0, 5.0 * z), back + vec2(0.0, 5.0 * z)],
            colour,
            Stroke::NONE,
        ));
        if let Some(per_min) = tag {
            let lanes = num(&flow["lanes"]);
            let words = if lanes > 1.0 {
                let belt = kit.words.name("transport", text_of(&flow["carrier"]));
                kit.words.with("planner.belts", &[("n", &kit.words.number(lanes, 1)), ("belt", &belt)])
            } else {
                kit.words.per_min(item, per_min)
            };
            let galley = p.layout_no_wrap(words, Weight::Bold.font((SMALL * z).max(13.0)), TEXT);
            let on = Rect::from_center_size(points[points.len() / 2], galley.size() + vec2(12.0, 3.0));
            p.rect(on, 3.0, COAL, Stroke::new(1.0, GOLD.gamma_multiply(0.7)), egui::StrokeKind::Inside);
            p.galley(on.min + vec2(6.0, 2.5), galley, TEXT);
        }
    }

    fn step(&self, kit: &Kit, p: &Painter, on: Rect, s: &Step, chosen: bool, near: bool) {
        let z = self.zoom;
        let plate = if chosen {
            "card_hot"
        } else if near {
            "card_over"
        } else {
            "card"
        };
        kit.look.plate(p, plate, on.expand(if chosen { 5.5 } else { 3.0 }));
        if s.bad {
            p.rect_stroke(on, 5.0, Stroke::new(1.5, BAD), egui::StrokeKind::Inside);
        }
        let house = Rect::from_center_size(on.left_center() + vec2(35.0, -1.0) * z, Vec2::splat(54.0 * z));
        kit.draw_icon(p, &format!("machine.{}", s.machine), house, Color32::WHITE);
        if s.icon != format!("machine.{}", s.machine) {
            // What it makes lies in front of the building.
            let small = Rect::from_center_size(house.max - Vec2::splat(9.0 * z), Vec2::splat(28.0 * z));
            kit.draw_icon(p, &s.icon, small, Color32::WHITE);
        }
        let x = on.left() + 68.0 * z;
        let wide = on.right() - x - 8.0 * z;
        let line = |y: f32, words: &str, size: f32, colour: Color32, weight: Weight| {
            kit.write_in(p, pos2(x, on.top() + y * z), wide, words, size * z, colour, weight);
        };
        line(6.0, &s.title, BODY, TEXT, Weight::Bold);
        line(26.0, &s.line, SMALL, if s.bad { BAD } else { HEAD }, Weight::Medium);
        line(44.0, &s.foot, SMALL - 1.0, SOFT, Weight::Regular);
        let bar = Rect::from_min_size(pos2(x, on.bottom() - 11.0 * z), vec2(wide, 3.0 * z));
        p.rect_filled(bar, 1.5, Color32::from_black_alpha(150));
        let done = Rect::from_min_size(bar.min, vec2(wide * s.load.clamp(0.0, 1.0), bar.height()));
        p.rect_filled(done, 1.5, if s.bad { BAD } else { GOOD });
        if !s.tag.is_empty() {
            let at = on.left_top() + vec2(4.0, 6.0) * z;
            p.circle(at, 17.0 * z, rgb(0x7E2A1B), Stroke::new(1.5, BAD));
            kit.write(p, at, Align2::CENTER_CENTER, &s.tag, BODY * z, TEXT, Weight::Bold);
        }
    }
}

/// The maker that gives most of a flow: only its line carries the number.
fn main_maker(flow: &Value) -> usize {
    let best = list(&flow["from"]).iter().max_by(|a, b| num(&a["per_min"]).total_cmp(&num(&b["per_min"])));
    best.map_or(0, |a| num(&a["step"]) as usize)
}

/// A smooth way from one card to the next; back to an earlier step it goes under the cards.
fn way(a: Pos2, b: Pos2, z: f32) -> Vec<Pos2> {
    let curve = |from: Pos2, to: Pos2, out: f32, into: f32| {
        let c = [from, from + vec2(out, 0.0), to - vec2(into, 0.0), to];
        (0..=24).map(move |i| {
            let t = i as f32 / 24.0;
            let u = 1.0 - t;
            let w = [u * u * u, 3.0 * u * u * t, 3.0 * u * t * t, t * t * t];
            (0..4).fold(Pos2::ZERO, |sum, k| sum + c[k].to_vec2() * w[k])
        })
    };
    if b.x > a.x {
        let bend = ((b.x - a.x) * 0.5).max(20.0 * z);
        return curve(a, b, bend, bend).collect();
    }
    let low = a.y.max(b.y) + CARD.y * 0.8 * z;
    let out = 24.0 * z;
    let (c, d) = (pos2(a.x, low), pos2(b.x, low));
    curve(a, c, out, -out).chain(curve(c, d, -out, -out)).chain(curve(d, b, -out, out)).collect()
}

/// Columns by rank. Inside a column each card moves towards the middle of its neighbours.
fn places(steps: &[Step], flows: &[Value]) -> Vec<Pos2> {
    let last = steps.iter().map(|s| s.rank).max().unwrap_or(0);
    let mut columns: Vec<Vec<usize>> = vec![vec![]; last + 1];
    for (i, s) in steps.iter().enumerate() {
        columns[s.rank].push(i);
    }
    let mut near: Vec<Vec<usize>> = vec![vec![]; steps.len()];
    for flow in flows {
        for a in list(&flow["from"]) {
            for b in list(&flow["to"]) {
                let (a, b) = (num(&a["step"]) as usize, num(&b["step"]) as usize);
                if a < steps.len() && b < steps.len() {
                    near[a].push(b);
                    near[b].push(a);
                }
            }
        }
    }
    let mut y = vec![0.0; steps.len()];
    let stack = |column: &[usize], y: &mut [f32]| {
        let high = CARD.y + APART.y;
        for (i, n) in column.iter().enumerate() {
            y[*n] = (i as f32 - (column.len() as f32 - 1.0) / 2.0) * high;
        }
    };
    columns.iter().for_each(|c| stack(c, &mut y));
    for _ in 0..12 {
        for column in &mut columns {
            let pull = |n: usize| match near[n].len() {
                0 => y[n],
                many => near[n].iter().map(|m| y[*m]).sum::<f32>() / many as f32,
            };
            let mut pulled: Vec<(f32, usize)> = column.iter().map(|n| (pull(*n), *n)).collect();
            pulled.sort_by(|a, b| a.0.total_cmp(&b.0));
            *column = pulled.into_iter().map(|(_, n)| n).collect();
            stack(column, &mut y);
        }
    }
    steps.iter().zip(y).map(|(s, y)| pos2((last - s.rank) as f32 * (CARD.x + APART.x), y)).collect()
}
