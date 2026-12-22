# Factory drawing

Draws machines, belts with their goods, shafts, fire, smoke and light. `rust/view` holds the drawing itself, `rust/node` the node for the engine, `rust/bench` a benchmark on the 40,000 machine test factory.

    client/factory/rust/build.sh                                      # builds bin/ (add `mac` for Apple Silicon)
    python3 client/factory/rust/bench/collect.py <models> client/factory/kit   # copies the models with their import settings

`yard.gd` (scene `test.tscn`) shows all of it:

    var f := ClassDB.instantiate("FactoryDrawing")   # a Node3D
    f.load_models("res://factory/kit")               # "" or what is wrong
    f.machine(model, position, turn)                 # a number, with its fire, smoke and light
    f.belt(points, metres per second, item, goods per metre, [ground height at each point])   # a number
    f.shaft(from, to)                                # a number; f.pipe(from, to) counts along
    f.remove(number), f.remove_belt(number), f.remove_shaft(number)   # gone at the next build()
    f.clear()                                        # forgets what was placed, keeps the models
    f.build()                                        # once at the end, and again after changes
    f.work(number, seconds, [taken per opening], [given per opening])   # otherwise 2 seconds, one of each
    f.set_machine(number, "running" | "waiting" | "blocked" | "no_power")
    f.set_belt(number, moving)
    f.settle(number, delay)                          # after build(): hangs, then falls into place
    f.lift(number)                                   # up and away
    f.mesh(model)                                    # for previews
    f.near, f.middle, f.far, f.lights                # set before build()

Goods run by themselves until the client core drives them: belts queue, and a machine takes goods from the belt that ends at its opening, works, and gives the product to the belt that begins at its other opening. Machines wait or block by themselves. `goods per metre` counts for belts that don't start at a machine.

`graphics.gd` (`Graphics`, a Node) sets sun, sky and picture quality, and draws fewer pixels when the graphics chip needs too long.

Belts get round corners, and legs down to `f.ground` or to the heights you give. `build()` after a change keeps every number, movement and good.

For an exported game, add `factory/kit/*.glb` to the files that are included.

## What the measurements prove

The machines we test on have no graphics chip. They show time per frame on the processor, draw calls, triangles and whether the picture is right. They say nothing about frames per second on a MacBook or a gaming PC.
