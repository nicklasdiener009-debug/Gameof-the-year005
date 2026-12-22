# Decisions: content data

- 2026-12-21: The text tables in `content/source/` are the original; `content/source/build.py` makes `content/data/` from them. Never edit `data/` or `extra/` by hand. `sh content/check_all.sh` rebuilds everything and runs every content check in about 20 seconds.
- 2026-12-21: `content/extra/` holds what format 1 has no kind for yet: machine parts, expedition crates, team sizes, ready-made plans and texts. It moves into `data/` once the format has those kinds.
- 2026-12-21: Every machine opening sits on the 50 cm building grid, and building pieces share a 4 m storey.
- 2026-12-21: No part for a machine slot may win more than 75% of the time in its slot, and none may be without a downside. `content/setups.py` fails otherwise.
- 2026-12-21: The story is told in notebook pages, one per unlock, plus a goal and an ending per stage (`content/source/story_en.txt`). It never explains a rule of the game; the lesson does that, so a player can skip the story and miss nothing they need.
- 2026-12-21: A better machine tier costs the materials it shows. The third tier is bronze, because brass is first made in stage 4.
- 2026-12-21: Belts carry 60, 100, 150, 300, 400 and 600 a minute. Slower belts make players split and rebuild lines more often, goods stay readable, and fewer pieces move at once.
- 2026-12-21: Engines get better tiers without a key part, so stealing one thing never takes the force from a whole factory.
- 2026-12-21: A tier of an engine reads `speed_pct` as its force and `power_pct` as its use of fuel and water, both compared with the plain engine.
- 2026-12-21: The 30 guild clocks stand on places to discover that have ore in reach. The five regions gain the same within 4%, measured as ore places in reach times strength. Moving a place on the world map needs `content/trips.py` to pass again.
- 2026-12-21: An expedition crate belongs to the stage of the player who opens it, and goods, key parts and machine parts together never pay back more than half the time away.
- 2026-12-21: Every recipe has one line on what you see happen in its machine, and one motion out of 18 (`content/source/watch.txt`). `extras.py` fails when a recipe has none, or when its machine has no tool for that motion. So a recipe can only sit in a machine that could really do it.
- 2026-12-21: Recipes moved to machines that fit: metal is beaten to foil, sheet and plate in the Trip Mill, painted and gilded parts are made in the Grand Workshop instead of the Still, and thread is spun in the Weaving Shed when two fibres are mixed. A Planet Sphere now needs brass for its body.
