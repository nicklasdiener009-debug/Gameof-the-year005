# Handover: workshop machines (mill, kiln, joiner_bench, weaving_shed, crucible, boiling_vat, cooperage, grand_workshop)

Paused 2026-12-22 on request. Branch `claude/project-thread-71792s`, no pull request yet. It stands on the branch of pull request 115.

- Designs for all eight: `assets/source/models/fine/workshops/DESIGN.md`. Shared shaft, stands, heart and lifted shaft: `fine/workshops/`.
- Scripts are in `fine/<id>/`. All areas of the first four build. Not yet judged strictly, no far levels, no `port_*` or `way_*` marks, no `far_shapes.py`.

| Machine | State | Triangles, full model |
|---|---|---|
| mill | first full version; 10 surfaces (limit 8) | about 550k |
| kiln | all areas; clearances and details open | about 510k |
| joiner_bench | all areas; last looks open | about 880k |
| weaving_shed | all areas; final views open | about 510k |
| crucible, boiling_vat, cooperage, grand_workshop | design only | |

Next, once the hearth's style has passed: cut triangles (target about 350k, near level 100k), strict check beside reference pictures, then the other four. Switch to `parts/machine.py` (pull request 148) for coupling, stand and shaft, and compare the own roofs with `parts/house.py` (branch `claude/project-thread-pyj91j`). The lifted shaft in `workshops/portal.py` is heavy (about 50,000 triangles or more for the two portals before thinning). Model work goes in a pull request of its own, `assets/source/` only.
