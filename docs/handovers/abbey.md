# Sunken Abbey buildings: handover (2026-12-22, paused)

Branch `claude/project-thread-5thha4`, no pull request. Unfinished first shapes, never seen in Unreal.

**Done.** `world/abbey/DESIGN.md` (idea, fight rules, limits), tools (`record.py`, `stage.py`, `look.py`, `check.py`, `surfaces.py`), first pieces for every building (`shared.py`, `church.py`, `crypt.py`, `halls.py`, `village.py`). The church and halls work was cut off mid-way, so judge it from pictures.

**Run.** Python with `bpy==5.0.1 pillow scipy meshoptimizer`. `surfaces.py FOLDER` needs the shared scans and `materials.json` in FOLDER (project files, `world-art/showpiece/materials/`); set `FF_SURFACES=FOLDER`. Then `python check.py <buildings>` and `python look.py place OUT.jpg <building> --eye .. --on ..`.

**Faults left by `check.py`.** bell_tower 1 (storey foot in the way), crypt_hall 2 (screens), flooded_tunnel 1, cloister 1 (fountain works), mill 2, farm 3 (truss), charcoal_camp 5 (kilns unseen at corners), village 4 (stalls, one door bay). Church, graveyard, vaults, infirmary, workshop, brewhouse, lodge: none.

**Left, in order.** Mend the faults; `look.py count` for every building; rough pictures on the progress page (`corner/460`-`479`); draw the models in Unreal instead of the boxes (FFBlocks only needs to hide finished buildings, agreed with world and terrain); strict judgement; final surfaces after the showpiece passes; pull request without the "Requested by" line.

**Base.** The branch carries the stand-in boxes from a patch. Pull request 150 replaces that patch: once it is merged, move `world/abbey/` and this file onto main and drop the patch commits.

**Rough pictures.** Project files, `world-art/abbey/pictures/sheet0-2.jpg`.
