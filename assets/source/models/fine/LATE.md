# The machines of the later stages and the defences

Sizes, openings and prices are in `content/data`; what is seen happening in each is in `content/source/watch.txt`. This file says what each one *is*. Directions as in the kit: x east, y north, z up, metres from the middle of the floor.

## What holds for all

- **The hearth is the standard** (`hearth/`): real proportions, exact joints, slim parts, small even edges, forged and carved work, everything carried by something. Never thick, crooked or puffy, never a plain box, no rows of equal bolts where a smith would use a collar.
- **Two shapes everywhere:** the gear and the pointed arch. Gears have multiples of 12 teeth.
- **Richer with every stage.** 3: carved stone, bronze, clear leaded glass. 4: gilded edges, stained glass, finer clockwork that shows. 5: deep blue enamel, gold, stars and planets: pieces of the great clock itself. Rich means finer lines, not more things: one large quiet surface beside each busy one.
- **An outline of its own**, recognised as a black shape from 150 m, that no known game has.
- **The goods can be followed** from the belt through the work and out again. Where one good becomes another, it happens in fire, liquid, glass or under a tool.
- **The south side is open at eye height.** Someone who stands on the ground sees the work, not a wall.
- **It is a machine:** follow the force from the shaft to every moving part. Teeth meet, ratios are true, cams touch what they push, nothing passes through anything. The shaft goes through from west to east at z 1.5 and turns -1 round +x.
- **Amber light is ours**, pale blue-green belongs to the ruins' guards. The key part glows like a small heart in a cage at (or near) eye height, where a thief can reach it.
- **Triangles** (`docs/plan/DRAWING.md`): 60,000 to 80,000 near by, never above 150,000 in the game file. For a building of 30 m that means: laid surfaces (`brick_laid`, `tile_laid`, `shingle_laid`) on the large quiet parts, single stones and full detail only up to about 3 m and round the work. The full model may have about five times as many; `far.py` makes it lighter. Repeat large parts.
- Size is the size in the data: nothing stands out of the footprint or the height, except belt ends and shafts at the openings.

## Stage 3

### still, the Alchemist's Still (15 x 15, 17 high)
One **great alembic of leaded glass**: a bell of clear panes between 24 bronze ribs, 5 m wide and 6 m high, on a stone fire ring of pointed arches, south-west of the middle. Inside it the brew, a slow stirrer on a bevel drive and rising bubbles can be seen. On top a hammered copper head, from which a **swan's neck** swings over to a slender stone tower in the north-east and winds down round it as a copper worm, seven turns, each narrower in pipe, in a trough of running water. The outline: a fat glass bell and a thin tower, tied by one long curve of copper.
Goods: both belts end at a bucket hoist each, which feeds the charging door in the shoulder of the bell. The worm drips into a **dial of twelve flasks** under the tower, which steps like a clock; a full flask tips into the way out. Solids are raked out of the fire ring on the north side. Water from the first pipe drives a small chain pump up the tower.

### printing_house, the Printing House (12 x 14, 9 high)
Its roof is **a book laid open face down**: two gently curved leaves of slate meet at a ridge that is the spine, with five raised bronze bands; at the gables the pages show as fine layers of pale stone, and a ribbon of iron hangs from the spine with the lamp on it. South gable open, north gable a tall leaded window.
Under it **two screw presses** side by side, slim forged frames in the shape of pointed arches, bronze screws turned by star wheels that swing to and fro. Beds slide out and in on rails, ink rollers go over the type while the bed is out, wooden arms lay the sheet and take it off. Printed sheets hang from a long **chain of clips that winds up under the roof** and round, drying, and come down to the stacking table before the way out. Type cases line the side walls.

### raid_gate, the Raid Gate (8 x 4, 9 high)
A free-standing pointed arch of carved stone in two orders, on a stepped stone sill. In it a bronze ring, 5 m across, with an **iris of twelve pointed steel blades** that shuts the way completely and opens like an eye; toothed ring, pinions and the linkage of the blades lie open to see. Four pumped hearts in cages at the feet of the arch feed it by pipes that climb in the mouldings. Above the tip a dial with 24 marks and one hand, which shows the raid hours, and a bell. Both sides equal in worth, the back shows the drive. `gate_1` marks the plane of the way through, for the effect.

### tripwire, the Tripwire with Bells (4 x 0.2, 0.5 high)
Two short stakes of cleft oak in forged ground spikes. Between them one twisted iron wire at ankle height. At one stake it runs over a small roller to a ratchet drum that keeps it taut; at the other to a coiled steel spring with **three small bells, each on its own curl of steel**, so that they go on trembling. States: ready; ringing; cut (two loose curls of wire on the ground, the spring let go).

## Stage 4

