# Handover: combat

**Done:** `crates/combat`: one duel between two fighters with swords. `Duel` decides on the server. `step` with a ghost is for a client that shows its own fighter at once.

**How it hangs together:** `strike.rs` holds the rules (phases, guard, stamina, feet), `contact.rs` moves blades and bodies and finds what they touch, `duel.rs` waits for slow connections, `numbers.rs` reads the balance data.

**In Unreal** (`unreal/Source/FFCombat`): `python3 unreal/make.py duel --out=FOLDER` shows the recorded duel `unreal/Data/duel.txt` with two fighters in armour. The models are in the pack `fighters` (`FF_FIGHTERS`). `Make/fighter_files.py` prepares them, `Make/fighters.py` brings them into Unreal, `Make/test_fighters.py` tests bodies and cloth without Unreal. It compiles; nobody has seen it run in Unreal yet.

**Next:**
1. A place in `docs/plan/INTERFACES.md` for the wishes of a fighter (hand direction, buttons, last step seen) and for the state sent back.
2. `ff-world` starts and ends duels; feet and ground belong to `ff-players`.
3. `ff-client-core` may use `ff-combat` to show the own fighter at once. That needs a line in `tools/ci/dependencies.toml` from its owner.
4. Live fighters in `FFCombat` instead of the recording, once the client core hands on the state of a duel.
5. Axe, fists, colours and armour from the rules area.

**Watch out:** `same_start_same_fight` holds a sum over a whole fight. If you changed a rule or a number on purpose, put in the new one. If you didn't, something else is wrong.

`step` with a ghost may report the same contact in several steps. Whoever plays sparks or sounds on the client counts one strike once.
