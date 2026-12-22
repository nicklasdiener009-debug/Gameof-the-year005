# Decisions: factory

**2026-12-22, shaft networks are settled once a tick.** Adding a shaft joins the smaller network to the larger one at once. Removing one only marks the network. At the start of the next tick, marked networks are found anew and weighed, so any number of changes costs one look at each. Until then the percent shown is the old one. A save made in between leaves these networks out, and loading marks them again. The other way, weighing at every change, cost 15 ms per shaft at 40,000 machines.

**2026-12-22, an update of the content never takes items away.** If something inside a machine no longer fits its recipe, or the recipe has moved or is gone, the machine loses the recipe and everything inside is parked. Parked items can be taken by hand, come back with a new recipe or on removal, and hinder nothing. A generator parks only what is no fuel any more. A run goes on with the inputs it took, so these are saved with it. Refusing the save, as before, would have cost the player the whole site.

**2026-12-22, a belt keeps the speed it was built with.** A new belt must have the speed of its kind. One from a save may differ, because the content has changed since. Changing it on loading would move its goods.

**2026-12-22, what can't work yet is refused.** Machines with a second supply and mergers with a priority can't be built. In a save, the machine stands still and the merger works as a plain one.

**2026-12-22, how pipes work.** Pipes, tanks and openings of machines that hang together share out one liquid once a second. Pipes themselves hold nothing: liquid is only in tanks and machines, which have room for at least two runs and two seconds of work. So a save needs only the pipes and what is inside, and cost depends on machines and tanks, not on the length of pipes. What is in the tanks decides which liquid flows; if they are empty, what the first machine makes. Everything else waits where it is, so two liquids never mix, and joining two tanks with different liquids is refused. By-products go first, then water from the ground, then tanks; where machines give liquid back, a spring fills tanks only to half, or everything would jam. Amounts are whole litres, not millilitres as planned: recipes and extractors count in whole litres, and what division leaves over goes to the first ones.

**2026-12-22, liquids and hands.** Nobody can take out or pour in a liquid by hand; barrels are for that. Taking down a machine or tank, or changing a recipe, loses the liquid inside. It counts as used, so the books still balance. Belts carry only solids.
