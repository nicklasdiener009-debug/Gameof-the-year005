# World and terrain

**2026-12-21, one height every 2 m, the whole map in memory.** 4,096 by 4,096 heights take 34 MB, less than the trouble of loading them in pieces. So a server knows all land at any moment, and only what stands on it is put up around the player. Other way: tiles from disk; needed only for a much larger map.

**2026-12-21, two flat triangles per square, the same in the simulation and in the picture.** The simulation answers in whole millimetres. `ride.gd --check` lays a sheet 3 cm below and one 3 cm above to show that the drawn land lies between them.

**2026-12-21, no mesh is built while riding.** A few hundred copies of one flat square read the heights on the graphics card, finer near the eye. Building a mesh per tile took 7 to 12 ms on the main thread in an earlier test, this takes 0.04 ms a frame.

**2026-12-21, trees and rocks are part of the map pack.** They stop a body, so the server must know them. Their look is the client's own business. Felled trees will be changes on top of the pack, kept in the save.

**2026-12-21, roads cross rivers through fords** 35 cm deep, until bridges can be built.

**2026-12-21, grass, bushes and small stones are placed by the graphics card.** They sit on a grid that follows the eye, and the shader looks up what the ground is. Nobody can bump into them, so the simulation doesn't know them.

**2026-12-21, one ore valley is shaped by hand** for the first yard: a level place, a brook that drives the water wheel, a wood behind the wall. `world/shaped.json` says where; heights stay in the same pack.

**2026-12-21, all pictures of ground and plants are made by our own script** and lie next to the map, outside git. The style can change there without touching the land.

**2026-12-21, the land is painted, not photographed.** `make_textures.py` goes over every picture with a flat brush, in the colour and in the height, so that light catches the strokes. Few large leaves, deep earthy colours, shapes a little stronger than real.

**2026-12-21, hills break into crags, and footpaths lead through them.** Roads and brooks keep their gentle ground. `build_map.py` cuts a path to every camp and place that would be out of reach. Eight on the coast stay out of reach on foot, and the town is on an island.

**2026-12-22, a site belongs to the first team that puts a machine, junction or line there,** until the last such thing is gone. Before, a stranger's chest on a site was enough to take the picture of the factory away from its owners. Walls and floors claim nothing, and anybody may put them anywhere. Whose site it is follows from what stands there, so it is not saved, and a save with two teams on one site is refused. A line must not lead over the site of another team either; one that was there before that team came stays.

**2026-12-22, only an empty start site can lapse.** A site where something of its team stands stays theirs, however long nothing works there: otherwise two teams would share it, and somebody would see into the other's chests. So the 24 hours matter only where nothing stands, and that is the start site. It is kept that long after a machine last worked there, or after the team began. Then anybody may build there, the old team too. The last tick with a working machine, looked for every 10 s, is in the save. For a team that nobody has joined yet, its place is kept. Not solved: one chest holds a site for ever. Other way: let what stands idle be taken down by others, which is a rule for raids.

**2026-12-22, five sites a team, the start among them.** `sites_per_team` and `site_lapse_hours` are balance numbers. Once an empty start has lapsed it doesn't count any more.

## Measured on 2026-12-21

4 shared cores at 2.1 GHz, no graphics card. The first map, 147,000 trees and rocks.

| | |
|---|---|
| Reading the pack (18 MB), making the pictures for the graphics card | 0.3 s |
| Until the land stands | 0.45 to 0.65 s |
| Memory of the whole client, without drawing | 347 MB at most |
| Following a rider at 10 m/s, with the detailed plants, per frame | 0.19 ms in the middle, 99% under 0.36, worst 1.7 |
| The same over 2 km with the first simple shapes | 0.04 ms, 99% under 0.08, worst 1.6 |
| Simple shapes at 40 m/s | 0.05 ms, 99% under 0.13, worst 0.7 |
| Drawn in the yard of the ore valley, full renderer | 1.3 million triangles in 165 draw calls, and 0.6 million in 51 for the shadows |
| Pictures on the graphics card in that view | 344 MB, not compressed yet |
| Height at a place, for the simulation | 0.1 µs |
| Trees and rocks around a body | 0.5 µs |

**Not measured:** anything on a real graphics card: pictures a second, and hitches from sending new trees to the card.
