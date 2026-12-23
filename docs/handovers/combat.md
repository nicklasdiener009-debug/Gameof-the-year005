# Handover: combat

**Done:** `crates/combat`: fights with swords between any number of fighters in teams. `Fight` decides on the server; `join` and `leave` are for who comes and goes. `step` with ghosts is for a client that shows its own fighter at once.

**How it hangs together:** `strike.rs` holds the rules (phases, guard, stamina, feet), `contact.rs` moves blades and bodies and finds what they touch, `fight.rs` waits for slow connections, `numbers.rs` reads the balance data, `bytes.rs` saves a whole fight, `place.rs` (`Field`) puts players of the world into a fight and back, `feet.rs` carries bodies over stairs, land and edges and stops them at walls, `walls.rs` stops blades.

**In the world:** `crates/world/src/fights.rs`. `Draw`, `Sheathe` and `Fight` are logged commands. Everybody within 12 m of a drawn sword is in one `Fight` with it, also without a sword (`Fighter::bare`): they walk as always and can be struck. Every 10 steps the groups are made anew with `Fight::gather`, which takes fighters out of old fights with everything under way. Only one thing moves a body in a step: the fight whoever holds a sword, `ff-players` all others. Save section 10; worlds without it have no fights.

**Through the server:** `Swings` and `Fighters` (`crates/protocol/src/fight.rs`), `Health`. `MoveInbox` holds steps on foot and with the sword under one count. `crates/server/src/fights.rs` says what a player is told; tests with two real connections in `crates/server/tests/waits/swords.rs`.

**In the client:** `crates/client-core/src/fights.rs`. The own fighter goes each step at once with `Field::foresee`; the server's word replaces it when they differ by more than nobody can see, and the steps since then are gone through again. Others are drawn a moment ago, with their blades going on at the speed they had. Engines read `FfFrame.fights` and send `FF_DRAW`, `FF_SHEATHE`, `FF_FIGHT`. Tests over bad lines with two real clients: `crates/server/tests/waits/fencing.rs`.

**In Unreal** (`unreal/Source/FFCombat`): `python3 unreal/make.py duel --out=FOLDER` shows the recorded duel `unreal/Data/duel.txt` with two fighters in armour. The models are in the pack `fighters` (`FF_FIGHTERS`). `Make/fighter_files.py` prepares them, `Make/fighters.py` brings them into Unreal, `Make/test_fighters.py` tests bodies and cloth without Unreal. It compiles; nobody has seen it run in Unreal yet.

**Weapons and armour:** longsword, axe, mace, dagger, fists and four makes of armour are numbers in `content/source/fights.json`; `numbers.rs` reads them and `Fight::arm` puts `Gear` on a fighter. Nothing calls `arm` outside tests yet, so everybody in the world has the longsword and work clothes. Whoever wires it (depth task 5) has to give gear again to every fight read from bytes and to every newcomer, on server and client: it is not in the bytes, and their sums don't show a difference. Armour weight counts only inside a fight, not for a fighter who walks with the sword put away. Dagger and fists almost never beat a longsword; tune them with grappling.

**Next:**
1. Raids and expeditions put their rules into `World::may_hurt`, how long somebody lies there, and who heals.
2. Live fighters in `FFCombat` instead of the recording, from `FfFrame.fights`.
3. Choosing and saving gear (above), then colours of weapons from the rules area.

**Watch out:** A player who comes back gets a new delay from nothing, so the server must limit coming back or keep the old one. Eight fighters take about 0.4 ms a step, sixteen in one crowd under 2, forty 5 to 8 and at worst 18 (a step lasts 16.7). A world has 20 players, so that is enough; skipping pairs that can't touch was tried and gained only 17%.

Whoever leaves can't be hurt any more, so the server must not call `leave` at once when a player drops out in the middle of a fight: keep the fighter standing for a while. All places are within `fight_move_arena_radius` of the middle; a fight in the open world takes its rules from `Field::rules`, which has 190 m. Run fights in the world with `Field::step`: it knows walls, stairs, floors and the land. `feet.rs` follows `walk.rs` of `ff-players`, written twice because areas don't use each other: a change there has to be made here too. Falling does no harm yet.

`same_start_same_fight` holds a sum over a whole fight. If you changed a rule or a number on purpose, put in the new one. If you didn't, something else is wrong.

`step` with a ghost may report the same contact in several steps. Whoever plays sparks or sounds on the client counts one strike once.
