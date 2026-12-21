# Machine and building models

Every model is a short Python file that adds beams, stones, gears and roofs to a `Model`. One command makes all of them again, so a change of style, size or texture reaches every model at once. Nothing comes from outside: shapes and textures are made by these scripts (licence: own).

    pip install -r requirements.txt               Python 3.13, Blender comes with it
    python build.py OUT --content ../../../content/data [--only hearth]     models + the texture sheet
    python look.py picture.jpg hearth --models OUT --godot GODOT             a picture from Godot
    python look.py clip.mp4 hearth --models OUT --godot GODOT --orbit 360    a turning clip with moving parts

`build.py` fails when a model leaves the size in the game data, does not reach a port or has too many triangles.

| File | Holds |
|---|---|
| `kit/textures.py` | the shared texture sheet, 2048 x 4096, 512 pixels a metre, one strip per material |
| `kit/shapes.py` | beams, tubes, rings, arches, gears, bearings, roofs, the signal arm |
| `kit/export.py` | baked shading, .glb export, checks |
| `defs/*.py` | the models |

## What a finished .glb holds

- Metres, origin in the middle of the floor. In the scripts x = east, y = north, z = up. In the file and in Godot east = +X, up = +Y, north = **-Z**. The game data counts z towards the north, so Godot's z is minus the data's z.
- `<id>_lod0` to `<id>_lod3`: up to 25 m, 70 m, 200 m and beyond. At most 12,000 / 2,500 / 400 / 40 triangles for a normal machine, up to twice that for a very large one.
- Moving parts are child nodes with their pivot at the origin and these extras. `turns` = turns per turn of the drive shaft, negative for the other way. `axis` = a direction in the axes of the file.

| motion | extras | position at drive turn t |
|---|---|---|
| spin | axis, turns | angle = 360 x turns x t |
| swing | axis, turns, amplitude (degrees), phase (degrees), even | angle = amplitude x stroke(turns x t + phase / 360) |
| slide | axis, turns, amplitude (metres), phase, even | the same stroke, as a distance along the axis |
| scroll | axis, sign | the surface moves along U; U 1.0 = 4 m |
| signal | axis, side | drawn level = waiting; up = working, down = blocked |

| level | axis, amplitude | how full a store is, 0 to 1, times the amplitude |
| open | axis, amplitude (degrees) | how far a door or lid stands open, 0 to 1, times the amplitude |

- The stroke is heavy: slowly up in the first 68% of a turn, falling until 84%, then at rest. With `even` = true it is 0.5 + 0.5 sin(360 x turn): for parts on a crank or a rigid rod, which must stay together.
- Empty nodes: `port_<id>` (-Z looks outwards), `slot_tool`, `slot_drive`, `slot_mount`, `slot_key_part`, `smoke_1`, `fire_1`, `light_1` (a lamp; at most two).
- The way of the goods: `way_in_1_1`, `way_in_1_2` ... from `port_belt_in_1` to the place where the good changes, then `way_out_1_1` ... to `port_belt_out_1`. The change is out of sight: in the fire, under the hammer, in a hood. Extras: `wait` (goods queue here, .4 m apart), `at` (share of the work time, 0 to 1), `hot` (glow, 0 to 1).
- One material. The pictures are not in the .glb but beside it: `kit_colour`, `kit_normal` (+Y up), `kit_orm` (shade, roughness, metal), `kit_glow`. The strip `ember` glows, the strip `cloth` is pale and takes the team colour. Vertex colour is linear and multiplies the colour.

## Making a new model

Read `defs/hearth.py` first. Then:

1. A new file in `defs/` with `make(m)` and `MODELS = {"id": (make, "id in the data")}`.
2. Keep to the size in the data. Goods arrive in the south and leave in the north, belt surface at 1 m (`m.belt_stub`), shaft centre at 1.5 m in the middle of the west side, passed on to the east side. Pipes connect at 2.5 m.
3. At least the south side is open. You must see goods, gears and work. What moves must work like a real machine: teeth meet, cams touch what they push, ratios fit the number of teeth, nothing passes through anything else.
4. Roof colour shows the kind: `dig` straw (digs or drives), `fire` slate (fire and metal), `wood` green (wood and cloth), `store` clay tile (assembles or stores).
5. Every machine has `m.signal`, visible places for its slots, and its own outline.
6. `m.near(1)` = only in the nearest level, `m.near(2)` = the two nearest. Small shapes drop out by themselves. Write level 3 by hand from two to four boxes and a one-row roof.
7. Look at it from the south-west, the south-east and close to the moving parts, at two positions of the shaft, before calling it done.
