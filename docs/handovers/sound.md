# Sound and music: handover, 2026-12-23

`crates/sound` makes every sound and plays the music. The game plays only part of it. Nobody has judged any of it by ear.

**Where they come from.** Sounds are computed at start from text in `crates/sound/data/` (own work, no recordings). The music's instruments are in `crates/sound/data/instruments/`, FluidR3 GM under MIT (`bell.wav` is our own); each has its entry in `assets/assets.json`. The game must show `NOTICE.txt` there in its credits. The old Godot client's sounds come from `client/game/feel/make_sounds.py`.

**In the game now** (`crates/client-lib/src/sound.rs`): machines with their state and level, belts, footsteps by ground, placing and removing, region, stage, weather, music, refusals, a lost connection, doors, swords, blows, menu clicks, tension during raids, the main menu's and the expeditions' piece, the three extraction maps and houses in them.

**Every event and every own deed** is heard by its name in `data/events.json`: the client core tells them in `Client::happened`. A new event or command needs only its line there, no code here and no note in the C interface.

**Also heard** (2026-12-23): hooves of horses that go and the wheels of carts, a chest that is shut, the places of the big map (town, village, ruin, cave, shrine, wreck, watchtower, old workshop, raid camp, visitor gate), steps in a season's snow, and for the raided team whether a raid was held off.

**Volume** on the settings page: all, machines, people and fighting, weather and surroundings, menus and signals, music.

Under a roof or an upper floor it sounds like a hall: rain on the roof, the land outside quieter. In the cave and the deep rooms of the salt mine it echoes like a cave.

**Worked out from places and times** (`crates/client-lib/src/sound/alive.rs`): the own heart below 35% life, searching an old machine, steps, calls and the fall of deer, boar and hares, arrows of others that pass within 8 m, thunder in a storm (from the tick, the same for everybody), the bell at 5, 2 and 1 minute before an expedition ends or a raid starts, the last ten seconds, exits that open, chat and pointing of teammates, and others at a chest.

**By material and kind:** wood, stone, iron, machines and lines are built and removed with sounds of their own; gathering has a pick, axe, shovel, sickle, shears or scoop by the nearest deposit; carts, rail carts and barges differ; portcullis and stone door are heavy.

**Screens** name their sound themselves (`Want::Sound("Screen.Map")`), `ff_sound_play` takes such event names, and `events.json` says what is heard. The engine no longer plays one of its own.

**Winter:** `warm` in `lands.json` marks what is gone under snow.

**Still missing**
- A raiding team hears the cue of a haul when the player leaves with something in the sack; whether the whole raid paid is not told.
- Crossbow, alchemy and snares of fighters: the sounds are made, the fights are not in the game.
- Pipes are heard when they hold something, because the client is not told whether it flows.
- Thunder has no lightning to go with it.
- The change in `FFGameMode.cpp` was not compiled where it was written.
- Nobody has listened; everything is measured only.
