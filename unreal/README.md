# The game in Unreal

Unreal 5.9. It draws the world and takes input; every rule is in the Rust library (`crates/client-core`).
**State: written as text, not compiled yet.**

    python3 unreal/make.py            # models, library, compile, assets
    python3 unreal/make.py play
    python3 unreal/make.py walk --out=FOLDER    # the fixed walk, to film

`make.py` says what each step does. Tests without Unreal: `python3 -m unittest -q test_make` in `unreal/Make`.

## Everything is text

- **Modules** are in `Source/`, one for every area, each with one owner. An area uses only `FFLink`, never another area.
  What an area draws is one actor, named in `Config/DefaultGame.ini`; the main module starts it.
- **Assets** are made by one script per area, `Make/<area>.py` with `make()`, listed in `Make/assets.py`. They go to
  `Content/Made/<Area>` and never into git. Nothing in `Content/Made` is edited by hand.
- **Numbers** to tune are in `Data/`, such as the light and the fixed walk.
- New files start with our own line, not with Epic's. No content from Epic or Fab.

| Module | Holds |
| --- | --- |
| `FactoryFighter` | Starts the game |
| `FFLink` | The Rust library: loaded while running, asked once a frame |
| `FFPlayer` | Input, eyes, building, the fixed walk |
| `FFYard` | The forge yard |
| `FFLook` | Sun, sky, air and picture |
| `FFFactory` | Machines, belts and goods |
| `FFWorld`, `FFWorldEditor` | Land, trees, water |
| `FFMenus` | Screens and the display during play |
| `FFCombat` | Fighting |
| `FFTests` | Tests named `FactoryFighter.*` |

## Directions

X north, Y east, Z up, centimetres, from the middle of the map. A turn in the simulation is the yaw.
`Source/FFLink/Public/FFPlace.h` is the only place that converts.
Our models have x east, y up, z south. `Make/turn.py` turns them before Unreal reads them, so north is +X in every mesh.
