# Decisions: rendering and performance

Made by the rendering thread. None of these is a decision of the person.

**2026-12-21, everything that moves is moved by the graphics chip.** The processor sends a machine's speed once when it changes. Goods are sent once per 50 ms tick and only within 60 to 90 m; further away they are painted on the belt. Other way: one engine node per machine, which stops being smooth at a few thousand.

**2026-12-21, first budget for a MacBook Air M5, estimates until it is measured there:** 13.5 ms per picture on the graphics chip, 1 ms per picture and 3 ms per tick on the processor for the factory, 2 million triangles, 1,000 draw calls, 32 lights without shadows.

**2026-12-21, the picture adapts by itself.** `Graphics` measures the time of the graphics chip. When that is too long it lowers the number of pixels first, then ambient shade, shadows and edge smoothing. Reason: nobody has measured the detailed look on a real chip yet.

**2026-12-21, machines move with weight.** Parts rise slowly, fall by their own weight and rest. A stalled machine sags above its openings, so belts and shafts still fit. Goods drop onto the belt without a bounce.

**2026-12-21, goods run on inside machines.** The simulation only counts what lies in a machine's stores and how far its work is; the drawing derives every place from that and from marks in the model (`way_in_1_1`, `way_out_1_1`). So no good appears or vanishes in the open, and a jam or a missing input is visible. Other way: an animation per machine, which would not follow the real state.

**2026-12-22, how Unreal draws the factory.** Everything that can be worked out without an engine is in `crates/drawing` (Rust, tested); the module `FFFactory` only copies its lists into instanced static meshes. Machines and belts stand still for the processor: their material moves them from four numbers per copy (World Position Offset), and each corner knows its part's pivot, axis and kind of movement from texture coordinates 3 to 6, baked by `unreal/Make/factory_parts/bake.py`. Goods are updated together once per picture, with their places in the picture before, so that they leave no smear. Rejected: an actor per machine, updating copies one by one (very slow in 5.7 with collision), and Unreal's Mass framework, which measured slower than one shared update in [a forum test with 20,000 moving copies](https://forums.unrealengine.com/t/profiling-mass-representation-native-ism-vs-bulk-ism-updates-vs-ndc/2844794) (9.3 against 5.9 ms). Niagara measured faster still (4.1 ms) and is the next step if goods cost too much.

**2026-12-22, settings for a 16 GB Mac.** Epic lists Nanite and virtual shadow maps on Mac as beta in 5.9 ([requirements](https://dev.epicgames.com/documentation/unreal-engine/macos-development-requirements-for-unreal-engine)), so our models keep their own four levels, chosen per copy on the graphics chip, with ordinary shadow maps, no ray tracing and Lumen's cheap level. First guesses; to be measured on the MacBook with `-FFFactorySample`.

**2026-12-22, belts stand on legs.** Every 3 m, wherever a belt hangs more than 0.4 m above the ground and is not nearly upright. `Scene::stand_line` asks its caller for the height of the ground, because the drawing crate knows no land. A leg is made for a belt 1 m up and is stretched to its height. Pieces of belts now touch: the finished model ends 1.4 cm short on both sides, and `bake.py` closes that for everything that is laid piece by piece.

**2026-12-22, virtual shadow maps on.** Replaces the ordinary shadow maps of the paragraph on a 16 GB Mac. Measured on a MacBook Air M5 with `make.py costs`: a picture of the forge yard took 41 and 36 ms instead of about 60 and 54 (two views, nearly empty battery, normal settings drifting between 43 and 62 ms). By the brook ordinary shadow maps took 287 of 508 ms, because Nanite drew every leaf and blade into them; with virtual ones and higher settings otherwise, the whole picture took 98 ms. Still open: what they cost with thousands of moving machines, which are drawn into them anew for every picture.

**2026-12-22, settings are compared while walking.** The eye moves to the side, 2.5 cm with every picture, not while it stands still. Thin bars flicker and moving goods smear only when something moves, and the newer shadows keep much of the last picture, so standing still makes them look cheaper than they are in play. The same comparison can be run on a set of new models before they are in the game (`make.py costs --place=stage --job=FOLDER --compare`).

**2026-12-22, plain pieces for what has no model yet.** The running game lets people build 27 machines, 12 structures and some transports of the first two stages, and one machine has a finished model. Everything else would be invisible. `unreal/Make/factory_parts/standin.py` makes a plain piece for each from its size and openings in `content/data`, with four levels like a finished model, and seven shapes for all products on belts. A finished model with the same id replaces its piece by being there. Later stages get none, so that nobody takes the pieces for the look of the game; what lacks a model is told once in the log.

**2026-12-22, a draft of what each part of a picture may cost** is in [DRAWING.md](../plan/DRAWING.md).
