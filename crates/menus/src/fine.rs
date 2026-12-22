//! The new look, for now on the build menu and the planner: a clockmaker's instrument. Calm dark
//! plates, hairlines of old brass exactly one screen pixel wide, pointed arches only at the corners
//! of the window, and a dial wherever something fills or runs. Everything is drawn as lines and
//! surfaces, so it is sharp on every screen.

use crate::look::*;
use egui::epaint::{PathShape, Shadow};
use egui::{pos2, vec2, Color32, Painter, Pos2, Rect, Shape, Stroke, StrokeKind, Vec2};
use std::f32::consts::PI;

const GROUND: Color32 = rgb(0x171513);
const PLATE: Color32 = rgb(0x211E1B);
const NEAR: Color32 = rgb(0x2B2723);
const HOT: Color32 = rgb(0x322619);
const DEEP: Color32 = rgb(0x100F0D);
/// Old brass: every line that isn't lit.
pub const BRASS: Color32 = rgb(0xB59666);
const WAX: Color32 = rgb(0x7E2A1B);
const ROUND: f32 = 2.0;

/// One pixel of the screen, in points.
pub fn hair(p: &Painter) -> f32 {
    1.0 / p.ctx().pixels_per_point()
}

fn line(p: &Painter, strength: f32) -> Stroke {
    Stroke::new(hair(p), BRASS.gamma_multiply(strength))
}

/// On whole pixels, or a hairline would be smeared over two.
fn snap(p: &Painter, on: Rect) -> Rect {
    let px = hair(p);
    let to = |v: f32| (v / px).round() * px;
    Rect::from_min_max(pos2(to(on.left()), to(on.top())), pos2(to(on.right()), to(on.bottom())))
}

/// How far a painted piece reaches beyond what is seen: these are drawn without that rim.
fn rim(name: &str) -> f32 {
    match name {
        "card_hot" => 5.5,
        "slot_hot" => 4.0,
        "sunk" | "slot" | "slot_bad" | "track" => 0.0,
        _ => 3.0,
    }
}

/// The pieces of the painted look by their names, drawn anew. False: this one stays painted.
pub fn plate(p: &Painter, name: &str, on: Rect) -> bool {
    let on = snap(p, on.shrink(rim(name)));
    let (fill, edge) = match name {
        "card" | "button" => (PLATE, line(p, 0.42)),
        "card_over" | "button_over" => (NEAR, line(p, 0.95)),
        "card_off" | "button_off" => (GROUND, line(p, 0.22)),
        "card_hot" | "slot_hot" | "button_down" => (HOT, Stroke::new(hair(p), GOLD)),
        "sunk" | "track" => (DEEP, line(p, 0.32)),
        "slot" => (DEEP, line(p, 0.5)),
        "slot_bad" => (WAX, Stroke::new(hair(p), BAD)),
        "button_gold" => (rgb(0xC9924A), Stroke::new(hair(p), rgb(0xEBC386))),
        "button_gold_over" => (rgb(0xDDA558), Stroke::new(hair(p), rgb(0xFFE0AE))),
        _ => return false,
    };
    p.rect(on, ROUND, fill, edge, StrokeKind::Inside);
    if matches!(name, "card_hot" | "slot_hot") {
        // Lit like the hand of a clock: a fine bar at the foot.
        let foot = Rect::from_min_max(pos2(on.left(), on.bottom() - 2.0), on.max);
        p.rect_filled(foot, 0.0, GOLD);
    }
    true
}

/// The window: one plate, two hairlines, and a pointed arch in every corner.
pub fn window(p: &Painter, on: Rect) {
    let on = snap(p, on);
    let shadow = Shadow { offset: [0, 10], blur: 40, spread: 2, color: Color32::from_black_alpha(190) };
    p.add(shadow.as_shape(on, ROUND));
    p.rect(on, ROUND, GROUND, line(p, 0.9), StrokeKind::Inside);
    let inner = snap(p, on.shrink(6.0));
    let long = 40.0;
    let edge = line(p, 0.5);
    // The inner line is open at the corners, where the arches stand.
    for y in [inner.top(), inner.bottom()] {
        p.line_segment([pos2(inner.left() + long, y), pos2(inner.right() - long, y)], edge);
    }
    for x in [inner.left(), inner.right()] {
        p.line_segment([pos2(x, inner.top() + long), pos2(x, inner.bottom() - long)], edge);
    }
    for (corner, x, y) in [
        (inner.left_top(), 1.0, 1.0),
        (inner.right_top(), -1.0, 1.0),
        (inner.left_bottom(), 1.0, -1.0),
        (inner.right_bottom(), -1.0, -1.0),
    ] {
        arch(p, corner, vec2(x, y), long);
    }
}

