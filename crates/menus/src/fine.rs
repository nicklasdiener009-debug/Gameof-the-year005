//! The new look: a clockmaker's instrument. Calm dark plates, hairlines of old brass exactly one
//! screen pixel wide, pointed arches at the corners of the window and around the chosen thing, a
//! graduated rod under headings, and a dial wherever something fills or runs. Amber is what is
//! chosen or runs, red wax what is missing or stands still. Everything is drawn as lines and
//! surfaces, so it is sharp on every screen. The models are the only thing with colour and light.

use crate::look::*;
use egui::epaint::{PathShape, Shadow};
use egui::{pos2, vec2, Color32, Mesh, Painter, Pos2, Rect, Shape, Stroke, StrokeKind, Vec2};
use std::f32::consts::{PI, TAU};

pub const DEEP: Color32 = rgb(0x100F0D);
/// The middle tone of the windows' plates.
pub const PLATE: Color32 = rgb(0x201A14);
/// Old brass: every line that isn't lit.
pub const BRASS: Color32 = rgb(0xB59666);
/// Names, brighter than text.
pub const NAME: Color32 = rgb(0xF6E7C8);
/// The open tab and the chosen half of a switch.
pub const OPEN: Color32 = rgb(0xFFF3DC);
pub const WAX: Color32 = rgb(0xB8321F);
/// The part of a dial that isn't filled.
pub const EMPTY: Color32 = rgb(0x3A3228);
const DARK_BRASS: Color32 = rgb(0x8A6630);

/// One pixel of the screen, in points.
pub fn hair(p: &Painter) -> f32 {
    1.0 / p.ctx().pixels_per_point()
}

pub fn line(p: &Painter, strength: f32) -> Stroke {
    Stroke::new(hair(p), BRASS.gamma_multiply(strength))
}

/// On whole pixels, or a hairline would be smeared over two.
fn snap(p: &Painter, on: Rect) -> Rect {
    let px = hair(p);
    let to = |v: f32| (v / px).round() * px;
    Rect::from_min_max(pos2(to(on.left()), to(on.top())), pos2(to(on.right()), to(on.bottom())))
}

/// The middle of the pixel that lies here.
fn mid(p: &Painter, v: f32) -> f32 {
    let px = hair(p);
    (v / px).round() * px + px / 2.0
}

/// Light that fades to nothing at the rim of an ellipse.
pub fn glow(p: &Painter, middle: Pos2, radius: Vec2, colour: Color32) {
    let mut mesh = Mesh::default();
    mesh.colored_vertex(middle, colour);
    for ring in 1..=3 {
        let far = ring as f32 / 3.0;
        let faint = colour.gamma_multiply((1.0 - far) * (1.0 - far * 0.5));
        for i in 0..32 {
            mesh.colored_vertex(middle + Vec2::angled(i as f32 / 32.0 * TAU) * radius * far, faint);
        }
    }
    for i in 0..32u32 {
        let next = (i + 1) % 32;
        mesh.add_triangle(0, 1 + i, 1 + next);
        for ring in 0..2 {
            let (a, b) = (1 + ring * 32, 33 + ring * 32);
            mesh.add_triangle(a + i, a + next, b + i);
            mesh.add_triangle(a + next, b + i, b + next);
        }
    }
    p.add(Shape::mesh(mesh));
}

/// How far a painted piece of the old look reaches beyond what is seen: these have no such rim.
fn rim(name: &str) -> f32 {
    match name {
        "card_hot" => 5.5,
        "slot_hot" => 4.0,
        "sunk" | "slot" | "slot_empty" | "slot_bad" | "track" => 0.0,
        _ => 3.0,
    }
}

