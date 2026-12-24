# Handover: rendering and performance (2026-12-23)

**Merged:** drawing of factories with pipes, tanks, lifts, doors, chests, part states and glass; stand-ins for the planned machines; machine speed and upper floors; rail carts and barges; only near things are drawn (600 m belts, 1,200 m everything); other players show what they do, hold and wear; a draft budget for the 2 km extraction map (`docs/plan/DRAWING.md`).

**Pull request 335:** our own sky, the middle level for new players, pixels that follow the chip, kept shadows, a far cheaper large factory. Compiled and measured on the Mac (`docs/plan/DRAWING.md`).

**Others do it:** live fighters in Unreal belong to the characters thread. `FFOthers` must not draw a player twice once it does.

**Open, newest first:**
1. Raid things on screen with stand-ins (walls breaking, carried key part, warnings). Raid events are in `crates/api/src/event.rs`; check what of them reaches the client (`crates/client-core/include/ff_client.h`) once pull requests 211 and 213 are merged.
2. Frame time: the wood (21 ms) and the brook (27 to 31 ms) are over 16.6, a large factory (17 to 21 ms) and the hearth (18 ms) just. By the brook the plants themselves cost most, not their shadows; the next list for `costs --steps` tries that.
3. The player shapes have never been measured in Unreal.
4. Models thread is adding goods and three machines as `models-4` next to `rendering/models-3/` in the shared folder.

**Tools:** ask the builds thread "compile <commit>" for Unreal. A full local check takes about 8 minutes on 4 cores; `tools/budget` test `a_fifth_slower_is_caught_every_time` can fail under load and passes alone.
