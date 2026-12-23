# Handover: workshop machines (mill, kiln, joiner_bench, weaving_shed, crucible, boiling_vat, cooperage, grand_workshop)

Branch `claude/project-thread-71792s`, no pull request yet. It stands on the branch of pull request 115.

- Designs for all eight: `assets/source/models/fine/workshops/DESIGN.md`. Shared shaft, stands, heart and lifted shaft: `fine/workshops/`.
- Scripts are in `fine/<id>/`. All areas of the first six build.

| Machine | State | Triangles, full model |
|---|---|---|
| mill | work clearer after a strict look; 10 surfaces (limit 8) | about 470k |
| kiln | open front, ram and fire door; ram looks thin | about 385k |
| joiner_bench | arms, saw, finished piece added | about 385k |
| weaving_shed | loom brought forward; shuttle hard to see | about 415k |
| crucible | first version, not judged; lift flights graze at foot and head | about 215k |
| boiling_vat | first version, not judged; about 15 surfaces (limit 8) | about 335k |
| cooperage, grand_workshop, charcoal_clamp, tunnel_oven, waste_heat_forge | rough concept (`concept.py`), no movement or checks | |

No `far_shapes.py` or `way_*` / `port_*` marks yet. Paused 2026-12-22 (second pause): gameplay comes first, visuals later.

Also concepts: upgrade tiers (`fine/upgrades/`, mill in four tiers, the others at Star) and the weapon and armour smithy props (`fine/smithy/`). Each machine has its own add-ons; `upgrades/check.py` asserts they stay inside its size (all pass). Open there: the tiers were made bolder (the millstone hides much of the mill's Star roof, the kiln reads subtler); touches with still parts are counted, not judged. Some base models are themselves a few cm over size (cooperage and grand workshop up to 9 cm).

Concepts only for now: nothing is finished for Unreal yet. Next: judge the concepts, then movement and detail when asked. Switch to `parts/machine.py` (pull request 148) for coupling, stand and shaft, and compare the own roofs with `parts/house.py` (branch `claude/project-thread-pyj91j`). The lifted shaft in `workshops/portal.py` is heavy. Model work goes in a pull request of its own, `assets/source/` only.

2026-12-23: all eight work in the game with plain stand-ins; `crates/server/tests/workshops.rs` shows it with two players (pull request 241). The recipes with liquids or their own drive power run too: all of them in `crates/factory/tests/workshops.rs`, and each machine with two players, a shaft and a pipe in the server test.
