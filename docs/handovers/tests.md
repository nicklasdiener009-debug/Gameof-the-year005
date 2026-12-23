# Test tools and bots: handover (2026-12-23)

Stage 2 bot (`tools/bots/walls.py --until heavy_frames`): walking, pipe foil and extractor deadlock fixed; unlocks gears_to_choose at 56 h, at 70 h still waiting for paper. No PR: `check.py` did not finish.
Still open: stealing and expedition steps in `loop.py`; tick budget at 39,200 machines (server owner); flaky `test_a_fifth_slower_is_caught_every_time`; Unreal checks for open screens and seeing each other's floor.
