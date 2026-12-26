//! Fights with steered blades, of two or of many: strikes, guards, stamina, hits.
//!
//! `Fight` decides on the server. `step` is the same fight without the waiting for slow connections; a client uses it
//! to show its own fighter at once.

mod bytes;
mod contact;
mod feet;
mod fight;
mod fighter;
pub mod maths;
mod numbers;
mod place;
mod strike;
mod walls;

pub use contact::{reached, step, Contact, Ghost, Kind, Pairs};
pub use feet::Around;
pub use fight::{Event, Fight, What, MOST_FIGHTERS};
pub use fighter::{
    blend, side_of, Fighter, Gear, Input, Parts, Pose, BRACE, DODGE, FREE, OPEN, POWER, RECOVER, SWING, WIND,
};
pub use numbers::{
    armour_item, armour_of, fine_item, forge_cost, full_wear, good_work, line_of, make_of, mend_cost, most_wear,
    part_goods, weapon_of, worn_as, Rules, Smithed, Spell, BLOWS, BOW, DEEP, FINE, FISTS, FITTINGS, GALE, GRIPS, HEADS,
    LINES, MAKES, PARTS_OF_BODY, PIECE, SHIELD, WEAPONS,
};
pub use place::Field;
pub use strike::{arrow_damage, burst, covers, faces, guard_pose, spell_damage, wound, LOOSED, LOOSED_LONG};
pub use walls::Wall;

#[cfg(test)]
mod tests;