### blast_works, the Great Blast Works (30 x 26, 32 high)
**A cathedral of fire.** In the middle one round stack of brick with gilded iron hoops, 28 m high, on a ring of pointed arches through which the fire shows. Eight **flying buttresses carry not the weight but the wind**: each is a great riveted pipe on a stone arch, from the blowing houses into the belly of the furnace. West and east a blowing house with an open front: a beam engine whose carved iron beam rocks over two tall cylinders. North the casting floor: a round crane with a ladle on an overhead ring pours into moulds that ride on a slow turning table and leave by two belts. A crown of twelve gilded flames round the mouth. A rose window of stained glass in the south front above the three belts, lit from the fire behind it. Bells are cast here too: one hangs in the pit in its broken mould.

### carving_shop, the Carving Shop (10 x 9, 8 high)
Three bays, each under a steep pointed roof light that looks north, side by side like three hoods; between them slim gilded columns. One shaft under the roof drives, bay by bay, by leather belts on stepped pulleys: a **frame saw** swinging on a pendulum with sand and water; a **carving engine that copies**: a feeler goes over a small master figure while four chisels on one jointed frame cut the same figure in the large block; a **row of grinding wheels** in troughs. The largest wheel, 3 m of pale stone, turns half outside the west wall. The block goes through the bays on a carriage; dust and chips fall through gratings to a scraper and leave by the second belt.

### masters_hall, the Masters' Hall (38 x 30, 18 high)
A chapter house: a **twelve-sided hall of glass and gilded ribs** in the middle, its ribs rising to an open crown with a lantern, and four lower aisles, one for each belt, that run into it from the south like the fingers of a hand; to the north one great door. Stained windows 9 m high, one craft of the guild in each. Inside, the great work stands on a **turning floor** 9 m across that steps like a dial; from a ring rail above hang six long jointed arms, like the arms of a planetary clock, which bring parts from the aisles, set them in and swing back. Balconies with railings all round, benches along the aisles. One must see in from outside: clear glass below, coloured glass above.

### bastion_wall (4 x 2, 8 high)
A battered foot of large dressed stone, above it brick in a pattern of diamonds between stone bands, steel straps with wedges across the joints; on top a parapet with merlons on pointed corbels, a walk behind it with a stone floor, an arrow slit. Tiles without a seam to left and right and turns a corner with itself. The front has one pointed blind arch, as every wall of ours. States: whole; cracked (straps sprung, a corner of bricks fallen); broken (a ragged hole through the brick, the steel bent).

### portcullis (4 x 0.6, 5 high; way through 2 wide, 3 high)
Too low for one grate, so it has **two grates that slide past each other**: the front one drags the back one after it. Flat riveted bars, points of steel at the foot, carved piers. Above, behind an open pointed screen, a chain drum with counterweights in slots in the piers, and an escapement that lets it fall in measured clicks. `open` 1: way free, 0: shut. State wedged: an iron wedge in the slot, the grate half a metre up and askew by a finger.

### alarm_bell, the Great Alarm Bell (5 x 5, 12 high)
Four slim raking legs of oak bound in gilded steel meet in pointed arches; between them, not in a tower but free in the open, a **bronze bell 2.2 m across** on a carved headstock with a full wheel. Under it the hammer works: a drum with pins, a spring barrel, a fly with two vanes. Round the bell's mouth hangs a ring of twelve small bronze shutters, the same as the iris of the raid gate: through it the sound goes to the other world, and it opens when the bell rings. A small lead roof with a lantern. States: ready; ringing (full swing, hammer, shutters open); felted (a wrapped clapper, the hammer tied).

### mirror_tower, the Mirror Watchtower (5 x 5, 18 high)
A slender eight-sided stem of pale stone with an iron spiral stair round it, opening at 13 m like a flower into eight ribs that carry a round platform. On it a **wheel of six brass mirrors**, each in a gimbal, turns slowly round a group of four oil lanterns, so that beams sweep over the land. At the foot, at eye height, a dial of the land with a pointer that is geared to the wheel. States: ready (turning); alarm (all six mirrors swing to one bearing, shutters flash); smoked (mirrors black, still).

## Stage 5

### clockwork_guard (1.2 x 1.2, 2.2 high)
A guard of damask steel and gilded edges, human height and width, lean, not a giant. Fluted plates hung on a clockwork body: between them springs, rods and small wheels show, in the pierced breast the heart glows amber. A closed helm with one pointed slit, no face. In the back a great **winding key** that turns slowly as it runs down. A glaive with a crescent blade. Joints are true ball, pin and sleeve joints, so that every limb is one stiff part: `pelvis, chest, neck, head, upper_arm_l/r, fore_arm_l/r, hand_l/r, thigh_l/r, shin_l/r, foot_l/r, key, weapon`, each a moving node with its middle in the joint, standing upright with slightly open arms. It is ours: calm, upright, well kept; the Unwound of the ruins are the broken ones.

