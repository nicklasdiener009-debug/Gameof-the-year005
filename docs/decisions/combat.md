# Decisions: combat

- 2026-12-22: Blades have a real place, weight and speed, but they only decide whether something is reached. Whether a blow counts is decided by fixed rules: committed strike, guard on the right side, stamina. Freely timed blade damage felt random.
- 2026-12-22: The guard is judged when the blow lands on the defender's own screen, and what follows starts for both after the longer of the two delays, at most 20 steps (333 ms). The one with the faster connection gets half of the extra time too, or pretending to be slow would pay.
- 2026-12-22: Combat has its own geometry with 1/100 mm and 1/1000 degree. The whole mm and 16 bit turns of `ff_base` are too coarse for a blade that is moved up to 48 times a step.
- 2026-12-22: Every number is in `content/data/balance/fights.json`, with ids that start with `fight_`. The crate refuses to start when one is missing.
- 2026-12-22: A parry is an act of its own: with the guard up, press strike at most 6 steps (100 ms) before the blow lands. Too early leaves the guard out of place for 15 steps. Raising the guard at the last moment is only a block, so tapping gains nothing.
- 2026-12-22: A player's delay is the least one seen in this and the previous half minute. Claiming to have seen less than usual gains at most 2 steps, less than a guard needs to come up.
- 2026-12-22: Stepping aside counts only for the defender's own steps since the blow landed, never for how the blow shoved them. With the shove counted, heavy hits on slow connections vanished.
- 2026-12-22: Who is moved first changes every step, and blows that landed before their owner fell still count, so both can fall. Otherwise one of the two places in the list, or the faster connection, has an advantage.
- 2026-12-22: 500 ms from the commitment to the contact, not 450. At 450 a little more time to react decides fights.
- 2026-12-22: Measured with computer fighters of equal skill, 200 fights each (give or take 7 points): the one with 30 ms wins 57% against 100 ms and 51% against 200 ms. Strong beats middle 59%, middle beats beginner 83% (before the last change of numbers). A fight takes about 35 s.
- 2026-12-22: Not solved: a player who fakes a steady delay can't be told from one who has it. Faking 100 ms won 33% and 48%, faking 200 ms 51% and 64%, for strong and middle fighters who don't change their play for it. A person who does could gain more.
- 2026-12-22: Not in this version: more than two fighters at once, uneven ground, walls, other weapons than one sword, armour, colours, healing.
