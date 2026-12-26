# World and overall picture: handover, 2026-12-26

**Waiting to be merged, in this order:** #453 trees and bushes from pictures of leafy branches; #458 rock and mountains; #461 trees fall and rocks break; #467 models of gathered food. Why and how: `docs/decisions/world.md` and `art.md`.

**Not checked:** none of it has been compiled in Unreal, seen in the running game or measured for frame time. New C++: `FFFelled` and `HeightAt` in FFWorld (#461), `LeavesOver`, `Leaves` and `UnderLeaves` for lighter shade (#453).

**To do before players see it**
- Compile, then make the area `brook` anew (`make.py assets`): trees, rock material and the thinned shadow shapes come from there.
- The map that `world/map.json` names must be with both the server and the game.
- Pictures and frame times at seven places: `make.py costs --place=game --out=FOLDER`, before and after. Goal 16.6 ms at the middle level; the wood was at 18.3 ms before these changes. If it is still over, thin the extra trees near the eye at the middle level. The rock costs six more looks at a picture in the ground's material.
- Look at one tree and one rock going down with two players.

**Test pictures without Unreal:** `world/unreal/valley.py VIEW OUT [width] [samples]`, places in `preview_views.py`. Judge shapes, colours and how full a place is by them, not the light: the game's light comes from `unreal/Data/light.json`.

**Goods, how to build them:** `FF_SURFACES` names the folder with the scans. From `assets/source/models/fine`: `python goods/export.py OUT --menu MENU --part N/4` for N = 1 to 4 at once, and only when all four have ended `--sheet`. One new good: add it to `small_goods.py`, put the `goods_cells.txt` of the last time into OUT, export with `--only ID`, then `--sheet`; the places of all other looks stay.

**Open, not started**
- Caves to explore on the home map. Heights are a grid, so a cave is made of solids and blocks under or beside a slope, as the abbey's tunnels are (`world/abbey/`), with goods from `content/source/caches.json`; a hole in the ground's surface needs a rule in `crates/terrain` and in `FFLand`, and so a change of the map pack.