### homing_stone (1.5 x 1.5, 2 high)
A tall pointed stone of white marble, split from tip to foot, its halves a hand apart and held by three gold rings. In the gap floats nothing: a **long needle of lodestone** hangs in a gimbal and always points home. The foot is a compass of blue enamel and gold stars let into marble, worn smooth where people arrive. States: ready (the needle swings a little); used (rings turn into one plane, the needle stands still, the stars light up).

### false_heart, the False Key Part (1 x 1, 1 high)
Must look exactly like a true key part in its cage from three metres: same cage, same glow, same beat (`hearth/dial.py` and wherever the heart is made). It stands on a low bronze foot with a clamp. Only close by, an attentive eye finds that it is hollow: a hair-thin seam, a tiny keyhole at the back.

### portal, the World Portal (18 x 6, 20 high)
**The face of the great clock with a way through it.** A ring of twelve keystones of dark stone and gold ribs, 14 m across, each with a star heart, standing in a cradle of two raking buttresses whose feet take the shafts from west and east. In the ring stands a face of blue enamel with gold stars: **ten leaves and a sill leaf**. Each leaf is a twelfth of a turn and folds in three like a screen against a twelve-sided frame; the two twelfths below the middle are five slats that sink through a slot in the bottom stones under the floor. Shut, no way is through, and the joints make three enamel rings round a great star; open, the leaves lie as packets 1.9 m deep against the frame on the north side and nothing stands within 5 m of the middle above the floor. Each part of a leaf only moves outwards within its own slice, so none can cross another. The slats rise and fall and the outer parts of the leaves turn (`motion="open"`); the inner two parts turn and shift together and need a table of their own. On the outer ring seven planets on arms go round at their own paces, driven by gears that show. A stair of nine shallow steps on both sides. `gate_1` marks the plane of the way.

## States

Agreed with the drawing side:

- `state="ready ringing"`: the part is drawn only in these states. Without it, always.
- The first node in level 0 carries `states="ready ringing cut"`, all states in their order; the game sends the number. The first one must look right with all others hidden; keep the others small. Walls: `states="whole cracked broken"`, by health.
- `runs="state"` on a part that moves by the table: its row starts when the state began, its turns are rounds a second. `once=True`: it stops at its end.
- Gates: the first two states are always `open shut`, then `wedged`. Their moving parts go from 0 to 1 with `open`: `amplitude` in degrees round `axis`, or with `rise` in metres along it.
- See-through glass (`glass_clear`) only on the still, only in the near level. All other panes are closed, painted glass in the game: put nothing behind them that has to be seen.

## State of the work (2026-12-22)

All fifteen have rough shapes and movement, as concepts: still, printing_house, raid_gate, tripwire, alarm_bell, portcullis, bastion_wall, carving_shop, blast_works, masters_hall, clockwork_guard, homing_stone, false_heart, portal, mirror_tower. None is judged, has far levels or is made for the game. Known weak: blast works and masters hall use far more than 8 surfaces.

## New machines (depth)

Rough concepts. The data has no entry for them yet, so their sizes and openings are chosen here.

### fractionating_tower (8 x 8, 18 high), stage 3
A column of three swelling copper drums, each slimmer, on a round fire of cut stone, with a crown wheel and flying balls on top. Each drum gives its product along a bough of its own to a ball of glass: a candlestick with three unequal lamps. A dial with three hands' places stands before the south side; in the states `first second third` its hand points to the chosen product, that valve stands open and an amber lantern burns over that ball. An eccentric on the shaft works the pump. Shaft west to east, 2.2 north of the middle; pipe in north; pipes out west (one) and east (two), all at 2.5.

### pattern_loom (12 x 10, 9 high), stage 4
An upright loom in a frame shaped like a lyre. High up a drum of three sides bears the three patterns (wheel, pointed arch, star); the side to the south is being woven and grows on the broad web below. States `first second third`: the drum turns by a third (runs by the state, once). Comb, heddles, shuttle and a long pendulum move; a wheel winds up the cloth. Thread comes in by a belt from the south west to a rack of spools, rolled cloth leaves north east. Shaft 1.25 north of the middle.

### clockwork_assembler (14 x 12, 11 high), stage 4
A great crook reaches from the north over a round setting table and holds the master wheel and the ram. Three belts from the south, three arms: they swing over only together, when the slowest part has arrived; meanwhile the others hold theirs, their queues stand and a flag rises at the empty belt. One round is eight turns. The movement leaves north. Shaft 3.4 north of the middle.
