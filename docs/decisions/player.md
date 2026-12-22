# Decisions: player and controls

**2026-12-21. The building tool lives in `crates/hands`, not in the engine.** Aiming, the grid, snapping belts to openings and joining floors turn a look into a `PlayerCommand` and a ghost. That is most of the work of a building tool, and this way it survives a change of engine and is tested without one. It may use floating point, because it only makes wishes; the simulation decides.

**2026-12-21. Grid of 50 cm, or 10 cm with a key; turns of 90 degrees.** The sides of a thing lie on the grid, not its middle. On rough land a thing stands on its highest point below, rounded up to a full step, so neighbours end up level.

**2026-12-21. Belts run along the axes with one corner between two clicked points,** leave and reach an opening straight for 1 m, and climb evenly. Either end can be clicked first.

**2026-12-21. Floors join what carries them:** the top of stairs, the top of a wall, or the nearest edge of another floor. Nobody has to count heights.

**2026-12-21. Taking away needs the key held for 0.45 s,** so nothing disappears by accident. Starting value.

**2026-12-21. `client/link` is outside the Cargo workspace,** because Godot's Rust binding takes minutes to compile and the simulation doesn't need it.

**2026-12-22. The Unreal project is text only, in `unreal/`.** C++ modules, one per area, and Python scripts that make every asset. Unreal's own binary files are results and stay out of git, so many can work at once without merging them. Areas don't know each other; the main module starts one actor for each from a list.

**2026-12-22. X north, Y east, Z up in Unreal.** Then a simulation turn is the yaw, nothing is mirrored, and the landscape splits its squares as the simulation does. Our models are turned before Unreal imports them, not in every place that uses them.

**2026-12-22. The Rust library is loaded while running, not linked.** The project compiles without it, and an old library gives a clear message.
