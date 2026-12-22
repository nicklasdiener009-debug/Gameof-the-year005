# Handover: power and liquid machines (2026-12-22)

**Branch** `claude/project-thread-veph0i`, no pull request yet. It sits on the model scripts of pull request 115, which is on main.

**Machines** (ten): horse mill, windmill, water intake, coal engine and cistern build and are drawn (pictures on the progress page, corner/420 to 424). Weight tower, oil well, oil engine, great cistern and Blackfire engine are not started.

**Next, in this order**
1. `clash.py` on the first four: water cups cross the wheel, its guides and fixed parts; some coal engine links cross (check pin eyes first, which are meant to cross). Horse mill and windmill pairs look like bearings, not checked one by one.
2. The other five from `fine/power/DESIGN.md`.
3. `far_shapes.py` and game files for all. Final surfaces wait for the hearth.

**Agreed with other threads**
- No opening of the ten moves; pipes end exactly like `pipe_1`; each engine has one shaft, west.
- The wind has no direction: sails face south. The spring or seep can lie anywhere inside the footprint, so nothing may depend on the exact middle.
- The game gives the cistern's fill (0 to 1). It gives no height for the weight yet; build the moving part anyway.
- Cistern and water intake belong here, not to the models thread.
- Triangles also for large machines: near at most 8 surfaces; level 1 at most 4 surfaces, about 8,000 triangles, never above 12,000; levels 2 and 3 one surface.

**Weak or untested:** movement of all five is not judged by eye yet. `linen` has no scanned surface yet.
