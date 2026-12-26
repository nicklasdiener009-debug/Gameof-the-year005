# World and overall picture: handover, 2026-12-26

**Finished in this branch:** undergrowth, wind and flyers, twice the trees, softer light and thinner haze, round shapes lit as round, and all 395 goods with real surfaces. Why and how: `docs/decisions/world.md` and `art.md`.

**Not checked:** nothing of it has been compiled in Unreal, seen in the running game or measured for frame time. The pictures so far are renders of the models, not of the game.

**To do before players see it**
- The new map (`world/map.json` names it) must be with both the server and the game.
- The goods set `models-5-goods` takes the place of `models-4-goods` in the art branch. The old set keeps working, but looks flat.
- Pictures and frame times at seven places: `make.py costs --place=game --out=FOLDER`, before and after. Goal 16.6 ms at the middle level. Then judge shadows, haze and the distance steps of goods (`SCREEN_SIZES` in `unreal/Make/factory.py`).

**Goods, how to build them:** `FF_SURFACES` names the folder with the scans. From `assets/source/models/fine`: `python goods/export.py OUT --menu MENU --part N/4` for N = 1 to 4 at once (about 2 minutes), and only when all four have ended `python goods/export.py OUT --sheet`. A sheet made earlier lacks cells. A good without a model: add it to `small_goods.py`.

**Open, not started**
- Trees that fall and rocks that visibly break. Chopping already gives wood, so what is missing: strikes until it falls, the fall, the stump, growing back, and felled trees kept by the server and in the save as changes on top of the map pack. Touches server and save, so it needs a review.
- Caves to explore on the home map.
- People who talk, and a story that is shown.
