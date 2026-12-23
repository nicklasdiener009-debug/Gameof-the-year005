# Handover: raiding and defence (2026-12-23)

**On main:** raid hours, raids inside one world (walls, sacks), fight rules in raids, trips and ledger as rules, expeditions of 24 players and 40 minutes.

**Waiting**
- PR 211 (key part stealing, raid news in the team news, save section 9 version 2, protocol 22): with the merging thread, green here except the time limit on a loaded machine.
- Branch `raids/defences`: tripwire, alarm bell and mirror tower ring for raiders (`ring_alarms` in `crates/world/src/raiders.rs`). World tests pass; needs the full check and a pull request, after 211.

**Parked:** branch `expeditions/server`, a stand-in expedition inside the home world. Do not merge: the separate expedition world is being built with Codex (thread "Start the economy design in Codex"), which also has the departure and the abbey map. `crates/raids` and `crates/world/src/raids.rs`, `raiders.rs` stay ours.

**Next**
- Geese (a machine, not a structure), portcullis (`Raids::is_shut`), beating tools (`BeatTool`), homing stone. The raid portal needs the lobby.
- `Raids::mend` when the walking thread builds the repair command.
- A carrier is not slowed yet.

The rules to keep are in `docs/decisions/raids.md`; what the world owes `ff-raids` is in the doc comments of the crate.
