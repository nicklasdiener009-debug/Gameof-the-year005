# Sound and music: handover, 2026-12-23

`crates/sound` makes every sound and plays the music. The game plays only part of it. Nobody has judged any of it by ear.

**Where they come from.** Sounds are computed at start from text in `crates/sound/data/` (own work, no recordings). The music's instruments are in `crates/sound/data/instruments/`, FluidR3 GM under MIT (`bell.wav` is our own); each has its entry in `assets/assets.json`. The game must show `NOTICE.txt` there in its credits. The old Godot client's sounds come from `client/game/feel/make_sounds.py`.

**In the game now** (`crates/client-lib/src/sound.rs`): machines with their state and level, belts, footsteps by ground, placing and removing, region, stage, weather, music, refusals, a lost connection, doors, swords, blows, menu clicks, tension during raids, the main menu's and the expeditions' piece, the three extraction maps and houses in them.

**Every event and every own deed** is heard by its name in `data/events.json`: the client core tells them in `Client::happened`. A new event or command needs only its line there, no code here and no note in the C interface.

**Also heard** (2026-12-23): hooves of horses that go and the wheels of carts, a chest that is shut, the places of the big map (town, village, ruin, cave, shrine, wreck, watchtower, old workshop, raid camp, visitor gate), steps in a season's snow, and for the raided team whether a raid was held off.

**Volume** on the settings page: all, machines, people and fighting, weather and surroundings, menus and signals, music.

Under a roof or an upper floor it sounds like a hall: rain on the roof, the land outside quieter. In the cave and the deep rooms of the salt mine it echoes like a cave.

**Still missing**
- Music tension from the danger on an expedition (`Client::danger`, comes with pull request 355).
- The won and lost cues for the raiding team: it is not told what became of its haul.
- Fists, bows, sorcery, alchemy and armour: they belong to whoever puts those fights in the game; the sounds are made.
- What others do without an event (their trades, taking and putting) is not heard.
- Nobody has listened.
