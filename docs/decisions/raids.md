# Decisions: fights and raids, the rules

Details and evidence: `docs/prototypes/combat-raiding/`. All numbers are starting values from computer players and need people to test them.

- 2026-12-22: Only a committed strike wounds. The side is fixed 450 ms before contact with a sword, longer with an axe. Freely timed damage felt random and could change in the last moment.
- 2026-12-22: A guard on the right side, up in time and with stamina left, always stops the blow. Damage is fixed per weapon and body part, there are no dice, and no blow kills from full health.
- 2026-12-22: A hit stops a wind-up, never a committed strike, and what follows from a blow starts for both fighters after the longer of the two delays, at most 300 ms. Other orders gave one side free time: the slower player won 32% or 81% in the model, against about 50% now.
- 2026-12-22: A colour step means 5% more damage and 4% less taken, so a better weapon wins about 56% per step and skill still beats four steps.
- 2026-12-22: Going out to raid gives a small bonus on tier 4 and 5 machines for three played days. A slowdown for teams that stay home was tried and moved few teams while costing peaceful ones 7% of their speed.
- 2026-12-22: Raiders leave through a camp 400 m from the site, not through the far gate, or almost no raid on a wall succeeds.
- 2026-12-22: Wall upkeep climbs with the key parts within reach of a store, and stores closer than 250 m count as one. Spreading out is cheaper than one big site.
- 2026-12-22: A site holds at most three defence tools, and every tool has something that beats it.
- 2026-12-22: Not solved: solo players and pairs have no real choice between raiding and guarding, and a key part is far cheaper to replace than the raid model assumes.
- 2026-12-22: The raids crate says who may do what and answers with outcomes; the world checks reach, moves the things and carries the outcomes out in the same step. A raider only starts to pull a key part, the server's tick finishes it.
- 2026-12-22: Limits like "one key part a day" count the last 24 hours, not a calendar day, so nobody loses two parts around midnight.
- 2026-12-22: A raid that is called off counts for nothing: not for the limits, not for the bonus, not as leaving early. Time in which a world stood still is never held against a team.
- 2026-12-22: Going out counts for the bonus after five minutes on the other side or by dying there, so one step through the portal earns nothing.
- 2026-12-22: One sackful of goods for each raider and raid, however often they cross.
- 2026-12-22: Walls around a new store start weak and become strong in two days while fed. Otherwise building the store anew would cure neglected walls.
- 2026-12-22: Broken walls stand again after the raid. Raids cost a part and some goods, never a rebuilt base.
- 2026-12-22: During a raid nobody builds or takes down walls on the raided team's land, or a damaged wall could be swapped for a whole one. Goods a raider doesn't carry out alive go back to their owners.
- 2026-12-22: When a slow world doesn't get through the whole hour, the missing time is held against nobody.
