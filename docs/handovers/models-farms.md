# Handover: farm and storage buildings (2026-12-22, evening)

Branch `claude/project-thread-pyj91j`, holds the branch of pull request 148. No pull request yet. The person wants concepts now (designs, rough models, pictures); nothing is finished for Unreal until they say so.

**Built as rough models, pictured:** all twelve buildings of `FARMS_AND_STORES.md`, plus treadwheel_crane and glasshouse (`fine/<id>/`). Sizes and openings of the last two are our own proposal; `content/data` has none yet.

**Far versions within the limits:** storehouse, wall_store, foresters_lodge, farmstead, pasture, cart_stop, expedition_gate, goose_pen (helper `fine/farmfar/`). The goose pen's were made before its door frames were stood upright.

**Also:** concept sheet of decoration pieces in `fine/decor/` (signs, lamps, walkways) and `decor/more.py` (banner, fences, greenery, seats, cart). Glasshouse panes use surface `glass`, which `make.py` does not know yet: ask its owner for a clear material.

**Films:** every building with movement was filmed once (32 pictures, project files `models/farm/films/`).

**Still open:** clash check read and the real crossings repaired (what `clash.py` still lists is axles, gears, belt ends, hinges, water and a few brushes of the gate blades and rail hoist), no judging, no game files. Market hall, rail station and river dock have 1.3 to 2.7 million triangles.

**Notes:** remove old `.blend` files of renamed areas before `far.py`. Roof faces in far shapes need `lift`. At most 8 surfaces: lantern adds `fire` and `lime`, sacks add `linen`. `pointed_frame_flat` lies flat unless placed with `X90`.
