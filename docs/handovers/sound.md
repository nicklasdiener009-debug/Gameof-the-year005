# Sound and music: handover, 2026-12-23

`crates/sound` makes every sound and plays the music. The game plays only part of it. Nobody has judged any of it by ear.

**Where they come from.** Sounds are computed at start from text in `crates/sound/data/` (own work, no recordings). The music's instruments are in `crates/sound/data/instruments/`, FluidR3 GM under MIT (`bell.wav` is our own); each has its entry in `assets/assets.json`. The game must show `NOTICE.txt` there in its credits. The old Godot client's sounds come from `client/game/feel/make_sounds.py`.

**In the game now** (`crates/client-lib/src/sound.rs`): machines with their state and level, belts, footsteps by ground, placing and removing, region, stage, weather, music, refusals, a lost connection, doors, swords, blows, menu clicks, tension during raids, the main menu's and the expeditions' piece, the three extraction maps and houses in them.

**Every event and every own deed** is heard by its name in `data/events.json`: the client core tells them in `Client::happened`. A new event or command needs only its line there, no code here and no note in the C interface.

**Still missing**
- Raid won and raid lost cues: the client is not told who won.
- Weapon and armour: every swing sounds like a sword, everybody steps in cloth (pull request 277 tells both).
- What others do without an event (their trades, taking and putting) is not heard.
- Unreal module `FFSound`: not compiled with these changes; nobody has listened.
