# Sound and music: handover for hooking it into the game, 2026-12-22

`crates/sound` makes every sound and plays the music. The game plays only part of it. Nobody has judged any of it by ear.

**Where they come from.** Sounds are computed at start from text in `crates/sound/data/` (own work, no recordings). The music's instruments are in `crates/sound/data/instruments/`, FluidR3 GM under MIT (`bell.wav` is our own); each has its entry in `assets/assets.json`. The game must show `NOTICE.txt` there in its credits. The old Godot client's sounds come from `client/game/feel/make_sounds.py`.

**In the game now** (`crates/client-lib/src/sound.rs`): machines with their state and level, belts, footsteps by ground, placing and removing, region, stage, weather, music, refusals, joining and leaving, items, crafting, unlocks, doors, horses and routes, machine settings and tools, a lost connection.

**Still missing**
- Fights and raids: `client-core` drops those events, so no fight sounds from them and no raid music.
- Expedition places: the client is never told it is in one.
- Main menu music and menu clicks: no hook from the menus.
- Putting and taking, armour weight (`Walker::armour`).
- Unreal module `FFSound`: not compiled with these changes; nobody has listened.
