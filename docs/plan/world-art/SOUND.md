# Sound plan

Status: proposal, 2026-12-21. Built as `crates/sound` on 2026-12-22, see its README; checks 1 and 2 below pass there. Check 3 is open: nobody has listened to it yet.

## In one line
Your factory is the music, and the moment something is wrong you hear the hole in it.

## What the sounds tell you, loudest first

| Rank | Sounds | You learn | Heard from |
|---|---|---|---|
| 1 | blade on blade, blade on armour, hit on you, breath | blocked, hit or tired | 40 m |
| 2 | footsteps, armour, door, portal | someone is near, where, how heavy | walking 12 m, running 30 m, plate +50% |
| 3 | blows on wood or stone, cracking wall | your wall is under attack | 150 m |
| 4 | a machine that stops, starved, blocked or without power | where the line is broken | 40 m |
| 5 | machines that run | which kind, how fast | 25 m |
| 6 | belts, wind, water, birds | where you are | near |

A higher rank turns the lower ones down for as long as it sounds: rank 1 to 3 lower the factory by about 12 dB. So a loud factory never hides an enemy. Distances are starting values.

## Ground
Each surface has its own step: grass, soil, gravel, wood, stone, water, snow, metal grate. Gravel is the loudest, twice as far as grass. It is a building piece, so a gravel path is a cheap alarm that a team must think of itself.

## Alarms come late
Early on a team hears only rank 2 and 3, and only when close. Bells, tripwires, geese and signal fires are found on expeditions or come at about 80 hours. Each has a sound nothing else uses, so nobody mistakes one for the factory.

## The factory
- Each machine kind has one short loop whose beat follows its real speed (see the last column of [SHAPES.md](shapes/SHAPES.md)). Neighbours start at different moments, so many of them become a rhythm and not one loud pulse.
- **Four states:** running is a steady beat. Waiting for goods is a slow empty tick. Blocked is one heavy clunk, then a creak every few seconds. No power is a falling whirr, then silence.
- After ten minutes the creak of a blocked machine stops, so an unfinished corner doesn't nag. The signal arm still shows it.
- The nearest 24 machines sound by themselves. The others merge into one layer per 128 m tile, mixed from what runs there. At most 48 sounds at once: 24 machines, 16 people and fights, 8 surroundings and music.

## Places
- **Home world:** open air, long echo from hills, evening crickets.
- **Drowned salt mine:** drips, long echo, water that rises. The hoist can be heard on the whole map for 45 seconds.
- **King's road:** wagon wheels are heard 200 m away, so everyone can follow them without a marker.
- **Abbey:** wind in the ruins; the crypt swallows sound.

## Fair for everyone
- Every sound that matters also has a picture: signal arm, dust, an optional ring that shows the direction.
- Separate volume for fights, factory, surroundings and music. The factory can be made quieter without losing rank 1 to 4.
- The server sends a sound only to players who could hear it, so a changed game can't reveal footsteps from far away.

## Music
Rare and short: a new stage, the start of a raid hour, evening, the ride home. Lute, fiddle, frame drum, low voices. None during fights, because you need your ears.

## What we need

| Group | Pieces | Source |
|---|---|---|
| Steps: 8 surfaces, 6 each | 48 | free sets, gaps recorded or made |
| Weapons, armour, body | about 60 | free sets |
| Machine loops and 4 states for 27 machines | about 60 | made by our own script from short free recordings |
| Walls, doors, alarms | about 30 | free sets |
| Surroundings | 12 loops | free sets |

## Checks
1. A test scene counts sounds at once with 2,000 machines: never above 48.
2. A test mixes a full factory with footsteps 15 m away: the steps must be at least 6 dB above the factory in the range of 1 to 4 kHz.
3. People with closed eyes say which of four machines is blocked. Goal: 9 of 10 right.
