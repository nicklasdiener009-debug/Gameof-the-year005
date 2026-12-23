# Test players and tools: handover (2026-12-22)

- Stage 1 by the real rules is proven on the real server (`tools/bots/stage.py`), endurance runs nightly (`endure.py`). Results in `tools/bots/README.md`.
- The bots no longer overload a horse mill, so they keep working with the safety pin of pull request 146. 146 also needs `team` in two `AddMachine` calls of `tools/player/src/alone.rs`.
- Unfinished: stage 2 with two players, on branch `tools/stage-two` (`walls.py`, map `two-stages`). It includes 146 and 152, is not checked, and stops where an extractor is placed on ground the team may not claim (NotYours at the second site's copper). Next: pick ores on the team's own site, then the liquid lines.
- Open after that: a raid on a small base (needs 144), Unreal checks "an open screen sends nothing" and "two players see each other's floor".
