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
pub const KNOWN_PLACES: [&str; 3] = ["town", "visitor_gate", "raid_camp"];

#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct Somebody {
    pub name: String,
    pub x: f64,
    pub z: f64,
    /// Parts of a full turn, clockwise from north.
    pub turn: f64,
}

/// The nearest old machine that the team has not learned from, when it is near.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct OldMachine {
    /// The kind of its place: "old_workshop", "wreck" or "ruin".
    pub kind: String,
    /// Metres from the player.
    pub dx: f64,
    pub dz: f64,
    /// The player stands at it.
    pub there: bool,
    /// How far the search is. 100: nothing the team could make of it yet.
    pub percent: f64,
}

/// What changes. Nobody of another team is ever in here.
#[derive(Clone, Debug, Default, Deserialize, Serialize)]
#[serde(default)]
pub struct Around {
    pub me: Somebody,
    pub team: Vec<Somebody>,
    /// Squares of `SQUARE` metres with something in it that the team built, by their middle.
    pub built: Vec<[f64; 2]>,
}

pub const SQUARE: i32 = 8;
