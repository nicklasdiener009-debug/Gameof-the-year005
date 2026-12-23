# Test tools and bots: handover (2026-12-23)

**Done and on main:** content checker, test factory generator, bad-line relay, two-player bots for stage 1 and the first liquid line, the two-team build, raid, fight and rejoin test (`tools/bots/loop.py`), and the budget run on a large factory (`ff-endure --serve`, `tools/budget/limits.json`). PR 224 adds 10,000 and 39,200 machines.

**Open:**
1. Stage 2 bot (`tools/bots/walls.py --until heavy_frames`, over 20 minutes). It no longer walks into a mill, has the foil for long pipes, and Anna builds the extractors (Bert waited for goods only Anna can collect). It unlocks gears_to_choose at 56 h; at 70 h it was still waiting for 625 paper, not looked into. The run was stopped there: the person asked for features before testing.
2. Add stealing and expedition steps to `loop.py` when they land.
3. The server is over the tick budget at 39,200 machines (29 to 33 ms, 15 allowed); told to the server owner.
4. `test_a_fifth_slower_is_caught_every_time` failed twice in full local runs. 24 repeats under load did not miss; a failing run's output is needed (asked the merge owner).
5. Unreal checks still to write: an open screen sends nothing; two players see each other's floor.

**Traps:** slow bot tests need `pytest --slow`. Build folders reach 10 to 30 GB and fill the disk; delete your own `target` folders. A check after deleting them takes over its 10 minute limit; run it again warm. Bots build into `target/player`.
