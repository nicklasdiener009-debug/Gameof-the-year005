# How the simulation works

The first proof is in [sim-proof/](../proofs/sim-proof/): `cargo run --release`, output in [RESULTS.txt](../proofs/sim-proof/RESULTS.txt). Both proofs are throwaway code. Its results are what counts.

## Time

- One **step** is 1/60 second: player movement, duels, animals.
- One **tick** is 3 steps, 50 ms: factories, raids, everything else.
- Every time in the content is a multiple of 50 ms, so it is a whole number of ticks.

## Same start and inputs, same result

1. Whole numbers only. No fractions in floating point anywhere in the simulation; a check rejects `f32` and `f64` in the simulation crates. Positions are in millimetres, angles in 1/65536 of a turn, sine and cosine come from a table.
2. No clock, no hash-map order, no thread order. Collections are walked in id order.
3. Chance comes from one seeded generator per purpose (animals, loot), stored in the save.
4. Ids are handed out by the simulation in order, never by a client.
5. **Every connection takes at least one tick.** Two machines acting in the same tick can never influence each other, so the order in which they are computed, and on how many threads, cannot matter. The proof runs the world forwards on 4 threads and backwards on 1 and gets the same state.

## Belts and machines

A belt does not move items. It remembers when each item got on and when the last one left. From that, one formula gives where every item is at any moment:

    position = the smallest of
        time since it got on
        its place in a standing queue
        its place in a queue that has moved since the last item left

(all counted in ticks of travel). A machine, splitter or merger sleeps until the tick at which something can happen to it. So an idle or blocked factory costs almost nothing, and a busy one costs only its events.

This is exact, not an estimate: over 6 factories and 30,000 ticks each, with full belts, blocked lines and full stores, the state equals that of a plain reference that moves every item every tick. When a mistake was put into the formula on purpose, the comparison failed at tick 106.

## Far factories

- The world is cut into **sites** (an ore place with its factory). Sites touch each other only through **letters**: a cart arrives, power is cut, a player acts. A letter carries the tick at which it takes effect.
- A site without players nearby is left alone and later computed in one go, up to the next letter or for as long as the shortest route allows. It runs **the same code**, so its totals are the same by construction, and there is no second, cheaper set of rules that could drift.
- A site catches up before anyone enters it, before a save, and before a total of it is shown.

Measured with 20 sites, 40,140 machines, 84,740 belts and about 650,000 items on belts, on one thread of a 2.3 GHz server processor (shared machine, so expect these to vary by about half):

| | all machines working | with bottlenecks (32% working) |
|---|---|---|
| every site, every tick | 0.7 to 1.1 ms per tick | 0.2 to 0.3 ms |
| 1 second at a time | 0.7 ms | 0.2 ms |
| 2 minutes at a time | 0.2 ms | 0.06 to 0.08 ms |

What this says:

- 40,000 machines and their belts fit the 50 ms tick easily, even without any trick for far sites. So the foundation builds one way of computing, and long batches come later as an optimisation.
- Short batches gain nothing. Only long ones do, about 4 times.
- **Skipping whole cycles is not worth building now.** It keeps the exact state and saves over 90% for a single line, but in a large linked factory no repeating cycle was found.

### With liquids, power and carts

A second proof, [flow-proof/](../proofs/flow-proof/), adds pipes, shafts, switches, carts between sites and player actions. Results in [RESULTS.txt](../proofs/flow-proof/RESULTS.txt).

- **Exact:** 4 worlds with 300 random actions each, power from 100% down to a standstill: equal to the slow reference at each of 20,000 ticks.
- **Far sites give the same result, not only the same totals:** 20 worlds of 5 sites, one game hour each, carts between the sites and 400 player actions. Computed in 2,476 stretches of random length up to a minute, on 1 to 4 threads, every one ended in the same state as when computed tick by tick.
- **Cost**, 40,140 machines, 900 pipe networks and 240 shaft networks, one thread:

| | every tick | a minute at a time |
|---|---|---|
| enough power, all working | 0.8 to 1.1 ms | 0.2 ms |
| too little power (68% working) | 0.9 to 1.0 ms | 0.2 ms |
| power of every network changes every second | 1.3 ms | 0.2 ms |
| bottlenecks and carts (59% working) | 0.6 to 0.7 ms | 0.2 ms |

The worst single tick was 4.8 ms. Pipes and sharing power cost under 0.05 ms of this. The proof stands for networks where every pipe is wide enough: flow limits per pipe, height, and force lost over long shafts are not in it. Sorting, players and combat are not measured either.

**The longest stretch is the shortest trip.** A cart that needs a minute allows sites to run a minute apart, so every route takes at least 20 seconds (starting value).

## Pipes and power

- **Pipes**: each connected network exchanges liquid once a second, at a tick set by its id. Amounts are whole litres, as in the recipes, shared by need with whole-number division; the remainder goes to the lowest id. Machine tanks hold at least 2 seconds of use.
- **By-products go first.** A water intake fills a network only to half. Without this rule the first proof factory jammed: the pipes were full of fresh water, the machines could not get rid of their waste water, and everything stopped.
- **Power**: each network compares supply and demand once a second. Enough supply changes nothing. Too little slows all machines on that network to a whole percentage. After 15 seconds of that, or at once below 20%, its safety pin breaks: all of it stands still until a player puts the pin back. While nobody of the team is online, pins hold. The numbers are balance data. Whether a team is online reaches each site as a logged change (`SiteChange::Online`).
- **Speed settings**: a cycle that is not a whole number of ticks carries its remainder to the next cycle, so the long-run rate is exact.

## Systems

Each area writes one system:

    trait System {
        fn letter(&mut self, ctx, l: &Letter);
        fn step(&mut self, ctx);      // 60 times a second; most systems do nothing here
        fn tick(&mut self, ctx);      // 20 times a second
        fn write(&self, w: &mut Writer);   // the one encoding used for hash, save and snapshot
        fn read(r: &mut Reader) -> Result<Self>;
    }

`ctx` gives the current step, content, read access to other systems as they were at the end of the last tick, the generator for this purpose, and outgoing events and letters. `crates/world/` runs the systems in a fixed list. Adding a system is one line there.

Commands are not part of a system, because many touch several: building takes planks from a bag and puts up a wall. `crates/world/` runs each command as one function over all systems it needs, one after another in log order, and it either succeeds as a whole or changes nothing. Systems offer it small, checked operations such as "take 5 planks from this bag".

Hash, save and snapshot share one encoding. A hash can't notice something that the encoding leaves out, so a test also saves, loads and runs on at random ticks and compares with a world that never stopped.