/// The pieces of the menus by their names.
pub fn plate(p: &Painter, name: &str, on: Rect) {
    let on = snap(p, on.shrink(rim(name)));
    let (top, bottom, edge) = match name {
        "card" => (rgb(0x372D23), rgb(0x2B231B), line(p, 0.25)),
        "card_over" => (rgb(0x43372A), rgb(0x352B21), line(p, 0.8)),
        "card_off" => (rgb(0x231E18), rgb(0x1E1914), line(p, 0.15)),
        "button" => (rgb(0x3A2F24), rgb(0x30271E), line(p, 0.35)),
        "button_over" => (rgb(0x4A3C2C), rgb(0x3C3124), line(p, 0.9)),
        "button_off" => (rgb(0x221D17), rgb(0x221D17), line(p, 0.18)),
        "card_hot" => (rgb(0x4A371F), rgb(0x33271A), Stroke::new(1.5, GOLD)),
        "slot_hot" => (rgb(0x4A371F), rgb(0x33271A), Stroke::new(2.0, GOLD)),
        "button_down" => (rgb(0x3A2C18), rgb(0x241C12), line(p, 0.6)),
        "sunk" | "track" => (DEEP, DEEP, line(p, 0.28)),
        "slot" => (rgb(0x3A2F24), rgb(0x2B231B), line(p, 0.38)),
        "slot_empty" => (rgb(0x110D0A), rgb(0x18130F), line(p, 0.14)),
        "slot_bad" => (rgb(0x3B150E), rgb(0x2A100B), Stroke::new(hair(p), BAD)),
        "button_gold" => (rgb(0xF8C065), rgb(0xDA8B28), Stroke::NONE),
        "button_gold_over" => (rgb(0xFFD280), rgb(0xE89C39), Stroke::NONE),
        // On the world itself, which shines through a little.
        "leaf" => (rgb(0x261F18).gamma_multiply(0.92), rgb(0x19140F).gamma_multiply(0.92), line(p, 0.5)),
        "ribbon_bad" => (rgb(0x3B150E), rgb(0x2A100B), Stroke::new(hair(p), BAD)),
        _ => unreachable!("there is no piece {name}"),
    };
    // Where things lie, the top is a pointed arch, as on the guild's gates.
    let way = match name {
        "slot" | "slot_empty" | "slot_hot" | "slot_bad" if on.width() > 30.0 => arch(on),
        "button_gold" | "button_gold_over" => round(on, on.height() / 2.0),
        "track" => round(on, 3.0),
        _ => round(on, (on.height() * 0.3).min(12.0)),
    };
    filled(p, way, on, top, bottom, edge);
}

/// A shape with its colours from the top to the bottom and a smooth rim.
fn filled(p: &Painter, way: Vec<Pos2>, on: Rect, top: Color32, bottom: Color32, edge: Stroke) {
    let at = |y: f32| top.lerp_to_gamma(bottom, ((y - on.top()) / on.height().max(1.0)).clamp(0.0, 1.0));
    let mut mesh = Mesh::default();
    mesh.colored_vertex(on.center(), at(on.center().y));
    for q in &way {
        mesh.colored_vertex(*q, at(q.y));
    }
    let n = way.len() as u32;
    for i in 0..n {
        mesh.add_triangle(0, 1 + i, 1 + (i + 1) % n);
    }
    p.add(Shape::mesh(mesh));
    // The rim also hides the steps of the mesh's own.
    let edge = if edge.is_empty() { Stroke::new(hair(p), top.lerp_to_gamma(bottom, 0.5)) } else { edge };
    p.add(Shape::closed_line(way, edge));
}

/// The points of a quarter circle around `middle`, from the angle `from`.
fn quarter(middle: Pos2, radius: f32, from: f32) -> impl Iterator<Item = Pos2> {
    (0..=6).map(move |i| middle + Vec2::angled(from + TAU / 4.0 * i as f32 / 6.0) * radius)
}

/// A rectangle with round corners, clockwise.
fn round(on: Rect, radius: f32) -> Vec<Pos2> {
    let r = radius.min(on.width() / 2.0).min(on.height() / 2.0);
    let inner = on.shrink(r);
    quarter(inner.left_top(), r, PI)
        .chain(quarter(inner.right_top(), r, 1.5 * PI))
        .chain(quarter(inner.right_bottom(), r, 0.0))
        .chain(quarter(inner.left_bottom(), r, 0.5 * PI))
        .collect()
}

/// A pointed arch over round lower corners, clockwise.
pub fn arch(on: Rect) -> Vec<Pos2> {
    let (w, h) = (on.width(), on.height());
    let r = (h * 0.14).min(12.0);
    let at = |x: f32, y: f32| on.min + vec2(x * w, y * h);
    let bend = |a: Pos2, b: Pos2, c: Pos2, d: Pos2| {
        (0..=8).map(move |i| {
            let t = i as f32 / 8.0;
            let u = 1.0 - t;
            (a.to_vec2() * u * u * u
                + b.to_vec2() * 3.0 * u * u * t
                + c.to_vec2() * 3.0 * u * t * t
                + d.to_vec2() * t * t * t)
                .to_pos2()
        })
    };
    let inner = on.shrink(r);
    bend(at(0.0, 0.26), at(0.0, 0.09), at(0.26, 0.05), at(0.5, 0.0))
        .chain(bend(at(0.5, 0.0), at(0.74, 0.05), at(1.0, 0.09), at(1.0, 0.26)).skip(1))
        .chain(quarter(pos2(on.right() - r, inner.bottom()), r, 0.0))
        .chain(quarter(pos2(on.left() + r, inner.bottom()), r, 0.5 * PI))
        .collect()
}

