# Look

Status: replaces the painted and the simpler looks, 2026-12-22. Being proven on one corner first: the Smelting Hearth with its belts and a piece of building, in Unreal. Other machines, buildings and regions follow when that corner passes a strict comparison with released games.
Related: [customization](CUSTOMIZE.md), [characters](CHARACTERS.md), [machine shapes](shapes/SHAPES.md), [sound](SOUND.md). The pictures in `look/` show older tries.

## In one line
**A clockmaker's workmanship at the size of a machine**, built by a medieval guild: real materials, exact joints, and a mechanism you can follow with your eyes.

## Shapes

- Real proportions. As slender as the load allows; fine parts beside large ones. Straight lines, small even rounding of 2 to 8 mm.
- Every part is held by something: a pegged joint, a collar, a wedge, a bearing. Nothing ends in mid-air, no gear without a partner.
- Forged and carved, not machined: flat bars with drawn ends, square nails, stone arches. No rows of equal bolts where a smith would use a collar, no ornamental cogs, no copper pipes without a job. Otherwise it turns into steampunk.
- Two shapes return everywhere: the gear and the pointed arch. Gears have 12 teeth or a multiple.
- The heart of a machine faces the player. At the hearth that is the wheel of twelve moulds, built like a clock.
- Goods stay visible from the belt through the machine and out again.
- The Unwound have no warm light: amber is ours, pale blue-green is theirs.

## Materials

Scans in the public domain, brought to one common brightness, with their source and licence recorded. Traces of use lie on top in the material, told by the vertex colours of the model (`unreal/Make/layers.py`): red a worn edge, green how open the place is, blue soot, alpha a number per piece so that no two beams or bricks are equal. Damp climbs up from the ground.

| Material | Average colour, linear | Roughness | Used for |
|---|---|---|---|
| Oak, dark oak | 0.10 0.06 0.03; 0.05 0.03 0.02 | 0.6 | posts, beams, cheeks of belts |
| Wrought iron, cast iron | 0.11; 0.06, both grey | 0.46; 0.56 | bars, hoops; furnace, bearings |
| Bronze | 0.30 0.17 0.07 | 0.40 | gears, air pipes |
| Brick | 0.17 0.07 0.04 | 0.82 | shafts, fields of walls |
| Cut stone | 0.22 0.20 0.18 | 0.78 | arches, plinths, floors |
| Slate, leather, lime | 0.05 0.06 0.07; 0.09 0.04 0.02; 0.42 0.39 0.32 | 0.5 to 0.9 | roofs; bellows and straps; mortar |

- Texture density: about 1,000 pixels a metre or more near the player.
- Hot metal is brightest in the middle and fades at the edges and corners first: pale yellow, orange, dark red, black.

## Light

Readable daylight for building, and dusk as the hour the game shows itself: low sun, cool sky, and the fire as the strongest light in the yard. Expeditions and raids at night are darker, with mist and torches, from the same models.

## Building pieces

On the 50 cm grid, walls 4 m high. A light oak frame carries; brick and carved stone fill it. Each joint shows how it was put together.

## Belts

Single slats 10 cm apart on two leather straps, running round drums at the ends: iron slats for hot goods, oak for the rest. A metre repeats exactly, so it can move without a jump.

## Readable at three distances

| Distance | What you must be able to tell | How |
|---|---|---|
| Near, up to 60 m | what goes in and out, what turns | open workshops, real goods on belts, gears and shafts |
| Middle, up to 200 m | what kind of machine, is it running | roof colour, signal arm, smoke |
| Far | whose site, is it in trouble | outline, banners, state of the walls, signal fire once a team has one |

- **Roof colour = kind.** Straw: digs or drives. Slate: fire and metal. Green shingle: wood and cloth. Clay tile: assembles or stores. These four stay the same in every style a player picks.
- **Signal arm = state.** Up working, level waiting for goods, down blocked, no arm and a lamp when there is no power. The position says it, so colour-blind players can read it too.
- **Motion = truth.** A gear turns only when the simulation says so, at the real speed.
- **Machines have their own outline:** tall chimney, big wheel, crane, drum. No two common machines share one.

## Walls: fed or crumbling

| State of the wall store | Look | Sound |
|---|---|---|
| Fed | clean stone, team banners, fires on top, roofed towers | calm crackling |
| Nearly empty | fires go out one by one, first cracks | loose stones, creaking |
| Empty | moss, gaps, torn banners, rubble on the ground | wind through the gaps |
| Under attack | stones break out, dust, splinters | heavy blows on wood and stone, heard close by |

Bells, signal fires and other alarms are late-game finds, so early on a team hears only the blows themselves. Attackers see the same signs. How much notice they give is for the raid rules.

## Weapon and loot tiers

Worn grey, Forged green, Fine blue, Masterwork purple, Royal gold (names proposed, not confirmed). Colour ladders are common in many games. Ours is shown the medieval way, as coloured metal on guard and pommel plus one to five studs, so nobody depends on colour alone. No light beams: loot on the ground gets a small ribbon in its colour. In a fight the outline of the weapon type matters more than the tier.

## Regions

| Region | Ground | Mark on the horizon |
|---|---|---|
| Greatwood | dark green, tall oaks | giant dead oak |
| Tar Marsh | grey-green, black pools | burning seep |
| Iron Hills | rust-red rock | split red peak |
| Stonevale | pale cliffs, sheep | white quarry steps |
| Dyers' Meadow | flower fields in red and blue | row of cloth poles |
| Wild lands | grey heath, dead trees | ruined towers |

## Budget for drawing

Main reference: 1920 by 1080, 60 frames a second, 8 GB of video memory. In the November 2026 Steam survey [half of all players use 1920 by 1080](https://budgetloadout.com/average-gaming-pc-specs/), and 8 GB is the most common amount (October figure). The game must also run on a small laptop (MacBook Air M5). All limits are starting values and **not measured yet**.

| Thing | Limit |
|---|---|
| Machine, four levels from near to far | 80,000 (150,000 at most) / 12,000 / 2,000 / 200 triangles |
| Belt per metre: up to 12 m / 25 m / 80 m / further | 2,000 / 300 / 60 / 12 triangles |
| A good on a belt | 60 (12 beyond 60 m, painted on beyond 150 m) |
| A character: near / far | 25,000 with armour / 3,000 |
| Triangles in view | 3 million |
| Draw calls | 1,500 |
| Materials for all machines together | 4, sharing one colour sheet |
| Lights that cast shadows | the sun and the 4 nearest fires; the others only glow |

The machine and belt limits are estimates of the area that draws the factory; it measures them next on the laptop.

Rules that make this work:
1. **Many copies, one call.** All machines of one kind near each other are drawn together.
2. **Movement happens on the graphics card**, driven by speed and start time. No skeletons on machines.
3. **The far levels count most:** hundreds of machines are seen there, one or two near by. Bolts and chain links exist only in the nearest level, after that in the relief picture.
4. The slats of a belt slide by one step and jump back unseen; from about 25 m a flat strip with a sliding picture replaces them. The goods come from the simulation.

## Assets

Surfaces come from Poly Haven and ambientCG, public domain (CC0), each recorded with its page. The free sets of simple, toy-like models listed in [assets.csv](assets.csv) no longer fit the look; its sounds and fonts still do. Machines, buildings, gears, belts and carts are our own. Nothing was bought, and nothing comes from other games.
