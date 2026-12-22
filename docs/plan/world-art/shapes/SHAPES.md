# Shapes of the stage 1 and 2 machines

Status: agreed with content data, 2026-12-21. Made by `shapes.py` from the content data; change this text in `intro.md`. Sizes come from the content data. `shapes.py --check` tests every connection point against the rules below.

## Rules
- **Grid:** 50 cm, turns of 90 degrees. Every size is in whole metres and every connection point lies on the grid.
- **Belts** arrive on the south side and leave on the north side, 1 m above the floor (the top of the belt), 1 m wide outside and 0.7 m inside. Two belts side by side keep 2 m between their middles.
- **Goods** on a belt fit in 70 × 60 × 60 cm and ride at least 80 cm apart, so a full belt still shows single goods.
- **Shafts** are 20 cm thick with the middle 1.5 m above the floor, in the middle of the west side. The same point on the east side passes the force on, so machines can stand in a row on one shaft.
- **Pipes** connect 2.5 m above the floor, over the belts.
- **Slots** for the player's own parts are visible: tool where the work happens, drive beside the shaft, mount on the outside wall, key part in an iron cage near the front.
- **Open sides:** at least the south side is open, so you see the work and the goods.

## Belts and their parts

| Part | Size, m | Connects | Moves while running |
|---|---|---|---|
| Belt | 1 wide, up to 50 long, slope up to 65% | end to end | rollers, belt surface |
| Lift | 2 × 2, up to 45 high | in on one side, out on any side | chain with trays |
| Splitter, merger | 2 × 2 × 2 | one side in and three out, or the reverse | turntable |
| Sorting gate | 2 × 2 × 2.5 | one in, three out | three flaps with a product sign each |

Rope, roller and steel belts share one outline. They differ in surface and trim: rope mat on pegs, wooden rollers, steel plates.

## Machines
Numbers under In and Out are metres from the middle, west is minus. All are belts unless "pipe" is written.

| Machine | Stage | Wide × deep × high, m | In, south side | Out, north side | Shaft | Roof | Outline | Moves while running | Sound |
|---|---|---|---|---|---|---|---|---|---|
| Smelting Hearth | 1 | 6 × 5 × 7 | 0 | 0 | takes | slate | tapered brick chimney | bellows pump, fire in the mouth, poured metal | bellows breath |
| Shaping Bench | 1 | 5 × 7 × 5 | 0 | 0 | takes | green | low open shed | saw blade up and down, plank sliding | saw stroke |
| Trip Mill | 1 | 7 × 7 × 8 | 0 | -2, +2 | takes | clay | stone drum with a hopper | millstone turns, hopper shakes | low grinding |
| Draught Kiln | 1 | 6 × 6 × 9 | -1.5, +1.5 | 0, -1.5 pipe | takes | slate | round beehive of brick | fire holes glow, damper swings | soft roar |
| Joiner's Bench | 1 | 9 × 10 × 6 | -2.5, +2.5 | 0 | takes | clay | long shed, crane arm | mallets on a cam shaft, crane arm | three mallet knocks |
| Weaving Shed | 1 | 9 × 12 × 7 | -2.5, +2.5 | 0 | takes | green | long shed, window row | loom frames, shuttle, cloth roll | loom clack |
| Timber Mine Head | 1 | 7 × 7 × 9 | – | 0 | takes | straw | wooden tower with a wheel | wheel, rope, bucket | rope creak, bucket thud |
| Forester's Lodge | 1 | 9 × 9 × 6 | – | 0 | takes | straw | hut beside a log pile | saw horse, log chute | axe strokes |
| Farmstead | 1 | 12 × 12 × 6 | – | 0 | takes | straw | thatched barn | carts between field strips, flail | flail beat |
| Horse Mill | 1 | 10 × 10 × 5 | 0 | – | gives | straw | wide ring under a cone roof | horses walk round, big crown gear | hooves in a ring |
| Water Wheel | 1 | 3 × 9 × 9 | – | – | gives | none | big wheel | wheel, water | water splash |
| Goods Chest | 1 | 3 × 3 × 3 | 0 | 0 | – | none | iron-bound box | lid | lid thump on use |
| Storehouse | 1 | 6 × 10 × 6 | -1.5, +1.5 | -1.5, +1.5 | – | clay | steep barn with a hoist beam | hoist | hoist chain |
| Market Hall | 1 | 16 × 13 × 12 | 0 | – | takes | clay | open hall with a bell roof | scales, awnings | voices |
| Wall Store | 1 | 4 × 4 × 4 | -1, +1 | – | – | clay | small stone tower | level of the store sinks | stones dropping in |
| Expedition Gate | 1 | 6 × 3 × 6 | – | – | – | none | free-standing stone arch | light between the pillars | low hum |
| Crucible Furnace | 2 | 11 × 11 × 12 | -3.5, 0, +3.5 | -3, +3 | takes | slate | two chimneys, tilting pot | pot tilts, fire, bellows pair | roar and pour |
| Boiling Vat | 2 | 9 × 16 × 11 | -2.5, +2.5, -2.5 pipe | 0, -2.5 pipe | takes | slate | row of round vats, steam | stirring paddles, steam | bubbling |
| Cooper's Filling House | 2 | 7 × 11 × 6 | 0, -2 pipe | 0, -2 pipe | takes | green | shed with stacked barrels | hoop press, turning barrel | hammer round the hoop |
| Grand Workshop | 2 | 22 × 16 × 10 | -8.5, -3, +3, +8.5, -5.5 pipe | 0 | takes | clay | very long hall, three gables | line shaft with four gears, trip hammers | slow four-beat |
| Winch Mine Head | 2 | 7 × 9 × 12 | – | 0 | takes | straw | braced tower, two wheels | two wheels, two buckets | double creak |
| Pasture Yard | 2 | 16 × 16 × 5 | – | 0 | takes | straw | fenced field, open barn | sheep, shears wheel | sheep |
| Water Intake | 2 | 10 × 10 × 8 | – | -2.5 pipe | takes | straw | timber pier with a scoop wheel | scoop wheel | scoops emptying |
| Windmill | 2 | 12 × 12 × 26 | – | – | gives | none | tall mill with four sails | sails, cap turns to the wind | sail whoosh |
| Coal Fire Engine | 2 | 10 × 24 × 18 | 0, -2.5 pipe | – | gives | slate | tall boiler house, rocking beam | beam, flywheel, piston | slow heavy puff |
| Cistern | 2 | 6 × 6 × 6 | -1.5 pipe | -1.5 pipe | – | none | round tank on posts | water level rod | drip |
| Cart Yard | 2 | 11 × 17 × 6 | 0 | 0 | takes | clay | roofed platform | loading arm, horses waiting | harness, wheels |
