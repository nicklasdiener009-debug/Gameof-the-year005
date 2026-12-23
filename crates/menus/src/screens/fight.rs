//! What a fighter needs to see, quiet and in the middle of the sight: a ring that says from where
//! the own strike comes and what the guard covers, life and breath, where a blow came from, and
//! whether the own strike landed. It is drawn anew with every picture.

use crate::kit::Kit;
use crate::look::*;
use egui::{pos2, vec2, Align2, Color32, Mesh, Painter, Pos2, Rect, Shape, Stroke, Vec2};

/// Seconds that a blow taken is shown, and one of the own.
const TAKEN: f64 = 0.6;
const GIVEN: f64 = 0.2;
/// The same blow told again within this time is the same one: the game's news may be read twice.
const SAME: f64 = 0.05;
/// Radius of the ring around the middle, and of the one that shows where a blow came from.
const RING: f32 = 38.0;
const AROUND: f32 = 104.0;
const BAR: Vec2 = vec2(220.0, 7.0);

/// What the running game tells of the own fight, once a picture. Numbers as in `FfSword` and
/// `FfFights` of the client; all that is shown of them is decided here.
#[derive(Clone, Debug, Default)]
pub struct Fight {
    pub player: u32,
    pub armed: bool,
    pub weapon: u32,
    pub doing: u32,
    /// Seconds since `doing` began, and how long a wind-up takes in all.
    pub since: f32,
    pub length: f32,
    /// Where the strike comes from or the guard is, in degrees: 0 above, 90 right, -90 left.
    pub side: f32,
    /// Life and breath, 1 is full, and the breath the next strike takes.
    pub life: f32,
    pub breath: f32,
    pub strike_breath: f32,
    /// Bow or staff: seconds of holding after which it can be let go, and after which it gives the most.
    pub hold: [f32; 2],
    pub lies: bool,
    pub gets_up_in: f32,
    /// Where the player stands (metres east and north) and looks (degrees clockwise from north).
    pub feet: [f64; 2],
    pub turn: f32,
    /// News since the last step of the game.
    pub blows: Vec<Blow>,
}

/// One `FfBlow`, with where it came from: the feet of the striker, or the place it met.
#[derive(Clone, Copy, Debug, Default)]
pub struct Blow {
    pub what: u32,
    pub by: u32,
    pub who: u32,
    /// 1 is a whole life.
    pub damage: f32,
    /// Metres east and north.
    pub from: [f64; 2],
}

const STRUCK: u32 = 1;
const BLOCKED: u32 = 2;
const PARRIED: u32 = 3;

#[derive(Clone, Copy, PartialEq, Debug)]
enum Kind {
    /// The player was struck, held a blow with the guard, or turned it away.
    Took,
    Held,
    Turned,
    /// The own strike landed, or was turned away.
    Hit,
    Spoiled,
}

#[derive(Clone, Copy, Debug)]
struct Mark {
    kind: Kind,
    other: u32,
    /// Compass direction of where it came from, so that it stays there when the player turns.
    bearing: f32,
    damage: f32,
    born: f64,
}

impl Mark {
    fn left(&self, now: f64) -> f32 {
        let life = if matches!(self.kind, Kind::Hit | Kind::Spoiled) { GIVEN } else { TAKEN };
        fade(now - self.born, life)
    }
}

#[derive(Default)]
pub struct FightHud {
    fight: Fight,
    marks: Vec<Mark>,
    /// Nothing pulses: the player has turned the movement of the camera off.
    pub calm: bool,
}

/// What is left of something that is shown for `life` seconds: 1 at first, then down to 0.
fn fade(age: f64, life: f64) -> f32 {
    (1.0 - age / life).clamp(0.0, 1.0) as f32
}

/// The compass direction from one place to another, in degrees clockwise from north.
fn bearing(from: [f64; 2], to: [f64; 2]) -> f32 {
    (to[0] - from[0]).atan2(to[1] - from[1]).to_degrees() as f32
}

/// A direction on the screen: 0 degrees is up (ahead), 90 is right.
fn toward(degrees: f32) -> Vec2 {
    let (sin, cos) = degrees.to_radians().sin_cos();
    vec2(sin, -cos)
}

