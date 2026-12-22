# Decisions: factory

**2026-12-22, shaft networks are settled once a tick.** Adding a shaft joins the smaller network to the larger one at once. Removing one only marks the network. At the start of the next tick, marked networks are found anew and weighed, so any number of changes costs one look at each. Until then the percent shown is the old one. A save made in between leaves these networks out, and loading marks them again. The other way, weighing at every change, cost 15 ms per shaft at 40,000 machines.

**2026-12-22, an update of the content never takes items away.** If something inside a machine no longer fits its recipe, or the recipe has moved or is gone, the machine loses the recipe and everything inside is parked. Parked items can be taken by hand, come back with a new recipe or on removal, and hinder nothing. A generator parks only what is no fuel any more. A run goes on with the inputs it took, so these are saved with it. Refusing the save, as before, would have cost the player the whole site.

**2026-12-22, a belt keeps the speed it was built with.** A new belt must have the speed of its kind. One from a save may differ, because the content has changed since. Changing it on loading would move its goods.

**2026-12-22, what can't work yet is refused.** Machines with a second supply and mergers with a priority can't be built. In a save, the machine stands still and the merger works as a plain one.
