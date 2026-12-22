# Handover: raiding and defence

**Done:** the rules and their models (`docs/prototypes/combat-raiding/`), and `crates/raids`: signing up, opening and closing a raid, crossing, breaking walls, what walls eat, pulling out a key part, dropping, saving and carrying it out, protection, the bonus for going out. Its commands and events are in `crates/api`, its numbers in `content/data/balance/raids.json`. The crate is tested by itself; the game does not call it yet.

**Needed before players can raid**
- The world: asks this crate, checks reach, carries out every `Outcome`. A key part that comes back to a machine that is gone or full goes into the team's parcel.
- The lobby and the trips between worlds.

**What the world must keep to**
- While `parts_locked`, the team's key parts are not put in, taken out, swapped or given away.
- `People::online` includes members who are away on a raid.
- The same visitor has the same `PlayerId` for the whole raid.
- `disconnected` of the old connection comes before `connected` of the new one.

**Open**
- Alarms and the other defence tools: only their limit per site is here.
- Stores outside a wall need a much smaller sack limit than stores behind one. The model counts on it, the crate has one limit for both.
- Fights: faked steady delay pays (60%), feints don't, and always striking from one side isn't punished.
- Fights of several people and carried-over wounds are guesses in the raid model.