/// The corners of a toothed wheel between two angles.
fn teeth(middle: Pos2, radius: f32, count: usize, from: f32, part: f32) -> Vec<Pos2> {
    let steps = (count as f32 * 4.0 * part).round() as usize;
    (0..=steps)
        .map(|i| {
            let far = if i % 4 < 2 { radius } else { radius * 0.78 };
            middle + Vec2::angled(from + TAU * i as f32 / (count * 4) as f32) * far
        })
        .collect()
}

fn fan(p: &Painter, middle: Pos2, rim: Vec<Pos2>, colour: Color32) {
    let mut mesh = Mesh::default();
    mesh.colored_vertex(middle, colour);
    for q in &rim {
        mesh.colored_vertex(*q, colour);
    }
    for i in 1..rim.len() as u32 {
        mesh.add_triangle(0, i, i + 1);
    }
    p.add(Shape::mesh(mesh));
    p.add(Shape::line(rim, Stroke::new(hair(p), colour)));
}

/// A dark field under one great arch, for the thing that is looked at.
pub fn hero(p: &Painter, on: Rect) {
    let (w, h) = (on.width(), 70.0);
    let r = 14.0;
    let top = |i: usize| {
        let t = i as f32 / 24.0;
        let lift = (1.0 - (2.0 * t - 1.0).powi(2)).max(0.0).powf(0.4);
        pos2(on.left() + w * t, on.top() + h * (1.0 - lift))
    };
    let inner = on.shrink(r);
    let way: Vec<Pos2> = (0..=24)
        .map(top)
        .chain(quarter(pos2(inner.right(), inner.bottom()), r, 0.0))
        .chain(quarter(pos2(inner.left(), inner.bottom()), r, 0.5 * PI))
        .collect();
    filled(p, way, on, rgb(0x1D1610), rgb(0x130F0B), line(p, 0.35));
    glow(p, pos2(on.center().x, on.top() + 130.0), vec2(w * 0.46, 120.0), rgb(0xFFA046).gamma_multiply(0.16));
}

/// The guild's sign: a gear wheel with a hole in the colour of what lies under it.
pub fn gear(p: &Painter, middle: Pos2, radius: f32, colour: Color32, under: Color32) {
    fan(p, middle, teeth(middle, radius, 10, 0.0, 1.0), colour);
    p.circle_filled(middle, radius * 0.34, under);
}

/// The window: a rounded plate with a brass rim and a quarter of a gear wheel in every corner.
pub fn window(p: &Painter, on: Rect) {
    let on = snap(p, on);
    panel(p, on);
    p.add(Shape::closed_line(round(on.shrink(6.0), 13.0), line(p, 0.18)));
    let inner = on.shrink(5.0);
    for (corner, from) in
        [(inner.left_top(), 0.0), (inner.right_top(), 0.25), (inner.right_bottom(), 0.5), (inner.left_bottom(), 0.75)]
    {
        let from = from * TAU;
        let middle = corner + Vec2::angled(from + TAU / 8.0) * 4.0;
        fan(p, middle, teeth(middle, 21.0, 16, from, 0.25), rgb(0xA9813F));
        let hub: Vec<Pos2> = quarter(middle, 11.0, from).collect();
        fan(p, middle, hub, rgb(0x221B15));
        p.circle_filled(middle + Vec2::angled(from + TAU / 8.0) * 6.0, 2.0, HEAD);
    }
}

/// A smaller plate beside the window, of the same make.
pub fn panel(p: &Painter, on: Rect) {
    let on = snap(p, on);
    let shadow = Shadow { offset: [0, 14], blur: 46, spread: 2, color: Color32::from_black_alpha(160) };
    p.add(shadow.as_shape(on, 18.0));
    let edge = line(p, 0.6);
    filled(p, round(on, 18.0), on, rgb(0x261F18), rgb(0x19140F), edge);
}

