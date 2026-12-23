# Sound and music: handover, 2026-12-23

`crates/sound` makes every sound and plays the music. The game plays only part of it. Nobody has judged any of it by ear.

**Where they come from.** Sounds are computed at start from text in `crates/sound/data/` (own work, no recordings). The music's instruments are in `crates/sound/data/instruments/`, FluidR3 GM under MIT (`bell.wav` is our own); each has its entry in `assets/assets.json`. The game must show `NOTICE.txt` there in its credits. The old Godot client's sounds come from `client/game/feel/make_sounds.py`.

**In the game now** (`crates/client-lib/src/sound.rs`): machines with their state and level, belts, footsteps by ground, placing and removing, region, stage, weather, music, refusals, joining and leaving, items, crafting, unlocks, doors, horses and routes, machine settings and tools, a lost connection, menu clicks, swords (drawn, swung, put away), blows, raid news, tension in the music during raids, and the main menu's piece. Raid news is heard once the client core hands it on as notes (pull request 280).

**Still missing**
- Expedition places and their music: the client is never told it is in one.
- Raid won and raid lost cues: the client is not told who won.
- Weapon and armour: every swing sounds like a sword, everybody steps in cloth (pull request 277 tells both).
- Unreal module `FFSound`: not compiled with these changes; nobody has listened.
