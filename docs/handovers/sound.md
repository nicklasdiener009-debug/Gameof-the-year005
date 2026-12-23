# Sound and music: handover for hooking it into the game, 2026-12-22

`crates/sound` makes every sound and plays the music. The game plays only part of it. Nobody has judged any of it by ear.

**Where they come from.** Sounds are computed at start from text in `crates/sound/data/` (own work, no recordings). The music's instruments are in `crates/sound/data/instruments/`, FluidR3 GM under MIT (`bell.wav` is our own); each has its entry in `assets/assets.json`. The game must show `NOTICE.txt` there in its credits. The old Godot client's sounds come from `client/game/feel/make_sounds.py`.

**In the game now** (`crates/client-lib/src/sound.rs`): machines and their state, belts, footsteps by ground, water, wind, night, placing and removing.

**Still to hook up**
- `Ear::land` (region by `home_of` + 1; 6 and up are places outside the home land) and `Ear::rain`.
- `Speaker::band` and `Post::music` with stage, region, night, scene and cue; a music volume setting.
- `Machine::level` from the machine's tier; `Walker::armour`.
- Game events: `data/events.json` names the sound for each; nothing reads it yet.
- Fighting styles, world events (`event_*`) and weather from `crates/weather` (seed 0).
- Unreal: module `FFSound`; not compiled or heard with any of the above.

A first version of region, stage, rain and music in `client-lib` is in the project's shared folder, `sound/sound-next.bundle`.

**Paused 2026-12-22** so work on the playable game goes faster. Nothing is half done; the next step is the hookup above.
