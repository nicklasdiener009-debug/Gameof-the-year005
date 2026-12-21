# Foundation: the first tasks

Goal: two players in one small world mine ore, move it over a belt, smelt it, store it, leave, come back and find everything as it was. With all checks running. Simple shapes are fine.

Every task also means: fast checks green, merged, own folder only. "Files" lists what a task may touch.

    F1 ─► F2 ─┬► F3 factory ──────┬► F8 server ─► F10 client core ─► F12 playable ─► F14 gate
              ├► F4 content ──────┤      │
              ├► F5 building ─────┤      ├► F9 bots and bad connections ─► F13 budgets
              ├► F6 players ──────┤      │
              ├► F7 save ─────────┘      └► F11 merge train (needs only F1)

F3 to F7 run side by side. F15 (trips) needs F2 and F7 and runs beside F8. F12 is the only one that needs the engine choice; frame time in F13 follows it. F1 needs the repository.

**F1 Repository and fast check** (builds and merging)
Goal: a workspace in which every later task has its place. Files: root, `.github/`, `tools/ci/`, `docs/`, empty crates. Interfaces: none. Checks: `tools/ci/check` runs format, lints, tests, the forbidden-dependency check, the no-floating-point check and the 1 MB check. Done: each of those is shown to fail on a deliberate mistake, and the whole takes under 10 minutes.

**F2 Base and API** (simulation core). Needs F1.
Goal: what all systems share. Files: `crates/base/`, `crates/api/`, `crates/world/`. Interfaces: commands, events, letters, `System`, encoding, hash. Checks: two commands in one step never spend the same items twice; golden bytes for every command; the sine table; a two-system example gives the same hash on 1 and 4 threads. Done: an example system is added with one line in `world`.

**F3 Factory** (simulation core). Needs F2.
Goal: miner, machine, belt, splitter, merger, chest, as in the proof. Files: `crates/factory/`. Interfaces: SetRecipe, SetSwitch, Take, Put. Checks: a plain slow reference lives in the tests and equals the fast version over random factories, also while players take things and break belts mid-run; no item appears or vanishes. Done: 40,000 machines under 3 ms a tick.

**F4 Content loader** (content data). Needs F2.
Goal: read format 1 into fast tables with a stable content hash. Files: `crates/content/`, `content/`. Interfaces: content data 1. Checks: accepts and refuses the same files as `check_content.py`, on the same list of mistakes. Done: the first two stages of the content plan load.

**F5 Building** (building and placement). Needs F2.
Goal: place and remove machines and belts in 3D, with slopes and floors. Files: `crates/building/`. Interfaces: Place, Remove. Checks: random placing never leaves overlaps; cost is taken and given back exactly; belt length is the same on every computer. Done: a two-floor example factory is built by commands alone.

**F6 Players** (player and controls). Needs F2.
Goal: walk, jump, reach, inventory on a small flat map with slopes. Files: `crates/players/`, a test map in `crates/terrain/`. Interfaces: Move, Take, Put, PickUp, Mine, map pack 1. Checks: random moves never leave the map or enter a wall; two players taking the last item: exactly one gets it. Done: 40 players cost under 1 ms a step.

**F7 Saving** (saving and loading). Needs F2; joined with the others through `System::write`.
Goal: save, load, action log, crash recovery. Files: `crates/save/`, `tests/saves/`. Interfaces: save 1, action log 1. Checks: save, load, continue equals never having stopped, at random ticks with letters under way; a message to the ledger never leaves before the log is flushed; a file cut off or changed at any byte is refused, never a crash; killed mid-write, the previous save still loads. Done: the first golden save is stored.

**F8 Server** (networking and server). Needs F2, then F3 to F7 as they land.
Goal: the program from INTERFACES section 5, with snapshot, inputs, view, hashes. Files: `crates/protocol/`, `crates/server/`. Interfaces: messages 1. Checks: random bytes never stop it; every forged command on the list is refused; two connected players see the same hash. Done: `run`, `replay`, `hash` and `check` work as described.

**F9 Bots and bad connections** (test bots and tools). Needs F8.
Goal: bots that build, connect, drop out and rejoin, with delay and lost packets. This is T3, T5, T6a and T6b of the [test plan](TESTS.md). Files: `tools/bots/`, `tools/replay/`, `tools/netsim/`, `tests/replays/`. Checks: 2 bots in the fast set, 25 in the slow set, at 150 ms delay and 5% loss. Done: a bot that vanishes mid-action leaves no duplicated or lost item.

**F10 Client core** (networking and server). Needs F8.
Goal: mirror, prediction, C interface. Files: `crates/client-core/`. Interfaces: client core 1. Checks: after 10 minutes with 150 ms delay and 5% loss the mirror's hash equals the server's; a test program in C uses the header. Done: under 2 ms per frame in the test world.

**F11 Merge train** (builds and merging). Needs F1.
Goal: `tools/ci/train` as in QUALITY. Files: `tools/ci/`. Checks: rehearsed on test branches with a red one in the middle, and with main moving during a run. Done: it has merged three real pull requests, and main equals what was tested.

**F12 First playable** (rendering, player and controls, UI). Needs F10 and the engine choice.
Goal: walk, build, watch items move, open a chest. Files: `client/`. Interfaces: client core 1. Checks: it builds for Windows and Mac; the client starts without a screen, joins, builds and takes a picture. Done: a clip of two players building one line together.

**F13 Budgets** (rendering and performance). Needs F3 and F9; frame time also F12.
Goal: the test world and the budget check. This is T7a and T7b of the test plan. Files: `tools/bigfactory/`. Checks: a deliberate slowdown of 20% is caught, and 10 runs without a change raise no alarm. Done: every measured line in QUALITY has a number from the real code.

**F15 Trips and ledger** (saving and loading). Needs F2 and F7.
Goal: items travel between two servers exactly once, before raids or the extraction map are built on it. Files: `crates/trips/`, `crates/ledger/`. Interfaces: INTERFACES section 8. Checks: the rules in `transfer-proof/` hold for the real programs; 10,000 trips with home, host and ledger killed at random moments, no item copied or lost; an old backup is restored on purpose. Done: a bot carries an item to a second server and back in the fast set. Independent review.

**F14 Gate** (builds and merging). Needs all.
Goal: prove the goal at the top. Checks: the slow set once; an independent review of simulation, networking and saving; interfaces at version 1 frozen. Done: a playable build is with the person. After this all areas start at full capacity.

## What can start before the foundation is finished

The lobby (sign-up, matching, rounds) is not part of the foundation. It is the first task after the gate, together with raids, and needs F15.

Content for all stages, the progress check, the map, art style, duel feel in simple shapes, the extraction map on paper, and the raid rules. None of them touches the crates above. The duel prototype is a test of feel; its code is not carried over, its numbers are.

## Known risks

| Risk | Found out by |
|---|---|
| Flow limits, height and long shafts cost more than guessed | measure at the first version, before content relies on them; the simple version is cheap |
| Duels at 150 ms delay feel bad | the duel prototype, before combat is built |
| The mirror differs between computers | whole numbers only, the hash each second, same-result test on Windows, Mac and Linux before the second simulation feature merges |
| Drawing 85,000 belts is the real limit, not computing them | the engine comparison should test 10,000 machines and their moving items |
