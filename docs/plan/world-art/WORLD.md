# World map plan

Status: plan, 2026-12-21. Decided by the person: PC, at most 5 teams of at most 4, no safety bubble, walls that you build and feed, a separate expedition map for solo, duo and squad. Not confirmed: the regions and their resources, the wild lands, every number here.

Pictures: [world map](map/world-map.jpg), [expedition map](map/expedition-map.png). Data: [map.json](map/walls_and_wild/map.json).

## Size: 8,192 by 8,192 m, about 43 km2 of land

| Reason | Fact |
|---|---|
| Engine limit | Godot's manual gives 4,096 m from the middle as the [largest recommended distance for a first-person game](https://docs.godotengine.org/en/stable/tutorials/physics/large_world_coordinates.html) with normal precision. 8,192 m across uses exactly that. Larger would need a special, slower build. |
| Comparison | Satisfactory's wiki gives [7.97 by 6.8 km including sea, about 5.4 by 5.4 km playable](https://satisfactory.wiki.gg/wiki/World). |
| Loading | 64 by 64 tiles of 128 m, the tile size in the project's map format. |
| Travel | See below. Half the size would put a neighbour 2.5 minutes away on horse, twice the size 10 minutes. |

Speeds used: run 5 m/s, horse 10, horse cart 8, rail 18, barge 10, raider carrying loot 3. Cart, rail and barge come from the content data. The horse is a slow gallop; real horses [canter at 16 to 27 km/h and gallop at 40 to 48](https://en.wikipedia.org/wiki/Horse_gait).

| From home to | Running | On horse |
|---|---|---|
| second site | 2:46 to 2:51 | 1:23 to 1:29 |
| rich site | 3:53 to 4:03 | 1:59 to 2:12 |
| mountain mine | 4:35 to 5:06 | 3:16 to 3:36 |
| border sites | 5:16 to 5:32 | 2:39 to 3:09 |
| lake shore | 4:24 to 4:29 | 2:13 to 2:19 |
| nearest other team | 8:36 to 8:59 | 5:03 to 5:26 |
| farthest team | 13:50 to 14:11 | 8:09 to 8:29 |

These come from a path search over the planned terrain, with slopes, rivers and roads. The spread shows how fair the five starts are.

## Layout

- **Middle:** a lake with an island town. The shared cathedral grows here and is visible from far away. Market. No fighting (proposal).
- **Five home lands**, one per team, 2.8 km2 each, with a river to the lake. Each holds three sites: home (everything stage 1 needs), second site, rich site.
- **Wild lands**, 28 km2 between and behind them. Ten sites: five mountain mines and five border sites. Veins are at least twice as rich, and the rarest ores are only here.
- **Mountain rim and sea** as the natural end of the world. No invisible walls inland.
- **120 places to discover** (ruins, caves, shrines, wrecks, towers, old workshops), at least 420 m apart, so something turns up about every 90 seconds of running. They hold other recipes and lore.

A team therefore has 3 sites at home and fights or bargains for a 4th in the wild.

### Resources
Names and shares are read from `content/data/regions`. Every region has all 13 basics. The rare ones exist in one region only, so I also put them, on top of the shares, at both borders of that region. A team that nobody trades with can still get the rare goods of its two neighbours in the wild. For the other two regions it needs the market or expeditions.

### Routes
- Cart roads from each home to all its sites, both borders and the lake: 830 to 3,440 m, 1:47 to 11:58. The long ones wind up to the mountain mines.
- Rail everywhere except the mountain mines, at most 5% slope: 850 to 4,000 m, 0:48 to 5:29.
- Barges from each home to the lake: 1.6 km, 2:41.

## Walls and raids

- Every site has flat room for a small wall ring (70 m radius, 440 m long) and a large one (180 m, 1,130 m). The size is the player's choice, because a longer wall eats more from the wall store.
- **408 of 418 veins lie outside even the large wall.** Mines, carts and belts to them stay exposed, so a team can always lose something. What a wall may protect is up to the raid rules.
- Raiders from other worlds arrive at five stone gates near the rim. They need 2:28 to 3:47 on foot to a border site and about 6 minutes to a mountain mine.
- A defender on horse from home gets to 9 of the 10 wild sites first. The exception is the border between Dyers' Meadow and Tar Marsh (2:39 against 2:28). Fix when the raid rules are set.
- Border sites are 86 to 89 seconds' run from the nearest home land, so about 2:25 for a raider carrying loot at 3 m/s.
- Two raid camps are marked per wild site, on different sides, about 2 minutes' run away, so an exit can't be blocked by standing at one spot. Camps for home sites follow the raid rules.

**Seeing the border at a glance:** boundary stones with the team's banner along the edge, green and tended ground inside, grey heath and dead trees outside, a different background sound, a horn when you cross, and a shield sign on screen. No glowing line and no dome.

## Four teams instead of five
List a region under `vacant_regions`. The land and its sites stay, but nobody starts there. Its rare goods stay reachable in the open region and at its two borders. The two neighbours get an advantage, so a market price limit is needed. Not simulated.

## Expedition map

First map, working name "The Sunken Abbey": a ruined abbey in the woods with a crypt below. 600 m across, 25 minutes, thrown away afterwards.

| Mode | Groups | Players | Nearest other start |
|---|---|---|---|
| Solo | 12 of 1 | 12 | 140 m |
| Duo | 6 of 2 | 12 | 271 m |
| Squad | 4 of 4 | 16 | 385 m |

Modes never mix in one round. For comparison, an older article puts Dark and Darker at [up to 18 players a map](https://thenerdstash.com/how-many-players-per-map-can-join-dark-and-darker-answered).

- Loot gets better towards the middle: grey and green at the edge, blue in between, purple in church, tower and infirmary, gold in the crypt.
- Every start is 54 to 63 seconds' run from the church.
- Eight possible exits at the edge. Two open at minute 8, a third at 14, a fourth at 20, picked at random and never the one next to your start. The hidden river exit is always open but needs a key found in that round.
- From any spot, two possible exits are at most 72 seconds' run away. Which ones are open is random, so the real way can be longer.
- Running past every place takes about 7 minutes. Nobody can empty the map in one round.

## Change it

    map/tools/mapgen.py CONFIG CONTENT_DATA_DIR OUT_DIR       builds heights, sites, veins, routes, times (4 s)
    map/tools/check_map.py CONFIG CONTENT_DATA_DIR MAP_JSON   checks all rules, exit code 1 when one fails
    map/tools/draw_map.py MAP_DIR OUT_PNG FONT_DIR            draws the picture
    map/tools/expedition.py OUT_DIR FONT_DIR                  the same for the expedition map

Order of regions, speeds, site distances, wall sizes and richness are all in the config. Seed 34 was the fairest of 48 tried: 26 passed every rule, and here the slowest team is at most 11% behind the fastest to any own site. The earlier version without wild lands is kept in `map/no_wild_lands/`.

**What this is not:** the terrain is a rough sketch with 16 m squares. The real map is shaped by hand on top of it, then the same checks run again. "Flat" sites get their natural shape back then. No playtest has happened.
