# Decisions: content data

- 2026-12-21: The text tables in `content/source/` are the original; `content/source/build.py` makes `content/data/` from them. Never edit `data/` or `extra/` by hand. `sh content/check_all.sh` rebuilds everything and runs every content check in about 20 seconds.
- 2026-12-21: `content/extra/` holds what format 1 has no kind for yet: machine parts, expedition crates, team sizes, ready-made plans and texts. It moves into `data/` once the format has those kinds.
- 2026-12-21: Every machine opening sits on the 50 cm building grid, and building pieces share a 4 m storey.
- 2026-12-21: No part for a machine slot may win more than 75% of the time in its slot, and none may be without a downside. `content/setups.py` fails otherwise.
- 2026-12-21: The story is told in notebook pages, one per unlock, plus a goal and an ending per stage (`content/source/story_en.txt`). It never explains a rule of the game; the lesson does that, so a player can skip the story and miss nothing they need.
- 2026-12-21: A better machine tier costs the materials it shows. The third tier is bronze, because brass is first made in stage 4.
