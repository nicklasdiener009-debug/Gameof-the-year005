# Handover: power and liquid machines (2026-12-22, paused)

**Branch** `claude/project-thread-veph0i`, no pull request yet. It sits on the model scripts of pull request 115, which is on main.

**Machines** (ten): horse mill, windmill, water intake, cistern, coal engine, weight tower, oil well, oil engine, great cistern, Blackfire engine. No model is built yet.

**Done:** a design for each in `assets/source/models/fine/power/DESIGN.md`; shared parts in `power/common.py` (pipe ends, couplings, bearings, roof tiles, belt ends) and `power/running.py` (belt movement), looked at once with `power/sample.py`.

**Next, when work goes on:** read "A new machine, from start to handover" in `assets/source/models/README.md` (pull request 148), which brings `parts/machine.py`, `clash.py` and `far.py --surfaces`; use those where `power/common.py` does the same. Then build in this order: horse mill, windmill, water intake, cistern, coal engine. Machines go on once the hearth's style has passed. Pictures for the progress page: entries corner/420 to 439.

**Agreed with other threads**
- No opening of the ten moves; pipes end exactly like `pipe_1`; each engine has one shaft, west.
- The wind has no direction: sails face south. The spring or seep can lie anywhere inside the footprint, so nothing may depend on the exact middle.
- The game gives the cistern's fill (0 to 1). It gives no height for the weight yet; build the moving part anyway.
- Cistern and water intake belong here, not to the models thread.
- Triangles also for large machines: near at most 8 surfaces; level 1 at most 4 surfaces, about 8,000 triangles, never above 12,000; levels 2 and 3 one surface.

**Weak or untested:** the water intake's drive past the well is not solved. `linen` has no scanned surface yet.
