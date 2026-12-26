# The eight workshop machines: how each works

One guild built them, but no two look alike. Style and workmanship: `docs/plan/world-art/LOOK.md`; the measure is the Smelting Hearth in `../hearth/`. Directions: x east, y north, z up, metres, 0 in the middle of the floor. Goods come in from the south at z 1.0 and leave in the north; the drive shaft lies at z 1.5, y 0 and goes through from west to east; pipes connect at z 2.5. All sizes come from `content/data/machines/`.

## Rules for all eight

- **The game draws the goods, not the model.** They glide along the marks `way_in_...` and `way_out_...` at the pace of the work, the parts move at the pace of the shaft. So a part never grips a certain piece. Goods lie on belts, rollers, slides and tables, and they change where one can't see it for a moment: under a hammer head, behind a shutter, under a hood, below a surface.
- One machine makes many products. The mechanism must make sense for all of them.
- Goods up to 0.60 high pass under everything on their way: keep z 1.00 to 1.65 free over belts. Where a belt has to cross y 0, the shaft is led over it, see "lifted shaft".
- Gears have 12 teeth or a multiple; ratios are true; teeth meet; nothing goes through anything else at any turn.
- Every machine shows three sizes of detail: the outline, the frame, the fixings. Every part is held by something. A bolt or nail only where two parts meet.
- Not more than 8 surfaces near by, about 100,000 triangles after `far.py`; levels 1 to 3: 12,000 (better 8,000), 2,000, 200.
- One bright thing that draws the eye, on the side where the player stands (south or south-west): fire, a brass dial, pale cloth, copper.
- The heart hangs in its cage at the front, at eye height to 2.4 m.

**Lifted shaft.** In machines whose belts cross y 0, the shaft from the west ends in a 36-tooth wheel in a pointed iron portal; its partner of 36 teeth above it carries the upper shaft right through the machine at z 3.0 or higher, and in the east an equal pair brings the force down again to z 1.5. Two pairs, so the shaft in the east turns the same way as in the west. The portals with their two wheels one above the other are the sign of these machines.

## 1. Trip Mill (`mill`), 7 x 7, 8 high, clay tile

**The striking tower.** The hammer of a tower clock, grown to the size of a tree. A slim oak-framed tower with brick between the timbers stands in the northern half; out of its tall pointed arch reaches one oak helve, 4.4 m long, with iron bands and a wedge-locked head, over a round anvil block in the south. A wheel with four hardened pins, as in the striking work of a clock, sits on the lifted shaft and raises the helve; it falls freely. A two-winged iron fly, the brake of every striking clock, whirls in the open lantern on top of the roof. Beside the arch a brass count wheel with twelve notches turns once in twelve blows, a small lever drops into each notch.
- In: belt to y -2.5, then a short slide onto the anvil table at (0, -1.45). Change: under the hammer head.
- Out: to both sides on short belts along x, then north beside the tower at x -2 and +2. Under the anvil a grate, for dust and straw.
- Tail of the helve in the tower: a box of stones on a wooden spring pole.

## 2. Draught Kiln (`kiln`), 6 x 6, 9 high, slate and brick

**The chapter house.** A twelve-sided brick kiln, one pointed fire door on each side in a carved stone frame, like the chapter house of a cathedral, its brick vault drawn up into a slender twisted chimney with a turning cowl. Inside, a ring-shaped floor of twelve fields turns slowly with the goods. The doors in the south and north are the ways in and out; over the others hang iron shutters, which one long cam ring lifts one after another, so that a gap of fire wanders round the kiln like the hand of a clock. Twelve stone buttresses, thin, with small slated caps.
- In: two belts at x -1.5 and 1.5 to the two southern doors. Change: inside. Out: north door at x 0. Pipe: a copper gutter round the outside of the vault gathers tar and leads to (-1.5, 3, 2.5).
- Shaft: straight through under the turning floor in a low vault? No: z 1.5 would cut the fire room. Two bevel pairs take it down to z 0.45 west and east of the kiln and up again; the low shaft runs through the stone base and turns the floor by a pinion that one sees through a pointed opening.

## 3. Joiner's Bench (`joiner_bench`), 9 wide, 10 deep, 6 high, clay tile

**The closing ring.** In the middle of an open hall stands a round bench, 2.4 m across. Round it twelve oak jaws, shod with iron, slide inwards together, hold, and open again, driven by one scroll plate under the bench like the iris of an eye. Above it a drum with pegs, as in a musical box, 1.1 m across, lifts three long mallets of different weight, which fall one after the other: the rhythm of the machine. On both sides roller tables bring the parts to the middle; a screw press with a brass hand wheel stands on the way out. Racks with planes, augers and templates between the posts.
- In at x -2.5 and 2.5, along y to -1.2, then inwards over rollers. Change: inside the closed ring. Out: north at x 0 under the press.
- Roof: a hall on six posts with a hammer-beam truss, a raised strip of windows along the ridge, hoist beam in the south gable.