/// Points of a circle's arc from one point to another, clockwise on the screen.
fn arc(a: (f32, f32), b: (f32, f32), radius: f32) -> Vec<(f32, f32)> {
    let (dx, dy) = (b.0 - a.0, b.1 - a.1);
    let long = dx.hypot(dy);
    let away = (radius * radius - long * long / 4.0).max(0.0).sqrt();
    let middle = ((a.0 + b.0) / 2.0 - dy / long * away, (a.1 + b.1) / 2.0 + dx / long * away);
    let angle = |q: (f32, f32)| (q.1 - middle.1).atan2(q.0 - middle.0);
    let from = angle(a);
    let turn = (angle(b) - from).rem_euclid(TAU);
    (0..=14)
        .map(|i| from + turn * i as f32 / 14.0)
        .map(|t| (middle.0 + radius * t.cos(), middle.1 + radius * t.sin()))
        .collect()
}

/// A graduated line, as on a measuring rod: a small mark every `step`, every `major`th one long.
pub fn marks(p: &Painter, from: Pos2, wide: f32, step: f32, major: usize) {
    let y = mid(p, from.y);
    p.line_segment([pos2(from.x, y), pos2(from.x + wide, y)], line(p, 0.9));
    for i in 0..=((wide + 0.1) / step) as usize {
        let x = mid(p, from.x + i as f32 * step);
        let long = if i % major == 0 { 6.0 } else { 2.6 };
        p.line_segment([pos2(x, y), pos2(x, y + long)], line(p, 0.6));
    }
}

/// The rod under titles and headings.
pub fn rod(p: &Painter, from: Pos2, wide: f32) {
    // One hairline with a small mark at each end: the measuring rod at its quietest.
    let y = mid(p, from.y);
    p.line_segment([pos2(from.x, y), pos2(from.x + wide, y)], line(p, 0.45));
    for x in [from.x, from.x + wide] {
        let x = mid(p, x);
        p.line_segment([pos2(x, y), pos2(x, y + 4.0)], line(p, 0.45));
    }
}

/// The amber slider on the rod, under the open tab.
pub fn slider(p: &Painter, y: f32, from: f32, to: f32) {
    p.rect_filled(Rect::from_min_max(pos2(from, y - 1.0), pos2(to, y + 1.5)), 0.0, GOLD);
    let x = (from + to) / 2.0;
    let half = arc((-6.0, 0.0), (0.0, -8.5), 12.0);
    let mut all: Vec<Pos2> = half.iter().map(|(a, b)| pos2(x + a, y - 1.0 + b)).collect();
    all.extend(half.iter().rev().map(|(a, b)| pos2(x - a, y - 1.0 + b)));
    // A fan from the foot: with its point it isn't convex enough for one polygon.
    let mut mesh = Mesh::default();
    mesh.colored_vertex(pos2(x, y - 1.0), GOLD);
    all.iter().for_each(|q| mesh.colored_vertex(*q, GOLD));
    (1..all.len() as u32).for_each(|i| mesh.add_triangle(0, i, i + 1));
    p.add(Shape::mesh(mesh));
}

/// The niche for the chosen thing: a pointed arch on a measuring rod with a long mark every metre
/// of the thing's real width. Returns where its picture stands.
pub fn niche(p: &Painter, room: Rect, metres: f32) -> Rect {
    let (x, foot) = (room.center().x, room.bottom() - 7.0);
    // An arch this wide rises by 0.78 of that, and needs a little wall below.
    let wide = 206.0f32.min(room.width()).min((foot - room.top() - 12.0) / 0.78);
    let outline = |inset: f32| -> Vec<Pos2> {
        let w = wide - 2.0 * inset;
        let radius = w * 0.86;
        let rise = (radius * radius - (radius - w / 2.0) * (radius - w / 2.0)).sqrt();
        let top = room.top() + inset * 1.15;
        let half = arc((-w / 2.0, top + rise), (0.0, top), radius);
        let mut all = vec![pos2(x - w / 2.0, foot)];
        all.extend(half.iter().map(|(a, y)| pos2(x + a, *y)));
        all.extend(half.iter().rev().skip(1).map(|(a, y)| pos2(x - a, *y)));
        all.push(pos2(x + w / 2.0, foot));
        all
    };
    let edge = outline(0.0);
    // Lit from the middle, where the thing stands.
    let light = pos2(x, foot - (foot - room.top()) * 0.40);
    let mut mesh = Mesh::default();
    mesh.colored_vertex(light, rgb(0x66533A));
    for part in [0.55, 1.0] {
        let colour = if part < 1.0 { rgb(0x352B1E) } else { rgb(0x1A1612) };
        edge.iter().for_each(|q| mesh.colored_vertex(light.lerp(*q, part), colour));
    }
    let n = edge.len() as u32;
    for i in 0..n {
        let next = (i + 1) % n;
        mesh.add_triangle(0, 1 + i, 1 + next);
        mesh.add_triangle(1 + i, 1 + next, 1 + n + i);
        mesh.add_triangle(1 + next, 1 + n + i, 1 + n + next);
    }
    p.add(Shape::mesh(mesh));
    p.add(Shape::line(edge, Stroke::new(1.0, BRASS)));
    p.add(Shape::line(outline(5.0), line(p, 0.6)));
    if metres > 0.0 {
        // Small things in half metres, great ones in whole metres only.
        let halves = if metres <= 16.0 { 2 } else { 1 };
        marks(p, pos2(x - wide / 2.0, foot), wide, wide / (metres * halves as f32), halves);
    }
    let size = 142.0f32.min(wide * 0.69);
    Rect::from_min_size(pos2(x - size / 2.0, foot - 5.0 - size), Vec2::splat(size))
}

