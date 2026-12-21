# Look and sound

Status: proposal, 2026-12-21, for PC. Picture: [look.png](look/look.jpg), a sketch in simple shapes and not from the game engine. Free assets: [assets.csv](assets.csv), what is missing: [assets-gaps.md](assets-gaps.md).

## In one line
A bright, hand-built medieval toy world: simple shapes, flat colours, warm evening light, and machines whose moving parts you can follow with your eyes.

Why: it stays readable with thousands of machines, it is cheap to draw, small teams can make it, and it matches the free assets.

## Readable at three distances

| Distance | What you must be able to tell | How |
|---|---|---|
| Near, up to 60 m | what goes in and out, what turns | open workshops, real goods on belts, gears and shafts |
| Middle, up to 200 m | what kind of machine, is it running | roof colour, signal arm, smoke |
| Far | whose site, is it in trouble | outline, banners, state of the walls, signal fire once a team has one |

- **Roof colour = kind.** Straw: digs or drives. Slate: fire and metal. Green: wood and cloth. Clay tile: assembles or stores.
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
| Common machine: near / middle / far | 800 / 200 / 40 triangles |
| Belt piece, good on a belt | 100, 60 (12 beyond 60 m, painted on beyond 150 m) |
| Triangles in view | 3 million |
| Draw calls | 1,500 |
| Materials for all machines together | 4, sharing one colour sheet |
| Lights that cast shadows | sun only; fires glow without shadows |

Rules that make this work:
1. **Many copies, one call.** All machines of one kind on one 128 m tile are drawn together. Godot's manual says such a group is [always or never drawn as a whole](https://docs.godotengine.org/en/stable/tutorials/performance/using_multimesh.html), so groups must stay per tile.
2. **Movement happens on the graphics card**, driven by speed and start time. No skeletons on machines.
3. **Far sites become one simple shape** each, [swapped by distance](https://docs.godotengine.org/en/stable/tutorials/3d/visibility_ranges.html).
4. Belts scroll their surface; the goods on them come from the simulation.

The sketch shows why rule 1 matters: about 100,000 triangles, but over 3,000 draw calls for eight buildings, because nothing in it is grouped. First test in the engine: 2,000 machines and 4,000 belts in one view.

## Sound

- **Your factory is the music.** Every machine kind has a short loop, and its rhythm follows its real speed. A healthy line sounds steady. A blocked one falls silent, and you hear the hole.
- **Never thousands of sounds:** the nearest 24 machines play by themselves, the rest merge into one layer per site made from what is running there. Limit 48 voices.
- **Fear:** blows on your wall, later in the game an alarm bell, horn for crossing into wild land, footsteps and armour before you see anyone. These are always louder than the factory.
- **Fight sounds inform:** blocked, hit and out of breath each sound clearly different.
- **Music is rare:** a new stage, a raid, evening, the ride home. Lute, fiddle, frame drum, low voices.

## Assets

52 free sets and sounds are listed with source and licence: 42 public domain (CC0), 4 open fonts, 3 that need a credit line, 1 to avoid (share-alike), 2 with their own terms that must stay out of a public repository. 51 licences were read at the source, mostly through stored copies, so check again at download. One is unverified (Kenney Impact Sounds). Nobody has looked at the models or listened to the sounds yet.

Start with KayKit Medieval Hexagon, Adventurers and Character Animations, Quaternius animals, Kenney Castle and Nature kits. We build ourselves: machines, gears, shafts, belts, carts and harness, from about ten shared parts. Nothing was bought, and nothing comes from Satisfactory, Rust or other games.
