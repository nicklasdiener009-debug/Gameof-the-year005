# Sunken Abbey buildings: handover (2026-12-22, evening)

Branch `claude/project-thread-5thha4`, no pull request. First shapes, never seen in Unreal.

**Done.** `world/abbey/DESIGN.md` (idea, fight rules, limits), tools (`record.py`, `stage.py`, `look.py`, `check.py`, `surfaces.py`), pieces for every building (`shared.py`, `church.py`, `crypt.py`, `halls.py`, `village.py`). `check.py` finds no faults in any of the 16 buildings and `look.py count` none over its triangle limit. Far levels that come out too heavy are thinned automatically (`look.thinned`).

**Run.** Python with `bpy==5.0.1 pillow scipy meshoptimizer`. `surfaces.py FOLDER` needs the shared scans and `materials.json` in FOLDER (project files, `world-art/showpiece/materials/`); set `FF_SURFACES=FOLDER`. Then `python check.py <buildings>` and `python look.py place OUT.jpg <building> --eye .. --on ..`.

**Waiting on the terrain thread** (asked): the village house whose stairs block its west door, a pillar box for the fountain's clockwork column (left out until then), and whether market stalls get post boxes for canopies.

**Next.** Fill the abbey so it looks full and alive (the person asked): story things and signs of life that keep the fight rules (flat on the ground up to 12 cm, on walls and overhead above 1.9 m, small things on cover and roofs). Then draw the models in Unreal instead of the boxes (FFBlocks only needs to hide finished buildings, agreed with world and terrain), strict judgement, final surfaces after the showpiece passes, pull request without the "Requested by" line. Progress page: `corner/460`-`479` (465 onwards free).

**Rough pictures.** Project files, `world-art/abbey/pictures/`.
