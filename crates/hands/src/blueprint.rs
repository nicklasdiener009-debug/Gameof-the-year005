//! A section as text, to keep it in a file or send it to a friend. One line for each piece,
//! with the text ids of the content, so that it outlives new content:
//!
//! ```text
//! factory fighter blueprint 1
//! machine hearth 0 0 0 1 smelt_iron
//! structure plank_floor 0 0 4000 0
//! line belt_1 0 1 1 0  0 1000 2500  0 1000 4500
//! ```
//!
//! A block has its place in millimetres, its quarter turns and perhaps a recipe. A line has the
//! number of the part and of the port at both ends, then the points between them.

use crate::scene::body_of;
use crate::section::{End, Part, Run, Section, MOST_PIECES};
use ff_api::BuildKind;
use ff_base::Pos;
use ff_content::{Content, StructureId, TransportId, TransportKind};
use std::fmt::Write;

const HEAD: &str = "factory fighter blueprint ";
const VERSION: u32 = 1;
/// More than any section reaches, and far from where sums would no longer fit.
const FARTHEST: i32 = 1_000_000;
/// The server takes no more points between two ports.
const MOST_VIA: usize = 60;

/// Why a text is no blueprint.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Unread {
    NoBlueprint,
    /// Made by a newer game.
    TooNew,
    TooLarge,
    /// This game doesn't know this thing.
    Unknown(String),
    /// The line of this number, from 1, makes no sense.
    Line(usize),
}

impl Section {
    /// Only for a copy in the hand, whose lines all end at its own parts. `None` otherwise.
    pub fn text(&self, content: &Content) -> Option<String> {
        let mut out = format!("{HEAD}{VERSION}\n");
        for p in &self.parts {
            let (word, id) = match p.kind {
                BuildKind::Machine { id } => ("machine", &content.machine(id)?.id),
                BuildKind::Junction { id } => ("junction", &content.transport(id)?.id),
                BuildKind::Structure { id } => ("structure", &content.structure(id)?.id),
                BuildKind::Vehicle { .. } => return None,
            };
            write!(out, "{word} {id} {} {} {} {}", p.pos.x, p.pos.y, p.pos.z, p.turn).ok()?;
            if let Some(recipe) = p.recipe {
                write!(out, " {}", content.recipe(recipe)?.id).ok()?;
            }
            out.push('\n');
        }
        for r in &self.runs {
            let (End::Part(a, from), End::Part(b, to)) = (r.from, r.to) else { return None };
            write!(out, "line {} {a} {from} {b} {to}", content.transport(r.kind)?.id).ok()?;
            for p in r.points.get(1..r.points.len().checked_sub(1)?)? {
                write!(out, "  {} {} {}", p.x, p.y, p.z).ok()?;
            }
            out.push('\n');
        }
        Some(out)
    }

    /// Takes any text at all: it may come from anywhere.
    pub fn from_text(content: &Content, text: &str) -> Result<Self, Unread> {
        let mut lines = text.lines().map(str::trim).enumerate().filter(|(_, l)| !l.is_empty());
        let head = lines.next().and_then(|(_, l)| l.strip_prefix(HEAD)).ok_or(Unread::NoBlueprint)?;
        match head.trim().parse::<u32>() {
            Ok(VERSION) => {}
            Ok(n) if n > VERSION => return Err(Unread::TooNew),
            _ => return Err(Unread::NoBlueprint),
        }
        let mut new = Self::default();
        for (n, line) in lines {
            if new.len() >= MOST_PIECES {
                return Err(Unread::TooLarge);
            }
            let bad = Unread::Line(n + 1);
            let words: Vec<&str> = line.split_whitespace().collect();
            let [word, id, rest @ ..] = words.as_slice() else { return Err(bad) };
            if *word == "line" {
                new.runs.push(new.line(content, id, rest, bad)?);
            } else {
                new.parts.push(block(content, word, id, rest, bad)?);
            }
        }
        if new.parts.is_empty() {
            return Err(Unread::NoBlueprint);
        }
        // Lines name only parts that came before, so nothing was cut off until here.
        new.loose(content).ok_or(Unread::NoBlueprint)
    }

    fn line(&self, content: &Content, id: &str, rest: &[&str], bad: Unread) -> Result<Run, Unread> {
        use TransportKind::{Belt, Lift, Pipe, Shaft};
        let kind = content.find_transport(id).ok_or_else(|| Unread::Unknown(id.to_owned()))?;
        if !content.transport(kind).is_some_and(|t| matches!(t.kind, Belt | Lift | Pipe | Shaft)) {
            return Err(bad);
        }
        let [a, from, b, to, points @ ..] = rest else { return Err(bad) };
        let end = |part: &str, port: &str| {
            let (part, port) = (part.parse::<usize>().ok()?, port.parse::<u8>().ok()?);
            let p = self.parts.get(part)?;
            let place = body_of(content, &p.kind)?.1.get(usize::from(port))?.pos;
            Some((End::Part(part, port), p.pos.plus(place.quarter_turns(p.turn))))
        };
        let (Some((from, first)), Some((to, last))) = (end(a, from), end(b, to)) else { return Err(bad) };
        if points.len() % 3 != 0 || points.len() / 3 > MOST_VIA {
            return Err(bad);
        }
        let via: Option<Vec<Pos>> = points.chunks(3).map(place).collect();
        let points = std::iter::once(first).chain(via.ok_or(bad)?).chain([last]).collect();
        Ok(Run { kind, from, to, points, was: None })
    }
}

fn place(words: &[&str]) -> Option<Pos> {
    let one = |i: usize| words.get(i)?.parse::<i32>().ok().filter(|v| (-FARTHEST..=FARTHEST).contains(v));
    Some(Pos::new(one(0)?, one(1)?, one(2)?))
}

fn block(content: &Content, word: &str, id: &str, rest: &[&str], bad: Unread) -> Result<Part, Unread> {
    use TransportKind::{Clutch, Gearbox, Merger, Post, Sorter, Splitter};
    let unknown = || Unread::Unknown(id.to_owned());
    let kind = match word {
        "machine" => BuildKind::Machine { id: content.find_machine(id).ok_or_else(unknown)? },
        "junction" => {
            let id: TransportId = content.find_transport(id).ok_or_else(unknown)?;
            if !content
                .transport(id)
                .is_some_and(|t| matches!(t.kind, Splitter | Merger | Sorter | Post | Gearbox | Clutch))
            {
                return Err(bad);
            }
            BuildKind::Junction { id }
        }
        "structure" => {
            let n = content.structures.iter().position(|s| s.id == id).ok_or_else(unknown)?;
            BuildKind::Structure { id: StructureId(n as u16) }
        }
        _ => return Err(bad),
    };
    let ([_, _, _, turn] | [_, _, _, turn, _]) = rest else { return Err(bad) };
    let (Some(pos), Some(turn)) = (place(rest), turn.parse::<u8>().ok().filter(|t| *t < 4)) else {
        return Err(bad);
    };
    let recipe = match rest.get(4) {
        Some(_) if word != "machine" => return Err(bad),
        Some(id) => Some(content.find_recipe(id).ok_or_else(|| Unread::Unknown((*id).to_owned()))?),
        None => None,
    };
    Ok(Part { kind, pos, turn, recipe, was: None })
}
