# World art and look: handover (2026-12-22)

Paused by the coordinator. Branch `world-art/own-sky` (pull request 75, draft) holds our own sky.

## State
- Sky: clouds softened near the sun, high clouds without hard edges. Not yet seen in Unreal since that change.
- Building pieces for stages 1 and 2 exist; timber door and workshop door now have a separate leaf (node `<id>_leaf_lodN`, extras `motion: open`, hinge west, 90 degrees). Portcullis not made.
- Player: work clothes, padded, riveted and plate, as high-detail source models with character sheets. The characters thread owns them from here; design changes come to this area.
- Smelting Hearth corner: first strict judgement failed (6.5 and 5 of 10). Second judgement waits for the Mac's picture of job `corner4`.
- Reference pictures with licences for the judge are collected.

Large files are in the project's shared folder, not here: `world-art/` (sheets, references, pieces, pieces-doors, showpiece) and `characters/clothes/`.

## Next
1. Look at `corner4`, `models_hearth_4` and `houses2` when drawn; judge again with the references.
2. Sky: check in Unreal, then mark pull request 75 ready. The weather thread takes over `FFSky.cpp` and `light.json` after it is merged.
3. Character sheets to the progress page and to the sword fighting thread.
4. Portcullis leaf; windows and chimneys as pieces.
