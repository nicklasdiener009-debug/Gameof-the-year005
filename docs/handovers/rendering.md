# Handover: rendering and performance (2026-12-22, paused: gameplay first, visuals later)

**On main:** quality levels, splitters, pipes, tanks, lifts, horses and carts (pull request 129); doors and gates, chest pointer, liquids, pipe cross, parts seen only in some states, see-through glass (pull request 169). The last has not run in Unreal.

**Open, when visuals are taken up again:**
1. Run it all in Unreal.
2. Measurements from the MacBook (`costs --levels` for yard, brook, factory): final settings, a budget per area in ms and triangles, and whether 60 pictures a second is reachable. So far about 44 to 73 ms at best settings, 28 to 31 ms with `--fast`.
3. The simulation doesn't send the states of traps and bells yet; `Scene::becomes` is ready for them.
