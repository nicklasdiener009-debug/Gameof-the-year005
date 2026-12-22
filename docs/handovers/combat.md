# Handover: combat

**Done:** `crates/combat`: fights with swords between any number of fighters in teams. `Fight` decides on the server; `join` and `leave` are for who comes and goes. `step` with ghosts is for a client that shows its own fighter at once.

**How it hangs together:** `strike.rs` holds the rules (phases, guard, stamina, feet), `contact.rs` moves blades and bodies and finds what they touch, `fight.rs` waits for slow connections, `numbers.rs` reads the balance data.

**Next:**
1. A place in `docs/plan/INTERFACES.md` for the wishes of a fighter (hand direction, buttons, last step seen) and for the state sent back.
2. `ff-world` starts and ends fights; feet and ground belong to `ff-players`.
3. `ff-client-core` may use `ff-combat` to show the own fighter at once. That needs a line in `tools/ci/dependencies.toml` from its owner.
4. Axe, fists, colours and armour from the rules area.

**Watch out:** Whoever leaves can't be hurt any more, so the server must not call `leave` at once when a player drops out in the middle of a fight: keep the fighter standing for a while. All places are within `fight_move_arena_radius` of the middle; for a fight in the open world that limit has to go.

`same_start_same_fight` holds a sum over a whole fight. If you changed a rule or a number on purpose, put in the new one. If you didn't, something else is wrong.

`step` with a ghost may report the same contact in several steps. Whoever plays sparks or sounds on the client counts one strike once.