/// Half a tracery window that leans into the corner: two arcs that meet in a point.
fn arch(p: &Painter, corner: Pos2, way: Vec2, long: f32) {
    let to = |x: f32, y: f32| corner + vec2(x * way.x, y * way.y);
    for (inset, strength) in [(0.0, 0.95), (4.0, 0.45)] {
        // Circles much wider than the corner, so that they meet in a point on the diagonal.
        let r = long * 1.35;
        let half = |turned: bool| {
            let way = (0..=40).map(|i| {
                let a = i as f32 * 0.02;
                (inset + r * (1.0 - a.cos()), long - r * a.sin())
            });
            let points = way.take_while(|(x, y)| x <= y);
            points.map(|(x, y)| if turned { to(y, x) } else { to(x, y) }).collect::<Vec<_>>()
        };
        let mut all = half(false);
        all.extend(half(true).into_iter().rev());
        p.add(Shape::line(all, line(p, strength)));
    }
    p.circle_filled(to(1.0, 1.0), 1.3, BRASS);
}

/// A graduated line, as on a measuring rod: under titles.
pub fn rod(p: &Painter, from: Pos2, wide: f32) {
    let px = hair(p);
    let y = (from.y / px).round() * px + px / 2.0;
    p.line_segment([pos2(from.x, y), pos2(from.x + wide, y)], line(p, 0.6));
    let step = 6.0;
    for i in 0..=(wide / step) as usize {
        let long = if i % 10 == 0 {
            5.0
        } else if i % 5 == 0 {
            3.5
        } else {
            2.0
        };
        let x = ((from.x + i as f32 * step) / px).round() * px + px / 2.0;
        p.line_segment([pos2(x, y), pos2(x, y + long)], line(p, if i % 10 == 0 { 0.8 } else { 0.35 }));
    }
}

/// A gauge from the lower left round to the lower right, with a hand. `part` from 0 to 1.
pub fn dial(p: &Painter, middle: Pos2, radius: f32, part: f32, colour: Color32) {
    let part = part.clamp(0.0, 1.0);
    let (from, all) = (PI * 0.75, PI * 1.5);
    let at = |a: f32, r: f32| middle + vec2(a.cos(), a.sin()) * r;
    let arc = |to: f32, r: f32| -> Vec<Pos2> {
        let n = ((to * 40.0) as usize).max(2);
        (0..=n).map(|i| at(from + all * to * i as f32 / n as f32, r)).collect()
    };
    p.circle(middle, radius, DEEP, line(p, 0.6));
    let track = radius * 0.80;
    p.add(Shape::line(arc(1.0, track), Stroke::new(radius * 0.11, BRASS.gamma_multiply(0.20))));
    if part > 0.005 {
        p.add(Shape::line(arc(part, track), Stroke::new(radius * 0.11, colour)));
    }
    if radius > 13.0 {
        for i in 0..=12 {
            let a = from + all * i as f32 / 12.0;
            let long = if i % 3 == 0 { 0.16 } else { 0.08 };
            p.line_segment([at(a, radius * 0.66), at(a, radius * (0.66 - long))], line(p, 0.7));
        }
    }
    let a = from + all * part;
    let side = vec2(-a.sin(), a.cos()) * radius * 0.055;
    let hand = vec![at(a, radius * 0.62), at(a + PI, radius * 0.16) + side, at(a + PI, radius * 0.16) - side];
    p.add(Shape::Path(PathShape::convex_polygon(hand, TEXT, Stroke::NONE)));
    p.circle_filled(middle, radius * 0.10, BRASS);
}