## 4. Weaving Shed (`weaving_shed`), 9 wide, 12 deep, 7 high, green shingle

**The harp.** One great upright loom across the hall. In the south two creels, wheels of twelve bobbins each, at the ends of the two belts; from them pale threads run up in two fans to a brass comb high under the ridge and down through the frames: seen from the south a harp of threads 5 m wide. Four frames rise and fall on cams of the upper shaft; the reed swings; the shuttle, a dark boat with a brass nose, flies across; the cloth goes down over a breast beam and grows on a roller, and leaves on the belt to the north.
- In at x -2.5 and 2.5. Change: in the box under each creel. Out: the cloth passes behind the big roller, the finished good comes out from under it at x 0.
- House: a nave with slim posts, tall pointed windows with leaded glass on both long sides, a row of light openings in the roof.

## 5. Crucible Furnace (`crucible`), 11 x 11, 12 high, slate

**The armillary.** The crucible, a riveted pot of 1.5 m, hangs in a round iron cradle of two rings, like the rings of an astronomer's sphere, over a round fire pit. A large toothed quadrant tilts it slowly: white metal runs over the lip into a round trough that turns, with twelve moulds; slag runs off the other side. Behind it stand two slim brick chimneys, joined high up by a stone bridge with a pointed arch; between them the bellows, three in a row, breathing in turn. A slate roof only over the charging side; the middle is open to the sky.
- In at x -3.5, 0, 3.5: three bucket lifts are too many; the two outer ones run inwards on a level belt to the middle, one lift raises all to a charging funnel at z 5. Change: in the funnel. Out: product at x -3, slag at x 3.

## 6. Boiling Vat (`boiling_vat`), 9 wide, 16 deep, 11 high, slate

**The brewing nave.** Three round copper vats of 3 m in a row from south to north, each on a brick fire ring with pointed fire holes, each under a tall copper bell that hangs on chains and draws the steam into a louvred lantern along the ridge. One long shaft under the ridge turns three upright shafts with crown wheels; paddles go round in the vats, each at another pace. Between the last vat and the belt a wheel of twelve ladles, 2 m across, lifts what is done out of the vat and lays it down.
- In at x -2.5 and 2.5, up two short sloping belts to the rim of the first vat (z 2.0). Change: below the surface. Out at x 0. Pipes: in and out at x -2.5, along the west wall from vat to vat, with brass cocks and glasses.

## 7. Cooper's Filling House (`cooperage`), 7 wide, 11 deep, 6 high, green shingle

**The great tun.** The store for the liquid is a tun raised on a stand under a shingled spire, with a brass gauge. The work hall is an open nave of pointed oak ribs, closed to the south by a shingled gable over a brass great wheel, so the stations stay in sight from above. Barrels go straight through on the middle line under three stations, all worked by one cam shaft overhead: a crown of twelve driving irons that comes down and presses the hoops, a brass measuring glass with a spout that dips and fills, a mallet that drives the bung.
- In and out at x 0 along one belt; change: inside the crown of driving irons, whose skirt hides it. Pipes at x -2, in and out, through the tun.
- The belt crosses y 0, so the shaft is lifted.

## 8. Grand Workshop (`grand_workshop`), 22 wide, 16 deep, 10 high, clay tile

Redesigned 2026-12-26: a master's tower (tiled pointed gable, great gear window, four pinnacles) over the middle, four open benches under small gear gablets in front, tiled arcades at north and ends; no large roof over the work. This replaces the three equal roofs described below.

**The clock hall.** Three steep gables side by side, the middle one higher. In the middle gable, over the way out and seen from both sides, stands a wheel window of 4 m that is a real gear: 72 teeth, twelve pointed lights, slowly turning, the great wheel of the whole hall. One line shaft runs through all bays at z 5 and drives, by flat leather belts and gears, one large tool in each: a frame saw, a double trip hammer, a wheel lathe, an upright drill with a crown wheel. Four belts bring goods to these four; an inner belt along x carries the parts to the middle, where a travelling crane with a geared drum hangs over a round table that turns, and the finished piece leaves to the north.
- In at x -8.5, -3, 3, 8.5, pipe at x -5.5. Change: under the bonnet of the middle table. Out at x 0.
- Open front in the south with four wide pointed arches of oak, brick and stone at the sides.

## Rough concepts of further machines (`<id>/concept.py`, sizes proposed, not yet in the data)

- **Charcoal Clamp** (8 x 8, 6 high): turf dome in a stone ring, iron hoops with ringed vents, stone mouths south and north, a tall hoist over the crown; no shaft.
- **Tunnel Oven** (6 x 11, 5 high): long low brick vault with iron buckstays, goods ride through on rollers, fire doors glowing hotter in turn, a tall brass heat dial.
- **Waste-Heat Forge** (7 x 7, 6 high): a bolted flue collar against the furnace in the east, a copper swan neck into the forge hood, a tilt hammer worked by the shaft.
