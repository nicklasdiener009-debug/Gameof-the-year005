# Expedition maps

Status: proposal, 2026-12-21. All numbers are starting values from calculations. Nobody has played a map yet.

Same for all three: 25 minutes, 12 solo players, 6 duos or 4 squads of 4, eight possible exits of which two open at minute 8, a third at 14 and a fourth at 20. Players see on the map which exits are open.

| Map | Feels like | The clock | Its own loot |
|---|---|---|---|
| Abbey (first map) | ruins above, crypt below | exits only | drawings, recipes, treatments |
| Drowned salt mine | dark, three levels, narrow | water rises | key parts, survey maps, rare ores, machine parts |
| King's road | open country, long views | a wagon train drives through | rare goods of other regions, defence plans |

Each map has its own strength, so a team picks the one that helps its factory now. The king's road also helps a team that nobody wants to trade with. Before leaving you can take a **commission** (one kind of thing you need), which makes that kind more likely.

## The drowned salt mine
Data: [salt-mine.json](salt-mine.json), check: [salt-mine-check.txt](salt-mine-check.txt).
- Twelve entrances around the edge, down through the galleries to the deep level with the best loot, 50 to 72 seconds away.
- The deep level is under water at minute 15, the middle level at 21.
- Blocking a single tunnel never shuts anyone in: there is always a second way.
- The cage to the surface is quick, but its winch runs 45 seconds and everyone hears it.

## The king's road
Data: [kings-road.json](kings-road.json), check: [kings-road-check.txt](kings-road-check.txt).
- 1.24 km by 420 m. Three guarded wagons set out at minute 3, stop at the toll bridge at 7:36 and at the inn later, 90 seconds each, and are gone at 18:10.
- First wagon: drawings. Second: weapons and key parts, best guarded. Third: rare goods from other regions.
- Three ways to play: rob the wagons, search the farms meanwhile, or wait for the robbers.

## Is a trip worth the time?
[payback.py](payback.py) uses the content checker as the player. It counts only two finds: a survey map (ride straight to a raw material) and a master's drawing (40% less planning for two recipes). A player who gets out has a 60% chance of one. Crates with goods come on top and pay about 20% of the time away. Weapons, key parts and lost gear are not counted.

| Typical team, a tenth of the time away | Hours back per hour | With crates |
|---|---|---|
| solo, half the trips succeed | 0.63 | about 0.8 |
| duo | 0.61 | about 0.8 |
| squad | 0.52 | about 0.7 |
| only 30% succeed | 0.40 | about 0.6 |
| 70% succeed | 0.94 | about 1.1 to 1.2 |

The goal is 0.4 to 1.1: a trip almost pays for itself, and the thrill, weapons and rare plans are the profit. The factory stays the main thing. A slow team gets more back (1.19 before crates), which helps it catch up.

## Next
1. Walk each map in simple blocks with two players.
2. Bots run the routes and count who meets whom, and when.
