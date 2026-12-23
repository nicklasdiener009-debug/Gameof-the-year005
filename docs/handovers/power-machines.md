# Power and liquid machines: handover (2026-12-22, paused)

Concept work only for now (designs, rough models, pictures); nothing is finished for Unreal yet. No pull request.

## Where it is
Branch `claude/project-thread-veph0i`, folders `assets/source/models/fine/`:
`power/` (shared parts, `DESIGN.md` for all ten), `horse_mill/`, `windmill/`, `water_intake/`, `coal_engine/`,
`cistern/`, `weight_tower/`, `great_cistern/`, `oil_well/`, `oil_engine/`, `great_engine/`.

## State
- All ten have a first shape with named moving nodes and build with `make.py`; each was drawn and looked at.
- Not done: movement never judged on film; no far levels (`far_shapes.py`, `far.py`); no game files;
  final surfaces wait for the hearth's judgement; `tools/ci/check.py` not run.
- `clash.py`: coal engine, windmill, horse mill, water intake (cups and wheel, real), oil well and oil engine
  (pitmans, stills, beams) still report crossings. Blackfire engine: rib and gallery crossings fixed; what it
  reports now are pins in eyes, bearings and gear teeth. Cistern, great cistern, weight tower not checked.
- Full models of the two largest are heavy (Blackfire about 3.6 million triangles) because `make.py` adds points
  to large flat parts; `far.py` has to bring the near level under 150,000.

## Also drawn
`ore_washer/`, `rendering_vat/`, `millpond_wheel/`, `deep_shaft/`: first rough concepts, sizes chosen here, not in
`content/` as far as checked; movement and crossings not checked.

## Later, when models are finished for the game
Fix real crossings (water intake first), then far levels and game files.

## Movement and better tiers (2026-12-22)
- Real crossings fixed in the water intake and oil engine; what `clash.py` still reports was only sampled and looked like
  pins, bearings and gear teeth. Coal engine linkage not looked at closely. Every machine was filmed (2 turns, 24 frames)
  and checked from still frames.
- `power/tiers.py` draws concept pictures of tiers 2 to 5 for all fourteen machines; `power/grow.py` holds what each
  machine gains at each level. Concept only: additions stand roughly in place (not checked for crossings or for fitting
  the machine's footprint in `content/`), and the blue enamel and glass are flat picture-only surfaces.

## Paused: fitting the upgrade parts (2026-12-22)
`power/fit.py` moves or shrinks each added part until it stays in the machine's space and clear of its parts, and
writes `power/fit.json`, which `grow.py` follows. It has finished for the cistern only. Horse mill to great cistern were cut
off by a 200 s time limit (allow 15 minutes or more a machine); the other eight are not run. Parts it could not place are left out,
mostly the domes, ribs and planets that rise above a machine's height. Level pictures not redrawn since. The level
names in `content/data/machines` also differ: horse mill, windmill, cisterns and weight tower have no tiers there, and
the engines have fewer than four.
