# Text of the land's materials

Owner: world and terrain. Every file is the body of one Custom node, written into its material by `unreal/Make/world.py`. Inputs and extra outputs are named in the first line of a file; `Make/world_parts/shaders.py` reads them from there. `python3 world/unreal/check_shaders.py` compiles them all without Unreal and draws the ground as a picture.

Colours don't stand here but in `world/unreal/regions.json`; they arrive as the lists `DARK`, `LIGHT` and so on in front of each body. Positions are Unreal's: X north, Y east, Z up, in cm.
