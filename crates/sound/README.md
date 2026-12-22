# Sound

What a player hears, without an engine. The plan is [SOUND.md](../../docs/plan/world-art/SOUND.md).

- `data/sounds.json`: every sound as text. `src/synth.rs` makes the samples from it when the game starts, in about a second. Own work, no recordings. Layers: `ring` (pitch, seconds, loudness), `noise`, `grains`, `whoosh`, `creak`; `level` in decibels.
- `data/machines.json`: the bed and the strikes of each machine, in turns of its drive shaft; 24 turns are a round, as in `motion.hlsl`. Whatever falls lands at 0.84 of its stroke. Also the ground kinds by their number, and how far steps carry on each.
- `src/ear.rs` decides once a picture what is heard. `src/mixer.rs` mixes on the thread of the sound card. `src/desk.rs` stands between them, and neither waits for the other.

At most 48 sounds at once: 16 strikes of machines, 14 of people, 4 others, 14 beds. The 24 nearest machines sound by themselves, all others as one murmur.

`cargo run --release -p ff-sound --example hear -- walk.wav` writes 40 seconds of a walk through a yard, and measures the cost with 40,000 machines.

Unreal gets it through `crates/client-lib` (`ff_sound_open` and on), and `unreal/Source/FFSound` plays it.
