# Handover: expeditions, loot and guards

**Works, with two players on one server:** setting off at the gate to the abbey, the hillfort and the salt mine; sealed chests by the stage of the team; guards, danger and hunters; the safe pocket, laying down and picking up; the ways out; coming home with parcel, drawings and the leaf that sums it up; restarts at any moment.

**Where it is**
- `crates/expeditions`: the rules of a round, without a world. `crates/trips`: the home side. `crates/ledger`: who is away with what.
- `crates/world`: `round.rs` (chests' books, heaps, pocket, end), `spoils.rs` (what lies in chests and guards), `danger.rs`, `guards.rs`, `wagons.rs`, `floods.rs`, `ways.rs`, `travel.rs` (departure and homecoming).
- `crates/server/src/rounds.rs`: rounds on the server of the home world, and what is sent between the two.
- Client: `client-core/src/view.rs` (`RoundNews`, chests in reach), `client-lib/src/real.rs` (`pocket`, `way_out`), `menus/src/screens/bag.rs` (`on_a_trip`) and `hud.rs` (`expedition`, `home`).
- Numbers and tables: `content/source/loot.json`, `content/source/expeditions.json`.

**What must stay true**
- `World::imbalance` counts chests that were opened, heaps, pockets and what waits to go home. Sealed chests are not counted: they are drawn when the first thing is taken.
- What somebody brought stays their trip's until the ledger has closed it. Nobody else may carry it before.
- In a round nobody crafts, builds or puts goods into anything.
- `to_settle` goes out only after the state is on disk, again and again until it is settled.

**Checked on the real 2 km maps** (by hand, they are not in git): `FF_DESTINATIONS=$PWD/target/expeditions cargo test -p ff-server --test destinations -- --ignored` sends one team, and two teams in one round, to all three and home with loot, in the salt mine two levels down and out by the cage. `wagon_road` and `salt_flood` in `ff-world` look at the road and the halls. Build the maps first: `python3 world/build_extraction.py target/expeditions --pack`.

**Open**
- `Round::take` and `HandOver` (handing brought goods to others through the ledger) are not sent by the server. So a mate can pick up what somebody found and laid down, but not what they brought from home; the bag screen says so.
- The news of a trip is told once and not acknowledged: when the line or the server goes down in that very moment, the leaf does not show. The goods are there all the same.
- The ledger reads its whole journal at the start and never forgets a line; before many people play it needs a checkpoint.
- No person has judged how a trip feels.
