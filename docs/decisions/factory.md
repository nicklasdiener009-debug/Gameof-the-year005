# Decisions: factory

**2026-12-22, shaft networks are settled once a tick.** Adding a shaft joins the smaller network to the larger one at once. Removing one only marks the network. At the start of the next tick, marked networks are found anew and weighed, so any number of changes costs one look at each. Until then the percent shown is the old one. A save made in between leaves these networks out, and loading marks them again. The other way, weighing at every change, cost 15 ms per shaft at 40,000 machines.

**2026-12-22, an update of the content never takes items away.** If something inside a machine no longer fits its recipe, or the recipe has moved or is gone, the machine loses the recipe and everything inside is parked. Parked items can be taken by hand, come back with a new recipe or on removal, and hinder nothing. A generator parks only what is no fuel any more. A run goes on with the inputs it took, so these are saved with it. Refusing the save, as before, would have cost the player the whole site.

**2026-12-22, a belt keeps the speed it was built with.** A new belt must have the speed of its kind. One from a save may differ, because the content has changed since. Changing it on loading would move its goods.

**2026-12-22, what can't work yet is refused.** Machines with a second supply and mergers with a priority can't be built. In a save, the machine stands still and the merger works as a plain one.

**2026-12-22, a pin breaks after 15 seconds of too little power.** The seconds are counted when the network is weighed, once a second; one weighing with enough power starts the count anew. Networks that are joined share the longest count and a broken pin, and both parts of one that is cut keep it. Putting the pin back weighs the network with the next tick, so with a load that is still far too high it breaks again at once. A machine that hangs on no shaft has no pin.

**2026-12-22, a factory knows whose things are and who is online.** Machines and junctions carry their team, and shafts join only one team's. The world tells every site when the first player of a team comes and the last one leaves. Mirrors get this like any other change. The other way, asking the world while weighing, would have made mirrors guess.

**2026-12-22, speed goes into the pace, not into the work.** A tick does speed times power times rate, and the work of a run is the same at every speed. So a change in the middle of a run loses nothing, and what is left over at the end counts for the next run. The limit is 100% until there are speed parts: `PARTS` in `node.rs` is the number that will come from the machine then.

**2026-12-22, every exit of a junction has a place for one item.** Without it a slow exit got only what arrived while its belt was free: 50 a minute instead of 60 behind a belt of 150. An arriving item goes to the exit that has waited longest. Exits that would be empty before the next item can come go first; without this, a few mixes of belts lost 2.5%. Mergers have the place too: belts of 60 and 100 into one of 150 carried only 120 before. What waits there keeps its exit when the filter or the belt changes, as if it were on the belt already.

**2026-12-22, five filters for the exits of a sorter.** Nothing, anything, named items, what no exit names, and overflow: what no other exit has room for at this moment. "Whatever fits nowhere else" can mean either of the last two, and players need both. `Unnamed` goes by the filters alone, also when a named exit is full or has no belt, so a product never shows up where nobody expects it.

**2026-12-22, a network taken apart lets go only of its own nodes.** Its list can still name the place of a machine that has gone, and a new machine there can hang on another network already. Until now it lost that network and stood still, but only until the next load, so a mirror could differ from the server.

**2026-12-22, a junction has at most eight exits.** What waits at them lies inside the junction and not in lists of its own, because each list elsewhere in memory costs time in every tick. No content has more than three. The full world of 40,040 machines takes 8% more instructions than before pins, speeds and sorters.

**2026-12-22, a better tier is bought first and gets its key part second.** `Upgrade` pays the tier's goods and `PlacePart` puts the part in; between the two the machine works like the tier before. A machine without its part can't get the next tier, so at most one part per machine is missing, and it is always clear which. The parts of the tiers below are built in for good: a thief gets only the last one. Speed and power change with the next tick, and the run that has begun goes on. For a generator the speed is what it makes and the power what it burns, both from the same tick on.

**2026-12-22, removing a machine gives back all its tiers.** The goods of every tier and the key parts that are in come back with the rest, like the building costs do. So moving a machine costs nothing, which the players of such games are used to.
