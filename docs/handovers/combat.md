# Handover: combat

**Done:** `crates/combat`: fights with swords between any number of fighters in teams. `Fight` decides on the server; `join` and `leave` are for who comes and goes. `step` with ghosts is for a client that shows its own fighter at once.

**How it hangs together:** `strike.rs` holds the rules (phases, guard, stamina, feet), `contact.rs` moves blades and bodies and finds what they touch, `fight.rs` waits for slow connections, `numbers.rs` reads the balance data, `bytes.rs` saves a whole fight, `place.rs` (`Field`) puts players of the world into a fight and back, `feet.rs` carries bodies over stairs, land and edges and stops them at walls, `walls.rs` stops blades.

**In the world:** `crates/world/src/fights.rs`. `Draw`, `Sheathe` and `Fight` are logged commands. Everybody within 12 m of a drawn sword is in one `Fight` with it, also without a sword (`Fighter::bare`): they walk as always and can be struck. Every 10 steps the groups are made anew with `Fight::gather`, which takes fighters out of old fights with everything under way. Only one thing moves a body in a step: the fight whoever holds a sword, `ff-players` all others. Save section 10; worlds without it have no fights.

**Through the server:** `Swings` and `Fighters` (`crates/protocol/src/fight.rs`), `Health`. `MoveInbox` holds steps on foot and with the sword under one count. `crates/server/src/fights.rs` says what a player is told; tests with two real connections in `crates/server/tests/waits/swords.rs`.

**In the client:** `crates/client-core/src/fights.rs`. The own fighter goes each step at once with `Field::foresee`; the server's word replaces it when they differ by more than nobody can see, and the steps since then are gone through again. Others are drawn a moment ago, with their blades going on at the speed they had. Engines read `FfFrame.fights` and send `FF_DRAW`, `FF_SHEATHE`, `FF_FIGHT`. Tests over bad lines with two real clients: `crates/server/tests/waits/fencing.rs`.

**In Unreal** (`unreal/Source/FFCombat`): `python3 unreal/make.py duel --out=FOLDER` shows the recorded duel `unreal/Data/duel.txt` with two fighters in armour. The models are in the pack `fighters` (`FF_FIGHTERS`). `Make/fighter_files.py` prepares them, `Make/fighters.py` brings them into Unreal, `Make/test_fighters.py` tests bodies and cloth without Unreal. It compiles; nobody has seen it run in Unreal yet.

**Weapons and armour:** longsword, axe, mace, dagger, fists and four makes of armour are numbers in `content/source/fights.json`. Players choose with `Equip` (`World::equip`); the choice is kept in `Fights::gear`, saved in section 15, told to the own client in `Gear` and to others in `Blade`. It is not in a fighter's bytes: whoever reads a fight gives it again (`Fights::read_gear`, `ff_client_core::Fights::wear`). The screen is `crates/menus/src/screens/gear.rs`, opened from the health screen. Armour weight counts only inside a fight.

**Bows and shields:** `draw_bow` in `strike.rs`; `crates/world/src/arrows.rs` flies and judges arrows (save section 19, events `Loosed` and `ArrowStopped`); `client-core/src/swords.rs` flies the picture of them; `FFStandIns.cpp` draws them. In Unreal the weapon is out with F. The Unreal fight and bow code has not been compiled.

**Sorcery:** weapons 7 to 9 are the staves; their numbers are `fight_gale_*`, `fight_frost_*`, `fight_ember_*` and `fight_spell_*`. A staff is readied like a bow (`Rules::readies`), `crates/world/src/spells.rs` lays and bursts the marks (save section 23, events `Chanting`, `SpellAimed`, `SpellBurst`, `SpellBroken`), `FfFights.spells` are the marks to draw. Not judged by a person yet, and the Unreal discs have not been compiled.

**Each weapon's own way:** the last seven numbers of `Weapon` in `numbers.rs`, and `Grab`. What a blow does beyond its wound is `landed` in `strike.rs`; damage from behind is in `damage`; `Rules::grabs` says which thrust no guard stops. How a bow or staff was let go is kept in `spent` (`LOOSED`, `LOOSED_QUICK`, `LOOSED_LONG`). A deep spell is the spell's number plus `DEEP`. Gale and frost over embers: `stirs` in `spells.rs`. The ring for holding on is in `screens/fight.rs`, from `hold_least` and `hold_most` of `FfFights`.

**How it feels:** nothing here changes a rule. `crates/client-core/src/feel.rs` shapes what the player wishes before it goes out: speed builds up and runs out over a few steps, a jump, strike or step aside pressed a moment too early is kept and done when it can be. In Unreal `FFPlayer/Public/FFAim.h` turns the mouse into the eyes and the side of the strike and kicks the camera, `FFPeople/Private/FFHitStop.h` holds both bodies for a moment on a hit and lets the struck one flinch, `FFCombat/FFBlows` draws streaks, glints, sparks, dust and bursts. The sounds of blows are in `crates/client-lib/src/sound.rs`, stamina, strike and result on screen in `crates/menus/src/screens/fight.rs`. `unreal/Tests/feel.cpp` tests the pure parts. A strike is felt when it lands on the own screen: `Fights::touch` in the client gives `FF_TOUCHED`, and the word that follows carries `felt`; whoever plays something for a blow skips it then (test `waits/feels.rs`).

**Next:**
1. Raids and expeditions put their rules into `World::may_hurt`, how long somebody lies there, and who heals.
2. Colours of weapons from the rules area. Gear as goods (`crates/world/src/gear.rs`, save section 28, message `Pieces`) is mended with `Mend` and crosses worlds with its wearer (`crates/world/src/carried.rs`, `add_pieces` in `crates/server/src/rounds.rs`). Spare pieces stay at home.

**Watch out:** A player who comes back gets a new delay from nothing, so the server must limit coming back or keep the old one. Eight fighters take about 0.4 ms a step, sixteen in one crowd under 2, forty 5 to 8 and at worst 18 (a step lasts 16.7). A world has 20 players, so that is enough; skipping pairs that can't touch was tried and gained only 17%.

Whoever leaves can't be hurt any more, so the server must not call `leave` at once when a player drops out in the middle of a fight: keep the fighter standing for a while. All places are within `fight_move_arena_radius` of the middle; a fight in the open world takes its rules from `Field::rules`, which has 190 m. Run fights in the world with `Field::step`: it knows walls, stairs, floors and the land. `feet.rs` follows `walk.rs` of `ff-players`, written twice because areas don't use each other: a change there has to be made here too. Falling does no harm yet.

`same_start_same_fight` holds a sum over a whole fight. If you changed a rule or a number on purpose, put in the new one. If you didn't, something else is wrong.

`step` with a ghost may report the same contact in several steps. Whoever plays sparks or sounds on the client counts one strike once.
