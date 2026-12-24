# How the new machines are drawn (plan, 2026-12-22)

For the machines in `docs/decisions/depth.md`. Their data and rules are in the game, but for the Treadwheel Crane. `crates/client-lib/src/looks.rs` chooses the state; model threads build to the names here.

## What already works
- Goods in and out along marked ways, so they are seen going in and coming out.
- Moving parts: spin, swing, slide, tables, and parts seen only in some states (`states` on the model, `state` on a part).
- Fire, smoke, light, see-through glass, liquid in a slit or a gauge.
- Far levels: at most 8 surfaces near, 4 at level 1, 1 further away; one mesh per machine.

## Plan per machine
Content ids are expected to be the names in lower case with underscores (`charcoal_clamp`); a machine with such an id gets its plain piece from `unreal/Make/factory_parts/standin.py`. The first state is the usual one. "Needs" is what the simulation or the drawing must add; without it the machine still runs and shows its ordinary movement.

| Machine | What one sees | States | Needs |
|---|---|---|---|
| Charcoal Clamp | earth mound, smoke for the whole batch, opened when done | `banked burning drawn` | built: from progress |
| Ore Washer | tumbling drum, water in a slit, mud pile | ordinary | liquid on a machine, not only pipes and tanks |
| Tunnel Oven | arched tunnel, goods ride through, glow grows | `cold warm hot` | built: `warm_pct` of the client's site |
| Waste-Heat Forge | forge with a duct to its neighbour, duct glows | `alone heated` | built: speed from its neighbours |
| Rendering Vat | open vat, paddle, coloured liquid | ordinary | liquid on a machine |
| Millpond Wheel | pond with a level, wheel, sluice gate | `filling surging` | water level and surge |
| Treadwheel Crane | large treadwheel, rope, a load lifted in one go | `idle lifting` (table with `runs: state`) | who drives it (ox is drawn like a horse) |
| Glasshouse | glass roof, beds that green in steps | `bare sprouting grown` | built: from progress |
| Deep Shaft | headframe, bucket, water that rises when not pumped | `working flooded` | whether water stops it |
| Fractionating Tower | tall column, one tap per product, the chosen one open | `first second third` | built: from the recipe |
| Pattern Loom | loom with a turning card drum | `first second third` | built: its place in the pattern |
| Clockwork Assembler | several inlets with flags, arms that wait | ordinary (flags use `signal`) | which inlet is empty |

Asked every ten ticks, and more than the near list only for the kinds that need it. A model without the word stays as it is. Still open: the pond's surge and a flooded shaft.

## Guild and tiers
A machine shows whose craft it carries and its tier as small fixed parts: states cannot hold both at once with the working state. Plan: a separate small piece per guild and per tier, drawn at a mark on the model (`badge_1`), left out in far squares like lights.

## Cost of the step from simulation to drawing
Measured 2026-12-22 with 441 machines and 47 belts around one player (release build, cloud machine): `Client::near` takes 26 to 40 µs a call, `Drawing::show` at most 0.34 ms. Nothing there is worth changing yet. The load stays on the graphics chip (`DRAWING.md`).

## Very large factories
`crates/drawing/tests/huge_rest.rs` holds 20,000 pipes, 5,000 tanks, 2,000 lifts and 5,000 doors: 232,000 copies in 1,516 batches, 0.3 ms a tick, about 30,000 copies a second to the engine (release build, cloud machine, 2026-12-22). `tests/huge.rs` does the same for machines and belts, `tests/carts.rs` for carts.

## Ratios, speed and storeys
- Splitter ratios and a priority merger need nothing new: the picture follows each good out of the opening it took.
- A machine set slower or faster turns its wheels slower or faster (`Scene::machine_speed`).
- `crates/drawing/tests/floors.rs`: 40,000 belts in four storeys take 0.9 ms a tick against 0.13 ms side by side, because a square of the engine's batches holds all storeys. The limit is 10 ms.
