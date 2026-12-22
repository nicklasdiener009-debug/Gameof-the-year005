# Factory: handover

## Pumps and height (branch `factory/pumps`, not ready to merge)

Built: heights come with `AddPipe` (protocol number 9 taken), pumps, `pipe_push_cm`, tests in `crates/factory/tests/pipes.rs` and `equal.rs`, a tower test in `crates/world/tests/rules.rs`. Not needed to play stage 2.

Repair first (independent review, each reproduced unless said):

1. Red: `equals_the_slow_reference` (no pump of the random factories works on low ground; let `Maker` build some, don't loosen the assert), and `golden_site_changes` in `ff-api` (append the six height bytes; not run).
2. An empty pump takes a liquid that nothing behind it can use or store, then blocks for good. Take only what the exit main can use, through chains of pumps.
3. "Weak sources wait" stops by-products and whole intakes, although takers within their reach want their liquid. Better: a source serves whoever is no higher than its reach; weak ones first, lowest takers first; then the strong ones. A full tank must not count as wanting.
4. A weak pump lifts at full height every other second for a fifth of the power, and never strains the pin. A pump that wants to give should draw power whether it managed or not. Removing its exit pipe also clears `busy` for free.
5. Behind a pump, spring water counts as by-product (one flag for the whole content). Keep how much of it is by-product.
6. `carries` is quadratic when makers stand at rising heights (4,000: 29 ms).
7. A save with `busy` and no exit pipe draws power for ever. Require `pipe_push_cm` in the loader. Pipe heights changed the site layout without a new section version: decide and note it.
8. Tests missed: `waste` never set or not saved, a tank's highest instead of lowest opening, low tanks filled to the top by a spring.
