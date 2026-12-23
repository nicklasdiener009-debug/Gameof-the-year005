# Handover: rounds on an extraction map, trips and the ledger

**Done:** `crates/expeditions`, the rules of one round: a group comes in or is turned away, pocket, dropping and picking up, hand-overs, exits, death, lost connections, the end, and what goes home. Its test plays 300 random rounds against a model of the ledger with lost and repeated messages, saves in between and hosts that vanish at any moment: nothing is copied and nothing is lost. The live server calls it (`crates/server/src/rounds.rs`): a team sets off with `Ready`, takes from chests, gets out or is lost, and comes home through the ledger, which is in the world folder. The gate shows destinations with an open round for the current team (Party, protocol 86). Home trips reserve places and entrances until the whole team arrives. The server groups pending trips by round and home team, also after a restart. The 30-second connection grace starts when a group is first seen waiting and starts over on restart, always within the original join window. The four-client test in `crates/server/tests/expedition.rs` covers two teams, strangers fighting and taking loot, team privacy, a restart and separate returns.

`crates/ledger`: the record of who is away with what. `Book` has the rules, `Ledger` puts every change on two disks before it answers. `crates/trips`: the home side, from the bag into the trip and back once, through a parcel. `crates/protocol/src/ledger.rs`: what they say to each other. `crates/ledger/tests/crossing.rs` plays whole trips with all three crates and kills each of them at random; `-- --ignored` plays 10,000 (27 s in release).

**Needed before players can go**
- A ledger program with keys and a connection around `crates/ledger`. The asker comes from the key, never from the message.
- The home world: a command for departing, `Trips` in its save, `start` with each new epoch, and emptying parcels.
- The lobby: queues for the three sizes, and starting a server for a round.
- The world: a map without building, monsters, crates with their contents (`content/extra/loot.json`, not yet in the format that the game reads).

**What the world must keep to**
- It holds the bags and moves the goods in the same step. `stash`, `unstash`, `drop` and `take` only say yes or no; `Got` means put it into the bag.
- Things from crates go straight into the bag. Everything that lies on the ground goes through `drop` and `take`, also what falls from a dead player.
- A step of the player calls `stop_leaving`, a blow `hit`. It checks that the player stands at an exit, and reach.
- Dying: call `died` before the body and bag are taken away.
- `to_settle` and `to_ask` are sent to the ledger only after the state is on disk, and again and again until `settled` and `answer`.
- A hand-over goes to the ledger under its own epoch and number, also after a restart in a later epoch. Under a new name the goods would be handed over twice.
- In a round nobody crafts, builds, or puts goods into something that others can open. The crate would take what comes out for found, and after a lost host the material would exist twice.
- `Bags::all` is everything a player carries, also what they wear and hold. What it leaves out is neither dropped nor sent home. Bags and round are saved together.
- After a restart `disconnected` is called for everybody inside.
- It follows the ledger with `ListFor`, and keeps the number of the last change it dealt with in its save. For every open trip it calls `arrive`, and after any refusal `turn_away`.
- Before a round is deleted it sends `Shut`, and waits until no trip is open to it any more.
- When the ledger answers `Different` to a closing, the round was given up as lost: it ends at once, and what visitors brought is dropped.
- A player who is turned away, or whose group is incomplete, is turned away by `turn_away` first and only then told.

**Open**
- The ledger keeps all lines in memory and reads the whole journal when it starts: about 1 GB per million trips. Before many people play it needs a checkpoint and has to forget lines after the 90 days.
- Restoring an old backup of a home world (INTERFACES, section 8) is not built.
- For raids, a world is host and home at once. The parts allow it, no test plays it yet.
- Unique things (key parts, weapons with a colour) carry their own number. Here goods are only counted. Once the bags know numbers, `Goods` has to as well.
- A bag that is stolen from a living player. For now only what is dropped can be taken.
