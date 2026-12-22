# Handover: raiding and defence

**Done:** the rules and their models (`docs/prototypes/combat-raiding/`), and `crates/raids`: signing up, opening and closing a raid, crossing, breaking walls, what walls eat, pulling out a key part, dropping, saving and carrying it out, protection, the bonus for going out, alarms and defence tools. Its commands and events are in `crates/api`, its numbers in `content/data/balance/raids.json`. The crate is tested by itself.

**In the game** (`crates/world/src/raids.rs`; `crates/server/src/hours.rs` tells the full hour, in UTC, and again when the world runs more than two seconds late): signing up and taking it back, `HourAhead`, `RaidOpens`, `NoRaid`, `RaidCloses`, who counts as active and online, how long a team has played, the end of sign-up and of a raid, all with events for the team and in the save (section 9). While a team is raided nobody changes structures on its land, and from the end of sign-up the bodies of its members stay on its land. Tested with two teams in `crates/world/tests/raids.rs`.

**Raids inside a world** (`crates/world/src/raiders.rs`): the server gives `MatchHere` at the full hour. Raiders walk in, break walls (`Damage`), take goods (`Take` from the raided team's stores goes into the sack) and are home when they walk off the land. `World::may_hurt` says between whom life is lost; who falls or is hit in a fight (`fights.rs`) is told to the raids. Sacks, waiting goods and broken walls are in the save and in the count of all items.

**Needed next**
- The lobby, for raids on other worlds. It takes over from `MatchHere`.
- `Raids::mend` for repairing walls during a raid (see the decisions).
- Walls can't be fed yet, so every wall counts as fed. Every store counts as standing at the base.
- Clients have no notes for raid events yet (`crates/client-core/src/c.rs`).
- The factory: machines with tiers and a place for the key part. It knows neither yet, so nothing can be stolen, and the bonus of `speed_pct` reaches no machine.
- Raids on other worlds: `People::online` has to count members who are away on a raid. A key part that comes back to a machine that is gone or full goes into the team's parcel.
- The trips between worlds.

**What the world must keep to**
- While `parts_locked`, the team's key parts are not put in, taken out, swapped or given away.
- `People::online` includes members who are away on a raid.
- The same visitor has the same `PlayerId` for the whole raid.
- While a team is raided, nobody builds or takes down walls on its land. A wall taken down and built again would be whole at once.
- `fill_sack` only knows a value. The world never lets a key part into a sack.
- Goods in a sack go into the raided team's parcel when the raider is sent home (`SentHome`: died, gone too long, or the raid is over). Only `leave` takes them out.
- `Outcome::Attacked` goes to the raider's home world over the line between the servers, which calls `attacked_there`. It has to arrive before that raid ends at home; sending it twice or late does no harm. Send it until the other server confirms it, or a crash loses it.
- `fill_sack` wants to know whether the store is at the base: any site with a machine that holds a key part raiders may take.
- Alarms: the world calls `notice` when a raider walks through a wire, strikes a wall, or is within reach of geese or a mirror tower with nothing solid between. What comes back goes to the raided team; `across` also over the home line.
- `beat`, `go_home`, `steal` and `steal_false` only start something. A step of the raider calls `stop_pulling`; a hit calls `hit`. The item for `beat` is taken at the start and only after the crate said yes.
- `PlayerCommand::BeatTool` becomes `beat`: the world finds the tool's kind from the structure or machine and the `Trick` from the item (`clapper_felt`, `drowsy_bait` and so on). `UseHomingStone` becomes `go_home`, and an `Alarm` the event `AlarmRang` for the raided team.
- `go_home` only when the raider's team really has a homing stone standing at home.
- A touchstone on a real machine goes to `beat` as `RealHeart`, never to a refusal of the world's own.
- A false heart looks like a real machine to clients, in what they see and in every answer, until `WasFalse` or `ToolBeaten`.
- `WentHome`: the visitor is alive, their sack goes to the raided team's parcel, their trip ends as with `leave`.
- A clockwork guard fights only while `works` says so. Dogs run after `scent`.
- `disconnected` of the old connection comes before `connected` of the new one.

**Open**
- The raider has to learn what came of `beat`, `steal_false` and `go_home` (`ToolBeaten`, `WasFalse`, `WasReal`, `WentHome`). `crates/api` has no event for that yet.
- How dogs and the clockwork guard move and fight.
- The raid model counts on open mines holding little (about a minute of goods for each raider). Measure that in real factories. A smaller sack for stores without a wall is no cure, because it would reward building no wall.
- Fights: feints don't pay, and always striking from one side isn't punished. An honest slow connection still loses often (28 to 38% against a fast one). The cure is matching by connection, which belongs to the lobby and the choice of world.
- Fights of several people: the doorway in the measurements is a rule for the computer fighters, not a real wall. Measure it again once walls stop blades and bodies in the fight code. The entrances the game offers have to be narrow enough for it.