/// The seal of what is missing or stands still: red wax with a cross.
pub fn seal(p: &Painter, middle: Pos2, size: f32) {
    let r = size / 2.0;
    let rim = (0..24).map(|i| {
        let a = i as f32 / 24.0 * TAU;
        middle + Vec2::angled(a) * r * (0.93 + 0.055 * (a * 5.0).sin() + 0.03 * (a * 3.0 + 1.0).cos())
    });
    p.add(Shape::Path(PathShape::convex_polygon(rim.collect(), WAX, Stroke::NONE)));
    let stroke = Stroke::new(size * 0.107, rgb(0xFFE3D6));
    for way in [vec2(1.0, 1.0), vec2(1.0, -1.0)] {
        p.line_segment([middle - way * r * 0.34, middle + way * r * 0.34], stroke);
    }
}

/// The amber sign that something is there or chosen.
pub fn tick(p: &Painter, middle: Pos2, size: f32) {
    let at = |x: f32, y: f32| middle + vec2(x - 7.0, y - 7.0) * size / 14.0;
    let way = vec![at(2.0, 7.5), at(5.2, 10.8), at(12.0, 3.2)];
    p.add(Shape::line(way, Stroke::new(size / 7.0, GOLD)));
}

pub fn lens(p: &Painter, middle: Pos2) {
    let stroke = Stroke::new(1.3, rgb(0xCDB283));
    p.circle_stroke(middle - vec2(2.0, 2.0), 5.0, stroke);
    p.line_segment([middle + vec2(1.7, 1.7), middle + vec2(6.7, 6.7)], stroke);
}

/// A ring that fills clockwise from the top, with 60 marks around it as on a clock. `radius` is
/// that of the ring, `thick` how thick it is.
pub fn dial(p: &Painter, middle: Pos2, radius: f32, thick: f32, part: f32, colour: Color32) {
    let z = thick / 4.0;
    p.circle(middle, radius + 4.0 * z, rgb(0x1D1A16), line(p, 0.8));
    p.circle_stroke(middle, radius, Stroke::new(thick, EMPTY));
    let at = |a: f32, r: f32| middle + vec2(a.sin(), -a.cos()) * r;
    let part = part.clamp(0.0, 1.0);
    if part >= 0.999 {
        p.circle_stroke(middle, radius, Stroke::new(thick, colour));
    } else if part > 0.002 {
        let n = (part * 64.0).ceil().max(2.0) as usize;
        let way = (0..=n).map(|i| at(part * TAU * i as f32 / n as f32, radius)).collect();
        p.add(Shape::line(way, Stroke::new(thick, colour)));
    }
    for i in 0..60 {
        let a = i as f32 / 60.0 * TAU;
        let long = if i % 5 == 0 { 9.0 } else { 6.0 };
        p.line_segment([at(a, radius + 4.0 * z), at(a, radius + long * z)], line(p, 0.75));
    }
}

