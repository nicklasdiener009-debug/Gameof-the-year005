//! What the map shows on the land. Places are in metres, x to the east and z to the north. The
//! shape of the land itself is no answer in JSON: the menus take it straight from their door.

use serde::{Deserialize, Serialize};

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Ore {
    /// What is dug there.
    pub item: String,
    /// 100 is usual.
    pub purity: u32,
    pub x: f64,
    pub z: f64,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Place {
    pub kind: String,
    pub x: f64,
    pub z: f64,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Region {
    pub id: String,
    pub x: f64,
    pub z: f64,
    /// The items that are dug only here.
    #[serde(default)]
    pub own: Vec<String>,
}

/// What never moves. The middle of the map is 0, 0.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct Land {
    /// Metres from one side to the other.
    pub side: f64,
    pub ore: Vec<Ore>,
    /// Without what is there to be discovered: finding that is part of the game.
    pub places: Vec<Place>,
    pub regions: Vec<Region>,
}

/// The kinds of `Place` that everybody knows of.
pub const KNOWN_PLACES: [&str; 8] =
    ["town", "village", "visitor_gate", "raid_camp", "stairs", "stairs_down", "exit", "deep_exit"];

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct Somebody {
    pub name: String,
    pub x: f64,
    pub z: f64,
    /// Parts of a full turn, clockwise from north.
    pub turn: f64,
}

/// What changes. Nobody of another team is ever in here.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct Around {
    pub me: Somebody,
    pub team: Vec<Somebody>,
    /// Where somebody of the team points right now, with their name.
    pub points: Vec<Somebody>,
    /// Squares of `SQUARE` metres with something in it that the team built, by their middle.
    pub built: Vec<[f64; 2]>,
    /// What players of the team have set on the map.
    pub marks: Vec<Mark>,
    /// Places that somebody of the team has found by going there.
    pub found: Vec<Place>,
}

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
pub struct Mark {
    pub id: u32,
    /// One of `MARKS`.
    pub kind: String,
    pub x: f64,
    pub z: f64,
}

/// The kinds of marks, by their numbers in the game.
pub const MARKS: [&str; 3] = ["meet", "danger", "dig"];

pub const SQUARE: i32 = 8;
