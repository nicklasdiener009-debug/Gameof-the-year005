# Handover: rendering and performance (2026-12-22, paused)

**On main:** quality levels, splitters, pipes, tanks, lifts, horses and carts (pull request 129).

**On branch `claude/project-thread-emadv1`, no pull request yet:** doors and gates that move, chest pointer, liquids in pipes and tanks in their content colours, plain pipe cross, parts seen only in some states (traps, bells), see-through glass. The tests of `ff-drawing`, `ff-client-lib` and `test_factory.py` passed before the last merge of main. The whole check has not run green on this head, and nothing of it has run in Unreal.

**Next:**
1. `python3 tools/ci/check.py` on the head (a clean build needs more than 10 minutes here; run it in the background), then open the pull request.
2. Measurements from the MacBook (`costs`, organised by the builds thread): final settings, a budget per area in ms and triangles, and whether 60 pictures a second is reachable.
3. Effects are moving to the fire and smoke thread (`Make/effects.py`). Late-stage machines deliver `states` as in `docs/decisions/rendering.md`; the simulation doesn't send them yet, `Scene::becomes` is ready for it.