/// A half dial with a hand: amber up to `now`, dark brass up to `peak`, with a light mark there.
/// All three are parts of the scale.
pub fn gauge(p: &Painter, middle: Pos2, radius: f32, now: f32, peak: f32) {
    let angle = |v: f32| PI * 1.24 * (v.clamp(0.0, 1.0) - 0.5);
    let at = |v: f32, r: f32| middle + vec2(angle(v).sin(), -angle(v).cos()) * r;
    for (to, colour) in [(1.0, EMPTY), (peak, DARK_BRASS), (now, GOLD)] {
        if to > 0.004 {
            let way = (0..=40).map(|i| at(to * i as f32 / 40.0, radius)).collect();
            p.add(Shape::line(way, Stroke::new(4.0, colour)));
        }
    }
    for i in 0..=30 {
        let v = i as f32 / 30.0;
        let long = if i % 5 == 0 { 9.0 } else { 6.0 };
        p.line_segment([at(v, radius + 4.0), at(v, radius + long)], line(p, 0.8));
    }
    p.line_segment([middle, at(now, radius - 7.0)], Stroke::new(1.5, TEXT));
    p.circle_filled(middle, 3.5, BRASS);
    p.line_segment([at(peak, radius - 3.0), at(peak, radius + 10.0)], Stroke::new(1.5, TEXT));
}

/// A straight scale with a pointer for something the player sets: amber up to the pointer, and red
/// where it lies beyond `usual`.
pub fn lever(p: &Painter, rail: Rect, part: f32, usual: f32, near: bool) {
    let y = rail.center().y;
    let x_of = |part: f32| rail.left() + rail.width() * part.clamp(0.0, 1.0);
    let x = x_of(part);
    for (from, to, colour) in [(0.0, 1.0, EMPTY), (0.0, part.min(usual), GOLD), (usual, part, BAD)] {
        if to > from {
            let on = Rect::from_min_max(pos2(x_of(from), y - 1.5), pos2(x_of(to), y + 1.5));
            p.rect_filled(on, 0.0, colour);
        }
    }
    let colour = if near { OPEN } else { rgb(0xE6C98F) };
    let body = [vec2(-5.0, -10.0), vec2(5.0, -10.0), vec2(5.0, 4.0), vec2(0.0, 10.0), vec2(-5.0, 4.0)];
    let body: Vec<Pos2> = body.iter().map(|v| pos2(x, y) + *v).collect();
    p.add(Shape::Path(PathShape::convex_polygon(body, colour, Stroke::new(1.0, DEEP))));
    p.line_segment([pos2(x, y - 7.0), pos2(x, y + 5.0)], Stroke::new(1.0, rgb(0x5A4526)));
}

/// Faint dots that move with what lies on them.
pub fn dots(p: &Painter, room: Rect, shift: Vec2, step: f32) {
    let mut mesh = Mesh::default();
    let size = Vec2::splat(hair(p).max(0.8));
    let first = |from: f32, shift: f32| from + (shift - from).rem_euclid(step);
    let mut y = first(room.top(), shift.y);
    while y < room.bottom() {
        let mut x = first(room.left(), shift.x);
        while x < room.right() {
            mesh.add_colored_rect(Rect::from_center_size(pos2(x, y), size), BRASS.gamma_multiply(0.3));
            x += step;
        }
        y += step;
    }
    p.add(Shape::mesh(mesh));
}

/// The same way with round corners.
pub fn rounded(way: &[Pos2], radius: f32) -> Vec<Pos2> {
    let mut out = vec![way[0]];
    for w in way.windows(3) {
        let (a, b, c) = (w[0], w[1], w[2]);
        let near = |to: Pos2| {
            let long = b.distance(to);
            b + (to - b) * (radius.min(long / 2.0) / long.max(0.001))
        };
        let (from, to) = (near(a), near(c));
        out.extend((0..=6).map(|i| {
            let t = i as f32 / 6.0;
            from.lerp(b, t).lerp(b.lerp(to, t), t)
        }));
    }
    out.push(way[way.len() - 1]);
    out
}

/// Short light strokes along a way, `shift` further on.
pub fn stitches(p: &Painter, way: &[Pos2], every: f32, long: f32, thick: f32, shift: f32, colour: Color32) {
    let mut mesh = Mesh::default();
    let mut next = shift.rem_euclid(every);
    let mut gone = 0.0;
    for w in way.windows(2) {
        let far = w[0].distance(w[1]);
        let along = (w[1] - w[0]) / far.max(0.001);
        let side = vec2(-along.y, along.x) * thick / 2.0;
        while next < gone + far {
            let a = w[0] + along * (next - gone);
            let b = a + along * long;
            let n = mesh.vertices.len() as u32;
            [a + side, a - side, b + side, b - side].iter().for_each(|q| mesh.colored_vertex(*q, colour));
            mesh.add_triangle(n, n + 1, n + 2);
            mesh.add_triangle(n + 1, n + 2, n + 3);
            next += every;
        }
        gone += far;
    }
    p.add(Shape::mesh(mesh));
}

