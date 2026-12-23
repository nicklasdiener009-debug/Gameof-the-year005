# Handover: raiding and defence (2026-12-23)

**On main:** raid hours, raids inside one world (walls, sacks), fight rules in raids, trips and ledger as rules, expeditions of 24 players and 40 minutes.

**Fixed 2026-12-23:** raiders (also from other worlds) empty chests and machines (`RobStore`), nobody reaches through a wall, guests rob carts and choose plain weapons, cross-world loot earns the full bonus.

**Wall stores** (`crates/world/src/walls.rs`): walls with upkeep are fed by the nearest wall store of their team, which loses the goods; hungry walls break sooner. Save section 9 version 3 holds both. Clients don't show yet whether walls are fed, and guild clocks don't change the upkeep.

**Parked:** branch `expeditions/server`, a stand-in expedition inside the home world. Do not merge: the separate expedition world is built elsewhere and has the departure and the abbey map. `crates/raids` and `crates/world/src/raids.rs`, `raiders.rs`, `defences.rs` stay ours.

**Next**
- A false key part is a hollow heart put (`PlacePart`) into an own machine of tier 3 or more whose key part is missing and that is switched off; switching it on gives the heart back. The game control for it (the use key) comes with the hands work. The old `false_heart` machine is gone from the content; the found plan keeps its id `plan_false_heart` and gives the hollow heart.
- Dogs and the clockwork guard (how they move and fight is open).
- `Raids::mend` when the repair command exists. A carrier is not slowed yet.
- Geese eat no fodder and, like mirror towers, see through walls.
- Guests take no armour, guild or trade with them, and cannot eat over there.
- Across worlds a raider who only broke walls counts 60% of the bonus.

The rules to keep are in `docs/decisions/raids.md`; what the world owes `ff-raids` is in the doc comments of the crate.