impl FightHud {
    pub fn update(&mut self, fight: Option<Fight>, now: f64) {
        let mut fight = fight.unwrap_or(Fight { life: 1.0, breath: 1.0, ..Fight::default() });
        self.marks.retain(|m| m.left(now) > 0.0);
        for blow in std::mem::take(&mut fight.blows) {
            let (mine, on_me) = (blow.by == fight.player, blow.who == fight.player);
            let (kind, other) = match blow.what {
                STRUCK if on_me => (Kind::Took, blow.by),
                BLOCKED if on_me => (Kind::Held, blow.by),
                PARRIED if on_me => (Kind::Turned, blow.by),
                STRUCK if mine => (Kind::Hit, blow.who),
                PARRIED if mine => (Kind::Spoiled, blow.who),
                _ => continue,
            };
            if self.marks.iter().any(|m| m.kind == kind && m.other == other && now - m.born < SAME) {
                continue;
            }
            let bearing = bearing(fight.feet, blow.from);
            self.marks.push(Mark { kind, other, bearing, damage: blow.damage, born: now });
        }
        self.fight = fight;
    }

    /// The ring, the marks of blows and the time on the ground.
    pub fn show(&self, p: &Painter, kit: &Kit, screen: Rect, now: f64) {
        let f = &self.fight;
        let middle = screen.center();
        for mark in &self.marks {
            let left = mark.left(now);
            if left <= 0.0 {
                continue;
            }
            let from = mark.bearing - f.turn;
            match mark.kind {
                Kind::Took => {
                    if mark.damage > 0.0 {
                        edges(p, screen, left * (0.3 + mark.damage * 1.4).min(0.8));
                    }
                    arc(p, middle, AROUND, from, 24.0, 7.0, BAD.gamma_multiply(left));
                }
                Kind::Held => arc(p, middle, AROUND, from, 16.0, 4.0, TEXT.gamma_multiply(left * 0.85)),
                Kind::Turned => arc(p, middle, AROUND, from, 16.0, 6.0, GOLD.gamma_multiply(left)),
                Kind::Hit => tick_mark(p, middle, 5.0 + (mark.damage * 24.0).min(11.0), TEXT.gamma_multiply(left)),
                Kind::Spoiled => tick_mark(p, middle, 6.0, SOFT.gamma_multiply(left * 0.8)),
            }
        }
        if f.lies {
            let n = kit.words.number(f64::from(f.gets_up_in.max(0.0).ceil()), 0);
            let words = kit.words.with("hud.up_again", &[("n", &n)]);
            let on = Rect::from_center_size(middle + vec2(0.0, 70.0), vec2(240.0, 36.0));
            kit.look.plate(p, "leaf", on.expand(3.0));
            kit.write(p, on.center(), Align2::CENTER_CENTER, &words, BODY, TEXT, Weight::Bold);
        } else if f.armed {
            self.ring(p, middle);
        }
    }

    fn ring(&self, p: &Painter, middle: Pos2) {
        let f = &self.fight;
        let done = if f.length > 0.0 { (f.since / f.length).clamp(0.0, 1.0) } else { 0.0 };
        // A bow and the staves are drawn, not swung: the ring fills, and a dot helps to aim.
        if f.weapon == 5 || (7..=9).contains(&f.weapon) {
            p.circle(middle, 2.5, TEXT, Stroke::new(1.0, COAL));
            if f.doing == 1 {
                arc(p, middle, RING, 0.0, 180.0, 2.0, TEXT.gamma_multiply(0.2));
                let (wide, colour) = if done >= 1.0 { (6.0, GOLD) } else { (4.0, TEXT) };
                arc(p, middle, RING, done * 180.0, done * 180.0, wide, colour);
                let [least, most] = f.hold;
                // where a snap shot begins, until it is reached
                if least > f.since && least < f.length {
                    arc(p, middle, RING, least / f.length * 360.0, 3.0, 8.0, TEXT.gamma_multiply(0.7));
                }
                // held on when it is full: a second ring closes, and glows once nothing more is to be gained
                if done >= 1.0 && most > f.length {
                    let more = ((f.since - f.length) / (most - f.length)).clamp(0.0, 1.0);
                    let (wide, colour) = if more >= 1.0 { (4.0, EMBER) } else { (2.0, GOLD) };
                    arc(p, middle, RING + 8.0, more * 180.0, more * 180.0, wide, colour);
                }
            }
            return;
        }
        let side = f.side;
        match f.doing {
            // Winding up: the arc grows from the side the strike comes from.
            1 => {
                arc(p, middle, RING, side, 40.0, 2.5, GOLD.gamma_multiply(0.6));
                arc(p, middle, RING, side, 4.0 + 36.0 * done, 6.0, GOLD);
            }
            // Striking: the whole arc, and a point that drives inward.
            2 => {
                arc(p, middle, RING, side, 40.0, 8.0, EMBER);
                let (out, across) = (toward(side), toward(side + 90.0));
                let tip = middle + out * (RING - 17.0);
                let base = middle + out * (RING - 6.0);
                let points = vec![tip, base + across * 7.0, base - across * 7.0];
                p.add(Shape::convex_polygon(points, EMBER, Stroke::new(1.0, COAL)));
            }
            // Guarding: a double arc, as wide as a shield.
            5 => {
                arc(p, middle, RING, side, 52.0, 5.0, CALM);
                arc(p, middle, RING + 8.0, side, 40.0, 3.0, CALM);
            }
            // Reeling: the ring is broken.
            4 => {
                for turn in [45.0, 135.0, 225.0, 315.0] {
                    arc(p, middle, RING, turn, 18.0, 4.0, BAD);
                }
            }
            // On the ground there is nothing to steer.
            7 => {}
            _ => arc(p, middle, RING, side, 22.0, 3.0, TEXT.gamma_multiply(0.6)),
        }
    }

