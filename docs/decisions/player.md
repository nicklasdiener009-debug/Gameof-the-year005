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

**2026-12-22. Corners let a body slip past.** Who runs into the end of a wall no more than 20 cm deep is led past it, half as fast as they ran, unless they clearly steer the other way. A body is a box, and before this one millimetre of a door frame stopped it dead. Other way: a round body, which is slower to compute exactly in whole numbers and rolls off edges.

**2026-12-22. A ledge of 25 cm also helps in the air.** Before, a jump on stairs ended at the front of the next step. So a jump leads onto things 1.45 m high instead of 1.2 m; the lowest wall for defence is 4 m.

**2026-12-22. Areas, copies and steps back are many small wishes, not one large one.** There is no `PlaceMany` command. `crates/client-core/src/work.rs` holds the plan and sends its pieces as the ordinary wishes for building, a few at a time: a wall after the floor under it, a belt after its machines. So the server checks a pasted factory exactly as it checks a click, a broken line resumes in the middle, and what is out of reach or can't be paid yet is built when the player comes near or has the materials. The price is that a large copy grows over seconds instead of appearing at once, and that other players may build in between. A recipe may now be set from as far away as something can be built (25 m instead of 6 m), because a copied row would otherwise have to be walked along. Taking a machine away already gave its goods back from there.

- A blueprint is a copied section as text (`Section::text`). `Section::row` lays one step of the factory planner: machines side by side, a bus of splitters south of them for each thing they need and of mergers north for each thing they make. Pipes and shafts are laid by hand. Choosing and saving on screen is the menus' part.
