# client/ — the Godot project

Godot 4.8. `client/` is the project root, so paths look like `res://factory/...`.

| Folder | Owner | Start scene | Try it with |
|---|---|---|---|
| `game/`, `tools/`, `main.tscn`, `project.godot` | player and controls | `main.tscn` | `godot --path client` |
| `factory/` | rendering and performance | `factory/factory.tscn` | `res://factory/test.tscn` |
| `world/` | world and terrain | `world/world.tscn` | `res://world/test.tscn` |
| `ui/` | UI | `ui/ui_root.tscn` | `res://ui/test.tscn` |

- **`Core`** (autoload, `game/core.gd`) is the only door to the game. Read `Core.frame`, listen to `Core.updated(frame)`, and call its functions to wish for something. What a frame holds is written in `game/core_frame.gd`. Need more in it? Ask player and controls.
- **Behind it** sits the Rust library `link/`: `python3 client/tools/build.py` builds it and every other library of the client into `client/bin/`. Without it the project still opens, with an empty land. It holds `crates/hands` (aiming, snapping, ghost) and, until the client core is ready, the stand-in in `tools/standin/`.
- **`main.gd` draws plain boxes** for land and buildings until your scene does it. Say so with a variable `draws_land` (world) or `draws_things` (factory) on your root node.
- **Play it by itself:** `godot --headless --fixed-fps 60 --path client res://game/demo.tscn` walks, builds and takes away with the real keys, and ends with exit code 1 on a mistake.
- **No game rule here.** No price, speed, recipe or limit, no reading of the content folder, no engine physics or engine multiplayer. `tools/ci/check.py engine` looks for them.
- **Space:** the simulation has z to the north, Godot to the south, and turns go the other way. Only `game/space.gd` converts. Everything in a frame is already converted.
- **Models look north**, which is -z in Godot, and stand with the middle of their floor at 0, 0, 0.
- **Test scenes** use `game/test_stage.tscn`: light, a floor of 1 m squares, a flying camera. While filming, the camera circles.
- **Films without a screen:** `python3 client/tools/film.py res://factory/test.tscn out.mp4 --seconds 6`, or `out.png` for one picture. `--slow` uses the full renderer. Must work in both, because the full one is what players see.
- **Keys** are actions in `project.godot`. Use the action's name, never a key. Need a new one? Ask.
- Every variable has a type; untyped ones give a warning.

## The forge yard and its walk

The main scene opens the forge yard. Its models are built by scripts first: see `yard/README.md`,
which also says how to film the fixed walk (`res://game/walk.tscn`). Tests use the bare test land.
