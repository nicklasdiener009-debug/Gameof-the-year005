# World art and look: handover (2026-12-22, evening)

Paused by the coordinator: gameplay comes first, visuals later. Branch `world-art/own-sky` (pull request 75, draft) holds our own sky.

## State
- Sky: clouds softened near the sun, high clouds without hard edges. Not yet seen in Unreal since that change.
- Building pieces for stages 1 and 2 exist; doors have a separate leaf (node `<id>_leaf_lodN`, extras `motion`). The portcullis is modelled with its frame and a sliding grate.
- Interior objects (15: barrels, sacks, shelves, bed, table, lanterns, forge tools) are modelled and handed to the walking thread. Not seen in Unreal.
- Player clothes and armour exist as high-detail source models. The characters thread owns them; design changes come to this area.
- Smelting Hearth corner: first strict judgement failed (6.5 and 5 of 10). The second waits for the Mac's picture of job `corner4`.
- A plan for a full, living world is written and its tasks are with the owners.

Large files are in the project's shared folder: `world-art/` (sheets, references, showpiece/pieces, pieces-doors, props) and `characters/clothes/`.

## Next, when visuals go on
1. Judge the hearth corner once `corner4`, `models_hearth_4` and `houses2` are drawn.
2. Sky: check in Unreal, then mark pull request 75 ready. The weather thread takes over `FFSky.cpp` and `light.json` after the merge.
3. Windows, chimneys and the landmarks of the world plan.
