# Handover: raiding and defence (2026-12-23)

**On main:** raid hours, raids inside one world (walls, sacks), fight rules in raids, trips and ledger as rules, expeditions of 24 players and 40 minutes.

**Waiting**
- PR 211 (key part stealing, raid news in the team news, save section 9 version 2, protocol 22).
- After it: the pull request from `claude/project-thread-fl18ag`, which contains 211: tripwire, alarm bell, mirror tower, goose pen, `BeatTool`, false key part, portcullis and homing stone (`crates/world/src/defences.rs`), events 59 to 61, protocol 23.

**Wall stores** (`crates/world/src/walls.rs`): walls with upkeep are fed by the nearest wall store of their team, which loses the goods; hungry walls break sooner. Save section 9 version 3 holds both. Clients don't show yet whether walls are fed, and guild clocks don't change the upkeep.

**Parked:** branch `expeditions/server`, a stand-in expedition inside the home world. Do not merge: the separate expedition world is built elsewhere and has the departure and the abbey map. `crates/raids` and `crates/world/src/raids.rs`, `raiders.rs`, `defences.rs` stay ours.

**Next**
- A false key part is a hollow heart put (`PlacePart`) into an own machine of tier 3 or more whose key part is missing and that is switched off; switching it on gives the heart back. The game control for it (the use key) comes with the hands work. The old `false_heart` machine is gone from the content; the found plan keeps its id `plan_false_heart` and gives the hollow heart.
- Dogs and the clockwork guard (how they move and fight is open).
- Clients can't send `BeatTool` or `UseHomingStone` yet and have no notes for raid events (`crates/client-core/src/c.rs`).
- `Raids::mend` when the repair command exists. A carrier is not slowed yet.
- Geese eat no fodder and, like mirror towers, see through walls.
- The raid portal and raids on other worlds need the lobby.

The rules to keep are in `docs/decisions/raids.md`; what the world owes `ff-raids` is in the doc comments of the crate.