    /// Life and breath above what the hands hold, whose top is at `foot`. Gives the new foot.
    pub fn bars(&self, p: &Painter, screen: Rect, foot: f32, now: f64) -> f32 {
        let f = &self.fight;
        if !f.armed && f.life >= 1.0 {
            return foot;
        }
        let left = screen.center().x - BAR.x / 2.0;
        let breath = Rect::from_min_size(pos2(left, foot - BAR.y), BAR);
        let life = breath.translate(vec2(0.0, -BAR.y - 5.0));
        bar(p, life, f.life, GOOD);
        let short = f.breath < f.strike_breath;
        let beat = if self.calm { 1.0 } else { 0.75 + 0.25 * (now * 9.0).sin() as f32 };
        bar(p, breath, f.breath, if short { rgb(0xFF4A36).gamma_multiply(beat) } else { CALM });
        if short {
            p.rect_stroke(
                breath.expand(2.5),
                3.0,
                Stroke::new(1.5, BAD.gamma_multiply(beat)),
                egui::StrokeKind::Middle,
            );
        }
        // How much the next strike takes.
        if f.strike_breath > 0.0 && f.strike_breath < 1.0 {
            let x = breath.left() + BAR.x * f.strike_breath;
            p.line_segment([pos2(x, breath.top() - 1.0), pos2(x, breath.bottom() + 1.0)], Stroke::new(1.5, TEXT));
        }
        life.top() - 10.0
    }
}

fn bar(p: &Painter, on: Rect, part: f32, colour: Color32) {
    p.rect_filled(on.expand(1.5), 3.0, COAL.gamma_multiply(0.8));
    let part = part.clamp(0.0, 1.0);
    if part > 0.0 {
        p.rect_filled(Rect::from_min_size(on.min, vec2(on.width() * part, on.height())), 2.0, colour);
    }
}

/// A piece of a circle, `half` degrees to each side of `at`, with a dark rim so that it reads
/// against snow as well as against night.
fn arc(p: &Painter, middle: Pos2, radius: f32, at: f32, half: f32, wide: f32, colour: Color32) {
    let steps = (half / 4.0).ceil().max(2.0) as usize;
    let points: Vec<Pos2> =
        (0..=steps).map(|i| middle + toward(at - half + 2.0 * half * i as f32 / steps as f32) * radius).collect();
    let rim = COAL.gamma_multiply(f32::from(colour.a()) / 255.0 * 0.7);
    p.add(Shape::line(points.clone(), Stroke::new(wide + 2.5, rim)));
    p.add(Shape::line(points, Stroke::new(wide, colour)));
}

/// Four short strokes around the middle.
fn tick_mark(p: &Painter, middle: Pos2, long: f32, colour: Color32) {
    let rim = COAL.gamma_multiply(f32::from(colour.a()) / 255.0 * 0.7);
    for turn in [45.0, 135.0, 225.0, 315.0] {
        let way = toward(turn);
        let line = [middle + way * 6.0, middle + way * (6.0 + long)];
        p.line_segment(line, Stroke::new(4.5, rim));
        p.line_segment(line, Stroke::new(2.5, colour));
    }
}

