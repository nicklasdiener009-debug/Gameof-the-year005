# Sunken Abbey buildings: handover (2026-12-22, evening)

Branch `claude/project-thread-5thha4`, no pull request. First shapes, never seen in Unreal.

**Done.** `world/abbey/DESIGN.md` (idea, fight rules, limits), tools (`record.py`, `stage.py`, `look.py`, `check.py`, `surfaces.py`), pieces for every building (`shared.py`, `church.py`, `crypt.py`, `halls.py`, `village.py`). `check.py` finds no faults in any of the 16 buildings and `look.py count` none over its triangle limit. Far levels that come out too heavy are thinned automatically (`look.thinned`).

**Run.** Python with `bpy==5.0.1 pillow scipy meshoptimizer`. `surfaces.py FOLDER` needs the shared scans and `materials.json` in FOLDER (project files, `world-art/showpiece/materials/`); set `FF_SURFACES=FOLDER`. Then `python check.py <buildings>` and `python look.py place OUT.jpg <building> --eye .. --on ..`.

**Waiting on the terrain thread** (asked): the village house whose stairs block its west door, a pillar box for the fountain's clockwork column (left out until then), and whether market stalls get post boxes for canopies.

**Full and alive.** `dressing.py` lays flat litter, cold camps, dry vines, banners, hanging chains, candles and crows over every building. It still reads empty: waist-high clutter needs boxes from the plan (the terrain thread was asked).

**Direction now.** The person wants concepts (designs, rough models, pictures) and nothing finished for Unreal yet. Extraction maps grow to about 2 x 2 km: keep the buildings, lay out nothing further on the 600 m map until the new plan of "Plan the world map and look" is there. Progress page: `corner/460`-`479` (460-479 all used; take a new range before adding more).

**Also concepts (no Unreal).** `clutter.py`: six cover sets for any extraction map, each filling one plan box (size in its first line). `mine.py`: the drowned salt mine's headframe, winch house, adit, gallery length and brine wheel. Picture them with `python look.py pieces OUT.jpg <names>`. Neither is placed on a map yet.

**King's Road concepts.** `road.py`: guard wagon, inn, toll bridge with the keeper's hut. The salt mine now uses the laid surfaces `rock` and `salt` (run `surfaces.py FOLDER rock salt`).

**From the terrain thread.** It moved the stairs off the west doors, added a fountain pillar, stall posts and cover clutter; all of that is held, not merged (patches and map files in the project files, `terrain/maps/abbey/held/`), because the layout waits for the 2 km plan. The abbey there is the centre district, about 340 m across, open on all four sides.

**Interiors.** `world/abbey/rooms.py`: five rooms, each one list of size, doors and furniture, from which both the models and the rough collision boxes come. `python rooms.py` checks that a 70 cm body reaches every door from the first one and writes `rooms_boxes.json` (for Unreal or the plan later). The taproom sits inside the inn (`inn_furnished`); the abbey and mine rooms stand by themselves until the map plan gives them a place. `look.py pieces` lights their lamps and draws `cut_<room>` with low walls.

**Loot.** `world/abbey/loot.py`: five containers (one per loot tier) and six set pieces, with rough collision sizes. `python loot.py` writes `loot_places.json`: what every place of the big map, the King's Road and the salt mine gets (a first proposal, by place, not by coordinates).

