# The buildings of the Sunken Abbey

Status: working design, 2026-12-22. The land and the boxes that stop a body belong to world and terrain (`world/build_abbey.py`, `world/abbey_blocks.py`). This folder makes what is seen instead of the boxes. Sizes, openings, cover and spots come from the plan by program (`record.py`) and are never typed again here.

## The idea: an abbey built round a clock

The guild kept its hours here. The valley is the face of a clock, and the church is its middle: the graveyard and the north road lie at twelve, the farm at two, the lodge at half past three, the village and the south road at six, the charcoal burners at eight, the bell tower at nine, the mill at ten. Players can call places by the hour, and every important gate carries its hour in carved strokes.

The clock itself hung in the nave. When it was stopped at seven minutes to twelve, its great weight tore loose, fell through roof and floor, and came to rest on its last chain, just above the hole. Round that hole the whole abbey sank. So:

- **The nave is open to the sky.** Pointed ribs still span it. In the middle the great wheel hangs broken between two of them; under it, on its chain, the weight, a bronze drum taller than a man, over the way down to the crypt. That is the middle of the map, known from every door.
- **One walks in through what used to be higher.** The old arcade stands in the ground to its shoulders: along the foot of the outer walls only the tips of blind arches show, and the sills of the great windows are at head height.
- **Both gables carry a dial** eight metres wide, seen from all over the valley. The hands stand at seven minutes to twelve.
- **The crypt is the pit of the clock**: low ribbed vaults on thick round pillars, tombs of the keepers with a dial on each lid, the channel that drained the pit now a flooded tunnel.

Two shapes return everywhere, the pointed arch and the gear. A rose window is a gear with twelve spokes. Nothing is crooked for fun: the abbey sank straight, as a whole.

## Rules for a place where people fight

1. **What you see is what stops you.** A model covers its box: seen surfaces lie at most 15 cm outside it and at most 35 cm inside it, up to 2 m above any floor. Above 1.9 m over a floor (1.8 m is a body) ribs, arches, lamps and beams may reach into the free room. `check.py` measures it.
2. **Calm below, rich above.** Up to 2.2 m walls are plain masonry of middle tone, so that a person stands out against them. Tracery, carving, wheels and timbers begin above.
3. **Height of cover shows.** Whatever can be jumped (up to 1.2 m) has a pale, worn top edge. What can't is dark to its top.
4. **The way out is warm and pale.** Every opening that leads outdoors has a surround of pale limestone on its inner side and an amber lamp above it. Openings between rooms have none. Ways down into the crypt show the pale blue-green of the Unwound; ways up out of it are amber again.
5. **Floors are paler than walls** indoors, so that feet and shadows read.

## Kinds of building

| Family | Where | Made of |
|---|---|---|
| Abbey | church, bell tower, cloister, infirmary, workshop, brewhouse, graveyard | grey-green ashlar, pale dressed stone round openings, slate, a little bronze gone green |
| Crypt | hall, tunnel, two vaults | rubble and dark ashlar, round pillars, ribs, damp to 0.6 m |
| Village | houses, mill, farm, lodge, charcoal camp | rubble foot, dark oak frame with lime between, thatch or old shingles |

Each building has its own outline from far away: two gables with dials; an open bell frame with a pointed roof; the cloister low and square; the infirmary with a small spire on its ridge; the workshop with a crane wheel in its gable; the brewhouse with two tall cowls; the mill with its wheel; the barn with a roof to the ground; the lodge with a steep gable; round kilns that smoke.

## Pieces

A piece is a function of a level (0 near to 3 far) and a few numbers. The layout names pieces with place, turn and stretch, so one wall bay of 4 m stands hundreds of times and is drawn as copies.

- Walls come in bays of about 4 m, stretched by at most a quarter. The church has its own bays of 10 m.
- Flat masonry is a surface (`surfaces.py`), not triangles. Triangles go where an outline or a shadow shows: plinths, reveals, arches, copings, ribs.
- Limits: 1,500 / 300 / 60 / 12 triangles for a wall bay of 4 x 4 m, the same per area for larger ones; a showpiece (dial, great wheel, weight, bell frame) up to 20,000 / 3,000 / 500 / 60. Few materials per piece, one on level 3.
- At most 90 different pieces on the map.
