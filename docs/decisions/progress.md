# Decisions: stages, unlocks, deliveries and market

- 2026-12-21: Costs and deliveries are paid in parts, all or nothing per call, and never more than is wanted. So goods are never lost and never counted twice.
- 2026-12-21: A smaller team delivers less. When a team grows, the big delivery grows at once; when it shrinks, that counts from the next stage on. Otherwise goods already delivered would be lost, and a team could send members away just before it delivers.
- 2026-12-21: A save goes on after the content changed: a team keeps what it unlocked, gets everything that is there from the start, continues if a stage was added after the last one, and is paid in coins for goods that are no longer asked.
- 2026-12-21: The market's daily limit only starts again on a later day, never when time goes back.
- 2026-12-21: A done task of a lesson stays done and is saved. "Made" and "run" count from the moment the lesson's unlock is reached, and only while an open task asks for it.
- 2026-12-21: A guild clock belongs to the team that mends it first. What other teams brought for it is paid out in coins. The first bonus is free, another costs a tenth of the goods, and the clock keeps its old bonus until all of that is there.
- 2026-12-21: The drawings a mended clock offers follow from the clock and what the team has, not from chance. So nobody can load an old save for a better choice. If there is nothing left to offer, the gift waits for the next stage.
- 2026-12-23: A guild clock is reached from 20 m over the ground. Goods are brought with `GiveForClock` (bonus 0 mends it), a drawing is kept with `KeepDrawing`, both within that reach. The team hears `ClockChanged` and finds its clocks, what they still need and the open drawings in its team news. Clocks are the main world's way to alternate recipes; a found recipe is chosen like any other with `SetRecipe`. The bonuses themselves do not act on the simulation yet, so only the free first choice is open.