**Loot spots.** `loot_spots.json`: a spot for each of the 286 containers and set pieces (map, place, piece, tier, x and y or z in that map's own axes, turn, mine level). Spread round each place without touching one another. `python spotcheck.py` fails on a spot in water, on a road, in the gorge, off the map or in an abbey wall; it states what is unknown per map (no walls on places without a building). `shells.py` gives rough building shells (walls, two door gaps or more) for the places without a plan and a chamber per mine room; `loot.py` writes them to `building_shells.json` and the check counts their walls and doorways. They are placeholders. `python loot.py <places.json of the big map>` rewrites it (also copied to the project files, `world-art/loot/`).

**Rough pictures.** Project files, `world-art/abbey/pictures/`.

## Designed buildings, big map
- `world/abbey/bigmap.py`: every shell of the big map now has a designed building (walls = `shells.walls`, ornament above heads); landmarks bring their own solid boxes (`LANDMARKS`, also in `building_shells.json` as kind `landmark`). Picture pieces: `scene_<place>`.
- Loot spots regenerated, `spotcheck.py`: 0 faults. Concepts only: no triangle limits, no far levels, not in Unreal.
- King's Road: barn, gatehouse, watchtower added (`road_...` picture pieces). Salt mine: `world/abbey/mineworks.py` builds all 30 chambers (`mine_...`), furniture boxes in `mine_cover.json` (run `python mineworks.py`), clear of the ways and loot spots.
- Galleries: `python minegalleries.py [picture folder] [--full]` digs one per plan link, writes `mine_galleries.json` (walls, ladders, ramps, exits) and checks that every chamber, loot spot and exit is walkable from daylight; `--full` (4 min) that no single link is the only way. `mineroofs.py`: ceilings, gallery pieces, `inside_...` views. Chambers with a way out got an outward door. `mineclimbs.py`: ladder shaft (head and foot, 12 m apart) and ramp (28 m, straight) with `cut_...` section views; ramps have two ends (`x,y` upper, `x2,y2` lower).
- Lamp notes from the fire and weather thread, not yet in the models: gallery lantern every 8 m on the right-hand post at 2.2 m (switchable as a run); crystal cave without lanterns, one warm lamp at the door; winding hall two braziers about 5 m either side of the headframe and the roof open above it for daylight.

## Interiors
- `world/abbey/interiors.py`: furnishes all 35 buildings of the big map and the King's Road (ground floor), writes `interiors.json` (cover boxes) and checks each can be walked through with every piece in reach. Cut-away pieces `int_<place>_<kind>`. The door-to-door way and loot spots stay free. Nine buildings have an upper floor at 3 m (`int_..._upper`; `upper`, `stair` in the json); the check walks it from the head of the stair. Landmarks have no interiors.

## Game data for the other two maps
- `python world/abbey/export.py OUTDIR` writes `kings_road.ffmap` and `salt_mine.ffmap` (and `.ffblocks`), same format as the abbey's. Flat land (road: cliffs round, road, knee-deep river, about 1100 trees; salt mine: none, it is underground; no ramp slopes). The road has hills up to 12 m that stay clear of road, buildings and spots. The abbey pack from `world/build_abbey.py` already draws with its buildings through `-FFMap=abbey.ffmap` (FFLand and FFBlocks); it has no `.regions` file of its own, so it takes the big map's region looks. The six upper floors are in the pack with their stairs, and the reach test walks each; mine levels side by side (level 2 450 m east, level 3 450 m west), `stairs` n and `stairs_down` n belong together. Mine entrances and exits are the eight adit mouths, `deep_exit` the cage. Guards: one beside the richest chest of a place with tier 3 or more.
- Checked with the game's loader and the abbey test's walking rules (every entrance, exit, stair, chest and guard reached, nobody stuck or outside). The test is not in `crates/` (world thread's folder): patch in project files `world-art/abbey-map/expedition_packs_test.patch`.

## Models in the game (2026-12-23)
- `python world/abbey/gamemodels.py OUT` writes the abbey's 216 pieces as `.glb` (level 1, 13 MB) and `abbey.ffmodels` (where the 14,707 copies stand, and which buildings they cover). Copy in the project files, `world-art/abbey-map/models/`; not in git.
- Not drawn by the game yet: `unreal/` still draws the plain blocks. The terrain thread was asked to import the meshes, place them as instances and leave out the blocks inside `over`. Collision stays with the blocks.
- Checked only in a Blender picture of the game's files (`abbey_models.png`), all pieces in one stone or timber look.
- `gamemodels.py` also writes `kings_road.ffmodels` (30 meshes, 13 MB) and `salt_mine.ffmodels` (66 meshes, 97 MB, thinned to 30,000 triangles each); same format, meshes in the same folder. King's Road upper floors and stairs are part of its building models, taken from the pack's boxes. No picture or test of these two.
