# The land

- `build_map.py` turns the planning map of 16 m squares (`docs/plan/world-art/map/tools`) into real land: a height every 2 m, rivers with banks and fords, roads, forests, rocks. About 70 seconds; needs `numpy` and `scipy`.
- `shaped.json` holds what is shaped by hand on top of that: the brook and the level yard in the ore valley.
- `pack.py` writes the map pack. The layout is in [crates/terrain/PACK.md](../crates/terrain/PACK.md); `crates/terrain` reads it for the simulation, `client/world/native` for drawing.
- `map.json` names the map everybody uses, by its hash. The pack is 18 MB and stays out of git. Your own build can differ in single centimetres on another processor, so for playing together take the file with that hash.
- `make_test_pack.py` writes the tiny map in the tests of `crates/terrain`.

## Look at it

    python3 world/build_map.py client/world/maps/world.ffmap
    python3 client/world/make_textures.py
    python3 client/tools/build.py
    godot --path client res://world/ride.tscn

The ride follows a road at the speed of a horse. More in `client/world/ride.gd`: another road, standing still, measuring, counting triangles, and a check that the drawn land is the land of the simulation.

    cargo run --release -p ff-terrain --example map_info -- client/world/maps/world.ffmap

The ore valley with the yard: `-- --yard --at=1768,-2026.4 --look=0,3 --height=1.66`.