/// The signs of the menus by their names. False: there is none.
pub fn sign(p: &Painter, name: &str, on: Rect, tint: Color32) -> bool {
    let (middle, size) = (on.center(), on.width());
    let seen = f32::from(tint.a()) / 255.0;
    let at = |x: f32, y: f32| middle + vec2(x, y) * size;
    let brass = HEAD.gamma_multiply(seen);
    let stroke = Stroke::new((size * 0.075).max(1.3), brass);
    let way = |points: &[(f32, f32)], stroke: Stroke| {
        p.add(Shape::line(points.iter().map(|(x, y)| at(*x, *y)).collect(), stroke));
    };
    match name {
        "tick" => tick(p, middle, size * 0.9),
        "cross" => seal(p, middle, size * 0.95),
        "warning" => {
            let red = Stroke::new(stroke.width, BAD.gamma_multiply(seen));
            let around = [at(0.0, -0.42), at(0.46, 0.38), at(-0.46, 0.38)];
            p.add(Shape::closed_line(around.to_vec(), red));
            way(&[(0.0, -0.13), (0.0, 0.12)], red);
            p.circle_filled(at(0.0, 0.25), red.width * 0.65, red.color);
        }
        "clock" => {
            p.circle_stroke(middle, size * 0.42, stroke);
            way(&[(0.0, -0.27), (0.0, 0.0), (0.18, 0.12)], stroke);
        }
        "power" => {
            // A cog on its shaft.
            let teeth = (0..32).map(|i| {
                let far = if (i / 2) % 2 == 0 { 0.46 } else { 0.35 };
                middle + Vec2::angled((i as f32 - 0.5) / 32.0 * TAU) * size * far
            });
            p.add(Shape::closed_line(teeth.collect(), stroke));
            p.circle_stroke(middle, size * 0.13, stroke);
        }
        "lock" => {
            p.rect_stroke(Rect::from_min_max(at(-0.3, -0.04), at(0.3, 0.42)), 0.0, stroke, StrokeKind::Middle);
            let bow = arc((-0.19, -0.2), (0.19, -0.2), 0.19);
            let mut all = vec![(-0.19, -0.04)];
            all.extend(bow);
            all.push((0.19, -0.04));
            way(&all, stroke);
            way(&[(0.0, 0.12), (0.0, 0.26)], stroke);
        }
        "plus" => {
            let amber = Stroke::new(stroke.width, GOLD.gamma_multiply(seen));
            way(&[(-0.34, 0.0), (0.34, 0.0)], amber);
            way(&[(0.0, -0.34), (0.0, 0.34)], amber);
        }
        "minus" => way(&[(-0.34, 0.0), (0.34, 0.0)], stroke),
        "belt" => {
            for x in [-0.27, 0.27] {
                p.circle_stroke(at(x, 0.0), size * 0.17, stroke);
                p.circle_filled(at(x, 0.0), stroke.width * 0.7, brass);
            }
            way(&[(-0.27, -0.17), (0.27, -0.17)], stroke);
            way(&[(-0.27, 0.17), (0.27, 0.17)], stroke);
        }
        "hammer" => {
            way(&[(-0.32, 0.4), (0.1, -0.14)], Stroke::new(stroke.width * 1.3, brass));
            let head = [at(-0.12, -0.32), at(0.02, -0.44), at(0.38, -0.12), at(0.27, 0.02)];
            p.add(Shape::closed_line(head.to_vec(), stroke));
        }
        "bag" => {
            let side = [(-0.13, -0.2), (-0.36, 0.1), (-0.34, 0.38), (0.34, 0.38), (0.36, 0.1), (0.13, -0.2)];
            p.add(Shape::closed_line(side.map(|(x, y)| at(x, y)).to_vec(), stroke));
            way(&[(-0.17, -0.4), (-0.13, -0.2), (0.13, -0.2), (0.17, -0.4)], stroke);
        }
        "player" => {
            p.circle_stroke(at(0.0, -0.22), size * 0.18, stroke);
            way(&[(-0.34, 0.42), (-0.3, 0.2), (-0.16, 0.08), (0.16, 0.08), (0.3, 0.2), (0.34, 0.42)], stroke);
            way(&[(-0.34, 0.42), (0.34, 0.42)], stroke);
        }
        "team" => {
            for x in [-0.2, 0.2] {
                p.circle_stroke(at(x, -0.2), size * 0.14, stroke);
                way(&[(x - 0.24, 0.34), (x - 0.2, 0.12), (x, 0.04), (x + 0.2, 0.12), (x + 0.24, 0.34)], stroke);
            }
        }
        "planner" => {
            // A pair of compasses over the line it draws.
            p.circle_stroke(at(0.0, -0.34), size * 0.08, stroke);
            way(&[(-0.04, -0.27), (-0.28, 0.3)], stroke);
            way(&[(0.04, -0.27), (0.28, 0.3)], stroke);
            way(&[(-0.17, 0.04), (0.17, 0.04)], stroke);
            way(&[(-0.42, 0.42), (0.42, 0.42)], stroke);
        }
        "scroll" => {
            p.rect_stroke(Rect::from_min_max(at(-0.28, -0.42), at(0.28, 0.42)), 0.0, stroke, StrokeKind::Middle);
            p.rect_stroke(Rect::from_min_max(at(-0.14, -0.24), at(0.14, 0.0)), 0.0, stroke, StrokeKind::Middle);
            way(&[(-0.14, 0.14), (0.14, 0.14)], stroke);
            way(&[(-0.14, 0.27), (0.04, 0.27)], stroke);
        }
        "map" => {
            let sheet = [(-0.44, -0.28), (-0.15, -0.38), (0.15, -0.28), (0.44, -0.38)];
            let foot = sheet.map(|(x, y)| (x, y + 0.66));
            let around: Vec<Pos2> = sheet.iter().chain(foot.iter().rev()).map(|(x, y)| at(*x, *y)).collect();
            p.add(Shape::closed_line(around, stroke));
            way(&[sheet[1], foot[1]], stroke);
            way(&[sheet[2], foot[2]], stroke);
        }
        "path" => {
            // Three steps up to a pennant.
            way(&[(-0.44, 0.4), (-0.18, 0.4), (-0.18, 0.2), (0.06, 0.2), (0.06, 0.0), (0.4, 0.0)], stroke);
            way(&[(0.24, 0.0), (0.24, -0.42), (0.44, -0.31), (0.24, -0.2)], stroke);
        }
        "raid" => {
            // Two crossed blades.
            for side in [-1.0, 1.0] {
                way(&[(-0.38 * side, -0.42), (0.26 * side, 0.26)], stroke);
                way(&[(0.1 * side, 0.32), (0.34 * side, 0.1)], stroke);
                way(&[(0.26 * side, 0.26), (0.4 * side, 0.4)], Stroke::new(stroke.width * 1.6, brass));
            }
        }
        "book" => {
            for side in [-1.0, 1.0] {
                let leaf = [(0.0, -0.28), (0.18 * side, -0.38), (0.44 * side, -0.34)];
                way(&[leaf[0], leaf[1], leaf[2], (0.44 * side, 0.3), (0.18 * side, 0.26), (0.0, 0.38)], stroke);
            }
            way(&[(0.0, -0.28), (0.0, 0.38)], stroke);
        }
        "bleed" => {
            let mut drop = vec![at(0.0, -0.44)];
            drop.extend((0..=16).map(|i| {
                let a = (0.12 + 0.76 * i as f32 / 16.0) * TAU;
                at(0.0, 0.13) + vec2(a.sin(), -a.cos()) * size * 0.29
            }));
            let edge = Stroke::new(stroke.width * 0.7, BAD.gamma_multiply(seen));
            p.add(PathShape { points: drop, closed: true, fill: WAX.gamma_multiply(seen), stroke: edge.into() });
        }
        "break" => {
            let red = Stroke::new(stroke.width * 1.5, BAD.gamma_multiply(seen));
            way(&[(-0.4, 0.34), (-0.1, 0.12), (-0.14, -0.02)], red);
            way(&[(0.12, 0.04), (0.08, -0.1), (0.4, -0.34)], red);
        }
        "pain" => {
            let amber = Stroke::new(stroke.width, GOLD.gamma_multiply(seen));
            for i in 0..8 {
                let a = Vec2::angled(i as f32 / 8.0 * TAU) * size;
                p.line_segment([middle + a * 0.2, middle + a * if i % 2 == 0 { 0.44 } else { 0.32 }], amber);
            }
        }
        "search" => {
            p.circle_stroke(at(-0.1, -0.1), size * 0.27, stroke);
            way(&[(0.1, 0.1), (0.38, 0.38)], stroke);
        }
        _ => return false,
    }
    true
}
