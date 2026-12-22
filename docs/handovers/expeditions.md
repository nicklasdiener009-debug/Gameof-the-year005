# Handover: rounds on an extraction map

**Done:** `crates/expeditions`, the rules of one round: a group comes in or is turned away, pocket, dropping and picking up, hand-overs, exits, death, lost connections, the end, and what goes home. Its test plays 300 random rounds against a model of the ledger with lost and repeated messages, saves in between and hosts that vanish at any moment: nothing is copied and nothing is lost. The crate is tested by itself; the game does not call it yet.

**Needed before players can go**
- `crates/trips` and `crates/ledger`: departing from home, the ledger itself, coming home once.
- The lobby: queues for the three sizes, and starting a server for a round.
- The world: a map without building, monsters, crates with their contents (`content/extra/loot.json`, not yet in the format that the game reads).

**What the world must keep to**
- It holds the bags and moves the goods in the same step. `stash`, `unstash`, `drop` and `take` only say yes or no; `Got` means put it into the bag.
- Things from crates go straight into the bag. Everything that lies on the ground goes through `drop` and `take`, also what falls from a dead player.
- A step of the player calls `stop_leaving`, a blow `hit`. It checks that the player stands at an exit, and reach.
- Dying: call `died` before the body and bag are taken away.
- `to_settle` and `to_ask` are sent to the ledger only after the state is on disk, and again and again until `settled` and `answer`.
- A hand-over goes to the ledger under its own epoch and number, also after a restart in a later epoch. Under a new name the goods would be handed over twice.
- The ledger has to remember its last answer to each host, on disk, and give it again when the last question is repeated. `docs/plan/INTERFACES.md`, section 8, only says that it ignores what is not higher; then one lost answer would stop all hand-overs of a round.
- In a round nobody crafts, builds, or puts goods into something that others can open. The crate would take what comes out for found, and after a lost host the material would exist twice.
- `Bags::all` is everything a player carries, also what they wear and hold. What it leaves out is neither dropped nor sent home. Bags and round are saved together.
- After a restart `disconnected` is called for everybody inside.
- Before a round is deleted, `turn_away` is called for every trip opened for it that never came.
- A player who is turned away, or whose group is incomplete, is turned away by `turn_away` first and only then told.

**Open**
- Unique things (key parts, weapons with a colour) carry their own number. Here goods are only counted. Once the bags know numbers, `Goods` has to as well.
- A bag that is stolen from a living player. For now only what is dropped can be taken.
