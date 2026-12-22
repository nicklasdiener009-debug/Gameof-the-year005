# Power and liquid machines: handover (2026-12-22, paused)

Paused: gameplay comes first, visuals later. No pull request yet.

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

## Next, when work resumes
1. Fix real crossings (water intake first), then far levels and game files.
2. After that, new machines from the depth design: ore washer, rendering vat, millpond wheel, deep shaft.
