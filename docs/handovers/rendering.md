# Handover: rendering and performance (2026-12-23)

**Merged:** drawing of factories with pipes, tanks, lifts, doors, chests, part states and glass; stand-ins for the planned machines; machine speed and upper floors; rail carts and barges; only near things are drawn (600 m belts, 1,200 m everything); other players show what they do, hold and wear; a draft budget for the 2 km extraction map (`docs/plan/DRAWING.md`).

**In review:** pull request 235, the game smooths edges the older, cheaper way.

**Others do it:** live fighters in Unreal belong to the characters thread. `FFOthers` must not draw a player twice once it does.

**Open, newest first:**
1. Raid things on screen with stand-ins (walls breaking, carried key part, warnings). Raid events are in `crates/api/src/event.rs`; check what of them reaches the client (`crates/client-core/include/ff_client.h`) once pull requests 211 and 213 are merged.
2. Frame time: Unreal's clouds cost 10 to 12 ms (area look, own sky in pull request 75). Then measure again on the MacBook (`costs --levels` for yard, brook, factory).
3. The player shapes and recent drawing changes have never been seen running in Unreal.
4. Models thread is adding goods and three machines as `models-4` next to `rendering/models-3/` in the shared folder.

**Tools:** ask the builds thread "compile <commit>" for Unreal. A full local check takes about 8 minutes on 4 cores; `tools/budget` test `a_fifth_slower_is_caught_every_time` can fail under load and passes alone.
