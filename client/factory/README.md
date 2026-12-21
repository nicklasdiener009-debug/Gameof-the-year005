# Factory drawing

Draws machines, belts with their goods, shafts, fire, smoke and light. `rust/view` holds the drawing itself, `rust/node` the node for the engine, `rust/bench` a benchmark on the 40,000 machine test factory.

    client/factory/rust/build.sh                                      # builds bin/ (add `mac` for Apple Silicon)
    python3 client/factory/rust/bench/collect.py <models> client/factory/kit   # copies the models with their import settings

`yard.gd` (scene `test.tscn`) shows all of it:

    var f := ClassDB.instantiate("FactoryDrawing")   # a Node3D
    f.load_models("res://factory/kit")               # "" or what is wrong
    f.machine(model, position, turn)                 # a number, with its fire, smoke and light
    f.belt(points, metres per second, item, goods per metre)   # a number; round corners, legs to the ground
    f.shaft(from, to)
    f.build()                                        # once at the end, and again after changes
    f.set_machine(number, "running" | "waiting" | "blocked" | "no_power")
    f.set_belt(number, moving)
    f.mesh(model)                                    # for previews
    f.near, f.middle, f.far, f.lights                # set before build()

`graphics.gd` (`Graphics`, a Node) sets sun, sky and picture quality, and draws fewer pixels when the graphics chip needs too long.

For an exported game, add `factory/kit/*.glb` to the files that are included.

## What the measurements prove

The machines we test on have no graphics chip. They show time per frame on the processor, draw calls, triangles and whether the picture is right. They say nothing about frames per second on a MacBook or a gaming PC.
