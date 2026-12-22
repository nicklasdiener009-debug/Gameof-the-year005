# Decisions: combat

- 2026-12-22: Blades have a real place, weight and speed, but they only decide whether something is reached. Whether a blow counts is decided by fixed rules: committed strike, guard on the right side, stamina. Freely timed blade damage felt random.
- 2026-12-22: The guard is judged when the blow lands on the defender's own screen, and what follows starts for both after the longer of the two delays, at most 18 steps (300 ms).
- 2026-12-22: Combat has its own geometry with 1/100 mm and 1/1000 degree. The whole mm and 16 bit turns of `ff_base` are too coarse for a blade that is moved up to 48 times a step.
- 2026-12-22: Every number is in `content/data/balance/fights.json`, with ids that start with `fight_`. The crate refuses to start when one is missing.
- 2026-12-22: Not solved: with computer fighters of equal skill, the one with 200 ms delay wins only about 30% against 30 ms. With 80 ms it is 49%. The rules area looks at it.
- 2026-12-22: Not in this version: more than two fighters at once, uneven ground, walls, other weapons than one sword, armour, colours, healing.
