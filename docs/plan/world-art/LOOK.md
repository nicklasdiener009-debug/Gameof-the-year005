# Look

Status: working choice, 2026-12-21. More detailed and customizable than the first sketch, which it replaces.
Pictures: [forge yard](look/style-forge-yard.jpg) and [what players can change](look/customization.jpg), both still images rendered in Godot 4.8 from our own scripts. Related: [customization](CUSTOMIZE.md), [characters](CHARACTERS.md), [machine shapes](shapes/SHAPES.md), [sound](SOUND.md), free assets in [assets.csv](assets.csv) with [what is missing](assets-gaps.md).

## In one line
A detailed, hand-built medieval world of worn oak, cut stone and wrought iron, where you can follow every gear, shaft and flame with your eyes.

- **Home world:** readable daylight, warm evenings. You must be able to read your factory at a glance.
- **Expeditions and raids at night:** darker and grittier. Mist, wet stone, torchlight, few colours besides the loot. Same models and materials, other light and weather.

## Materials

| Material | Looks like | Used for |
|---|---|---|
| Oak: worn, pale, dark | strong grain, rounded edges, paler where hands and ropes rub | posts, wheels, belts |
| Stone: grey, sand, dark | separate blocks with worn edges, a little moss | bases, walls, paving |
| Brick | smaller blocks, soot near fire | furnaces, chimneys |
| Wrought iron | dark, hammered, a little rust | straps, bolts, chains, gear rims |
| Steel and brass | brighter, scratched | blades and armour, bearings and trim |
| Plaster, leather, cloth, shingle | stained, stitched, layered | walls, bellows, banners, roofs |

- Texture density: about 512 pixels a metre near the player's hands, 256 elsewhere.
- Wear lies in the shared textures. Tint and dirt come from colours stored in the model, so one material serves many machines.
- All textures come from our own script, so there is no licence to track.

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

Main reference: 1920 by 1080, 60 frames a second, 8 GB of video memory. In the November 2026 Steam survey [half of all players use 1920 by 1080](https://budgetloadout.com/average-gaming-pc-specs/), and 8 GB is the most common amount (October figure). The game must also run on the person's MacBook. All limits are starting values and **not measured yet**.

| Thing | Limit |
|---|---|
| Machine: up to 25 m / 70 m / 200 m / further | 12,000 / 2,500 / 400 / 40 triangles |
| Belt per metre, same distances | 300 / 60 / 12 / 2 triangles |
| A good on a belt | 60 (12 beyond 60 m, painted on beyond 150 m) |
| A character: near / far | 25,000 with armour / 3,000 |
| Triangles in view | 3 million |
| Draw calls | 1,500 |
| Materials for all machines together | 4, sharing one colour sheet |
| Lights that cast shadows | the sun and the 4 nearest fires; the others only glow |

Rules that make this work:
1. **Many copies, one call.** All machines of one kind on one 128 m tile are drawn together. Godot's manual says such a group is [always or never drawn as a whole](https://docs.godotengine.org/en/stable/tutorials/performance/using_multimesh.html), so groups must stay per tile.
2. **Movement happens on the graphics card**, driven by speed and start time. No skeletons on machines.
3. **Far sites become one simple shape** each, [swapped by distance](https://docs.godotengine.org/en/stable/tutorials/3d/visibility_ranges.html).
4. Belts scroll their surface; the goods on them come from the simulation.

**Estimate, not a measurement:** a site of 2,000 machines seen from inside, with about 6 machines within 25 m, 40 within 70 m, 300 within 200 m and the rest beyond, comes to roughly 330,000 triangles for the machines. The first forge yard picture used 1.5 million for one small yard, because nothing in it was simplified by distance. Real frame times have to be measured on a real graphics card; "Draw huge moving factories smoothly" is the work that does so.

## Assets

52 free sets and sounds are listed with source and licence: 42 public domain (CC0), 4 open fonts, 3 that need a credit line, 1 to avoid (share-alike), 2 with their own terms that must stay out of a public repository. 51 licences were read at the source, mostly through stored copies, so check again at download. One is unverified (Kenney Impact Sounds). Nobody has looked at the models or listened to the sounds yet.

Start with KayKit Medieval Hexagon, Adventurers and Character Animations, Quaternius animals, Kenney Castle and Nature kits. We build ourselves: machines, gears, shafts, belts, carts and harness, from about ten shared parts. Nothing was bought, and nothing comes from Satisfactory, Rust or other games.