/// Dark red that grows in from the edges of the screen.
fn edges(p: &Painter, screen: Rect, strength: f32) {
    let red = Color32::from_rgba_unmultiplied(140, 8, 0, (strength.clamp(0.0, 1.0) * 255.0) as u8);
    let inner = screen.shrink(screen.size().min_elem() * 0.18);
    let mut mesh = Mesh::default();
    let corners = |r: Rect| [r.left_top(), r.right_top(), r.right_bottom(), r.left_bottom()];
    corners(screen).into_iter().for_each(|c| mesh.colored_vertex(c, red));
    corners(inner).into_iter().for_each(|c| mesh.colored_vertex(c, Color32::TRANSPARENT));
    for i in 0..4 {
        let next = (i + 1) % 4;
        mesh.add_triangle(i, next, 4 + i);
        mesh.add_triangle(next, 4 + next, 4 + i);
    }
    p.add(Shape::mesh(mesh));
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Door, Menus};
    use serde_json::Value;

    struct Told(Option<Fight>);

    impl Door for Told {
        fn ask(&self, _: &Value) -> Value {
            Value::Null
        }
        fn send(&mut self, _: &Value) -> Value {
            Value::Null
        }
        fn fight(&mut self) -> Option<Fight> {
            self.0.clone()
        }
    }

    fn painted(fight: Option<Fight>) -> usize {
        let mut door = Told(fight);
        let mut menus = Menus::new(&door);
        let mut count = 0;
        for n in 0..3 {
            let mut out = menus.frame(&mut door, [1280, 720], f64::from(n) / 60.0, vec![]);
            out.textures.clear();
            count = out
                .shapes
                .iter()
                .map(|s| match &s.primitive {
                    egui::epaint::Primitive::Mesh(m) => m.indices.len(),
                    _ => 0,
                })
                .sum();
        }
        count
    }

    fn calm() -> Fight {
        Fight { player: 1, life: 1.0, breath: 1.0, ..Fight::default() }
    }

    #[test]
    fn a_blow_shows_where_it_came_from_and_fades() {
        let here = [10.0, 10.0];
        for (to, degrees) in [([10.0, 12.0], 0.0), ([12.0, 10.0], 90.0), ([8.0, 10.0], -90.0), ([10.0, 8.0], 180.0)] {
            assert!((bearing(here, to) - degrees).abs() < 0.001, "{to:?}");
        }
        // Looking east, a striker in the north is on the left.
        assert!(toward(bearing(here, [10.0, 12.0]) - 90.0).x < -0.99);
        assert_eq!([fade(0.0, TAKEN), fade(TAKEN / 2.0, TAKEN), fade(TAKEN * 2.0, TAKEN)], [1.0, 0.5, 0.0]);

        let blow = |what, by, who| Blow { what, by, who, damage: 0.2, from: [1.0, 0.0] };
        let blows = vec![blow(STRUCK, 2, 1), blow(PARRIED, 1, 2), blow(STRUCK, 2, 3)];
        let mut hud = FightHud::default();
        hud.update(Some(Fight { blows: blows.clone(), ..calm() }), 1.0);
        hud.update(Some(Fight { blows, ..calm() }), 1.01);
        let kinds: Vec<Kind> = hud.marks.iter().map(|m| m.kind).collect();
        assert_eq!(kinds, [Kind::Took, Kind::Spoiled], "read twice, and one between others");
        hud.update(Some(calm()), 1.3);
        assert_eq!(hud.marks.len(), 1, "the own one is gone first");
        hud.update(Some(calm()), 1.7);
        assert!(hud.marks.is_empty());
    }

    #[test]
    fn holding_a_bow_on_shows_more_and_more() {
        let bow = |since| Fight { weapon: 5, doing: 1, since, length: 0.75, hold: [0.33, 1.25], armed: true, ..calm() };
        // more is on the screen while a second ring grows round the full one
        assert!(painted(Some(bow(1.0))) > painted(Some(Fight { hold: [0.0; 2], ..bow(1.0) })));
        assert!(painted(Some(bow(0.1))) > painted(Some(Fight { hold: [0.0; 2], ..bow(0.1) })));
    }

    #[test]
    fn nothing_of_it_shows_without_a_weapon() {
        let nothing = painted(None);
        let resting = Fight { side: 90.0, doing: 1, since: 0.2, length: 0.4, breath: 0.05, ..calm() };
        assert_eq!(painted(Some(resting.clone())), nothing);
        assert!(painted(Some(Fight { armed: true, ..resting.clone() })) > nothing);
        // Life below full and lying on the ground show also without one.
        assert!(painted(Some(Fight { life: 0.5, ..resting.clone() })) > nothing);
        assert!(painted(Some(Fight { lies: true, gets_up_in: 4.0, ..resting })) > nothing);
    }
}
