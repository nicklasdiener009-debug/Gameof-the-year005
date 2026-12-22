# Decisions: fights and raids, the rules

Details and evidence: `docs/prototypes/combat-raiding/`. All numbers are starting values from computer players and need people to test them.

- 2026-12-22: Only a committed strike wounds. The side is fixed 450 ms before contact with a sword, longer with an axe. Freely timed damage felt random and could change in the last moment.
- 2026-12-22: A guard on the right side, up in time and with stamina left, always stops the blow. Damage is fixed per weapon and body part, there are no dice, and no blow kills from full health.
- 2026-12-22: A hit stops a wind-up, never a committed strike, and what follows from a blow starts for both fighters after the longer of the two delays, at most 300 ms. Other orders gave one side free time: the slower player won 32% or 81% in the model, against about 50% now.
- 2026-12-22: A colour step means 4% more damage and 3% less taken. One step wins 56 to 59% of the model fights, all four together 69%.
- 2026-12-22: Going out to raid gives a small bonus on tier 4 and 5 machines for three played days. A slowdown for teams that stay home was tried and moved few teams while costing peaceful ones 7% of their speed.
- 2026-12-22: Raiders leave through a camp 400 m from the site, not through the far gate, or almost no raid on a wall succeeds.
- 2026-12-22: Wall upkeep climbs with the key parts within reach of a store, and stores closer than 250 m count as one. Spreading out is cheaper than one big site.
- 2026-12-22: A site holds at most three defence tools, and every tool has something that beats it.
- 2026-12-22: Not solved: solo players and pairs have no real choice between raiding and guarding, who mostly rob open mines.
- 2026-12-22: The raids crate says who may do what and answers with outcomes; the world checks reach, moves the things and carries the outcomes out in the same step. A raider only starts to pull a key part, the server's tick finishes it.
- 2026-12-22: Limits like "one key part a day" count the last 24 hours, not a calendar day, so nobody loses two parts around midnight.
- 2026-12-22: A raid that is called off counts for nothing: not for the limits, not for the bonus, not as leaving early. Time in which a world stood still is never held against a team.
- 2026-12-22: Going out counts for the bonus after five minutes on the other side or by dying there, so one step through the portal earns nothing.
- 2026-12-22: One sackful of goods for each raider and raid, however often they cross.
- 2026-12-22: Walls around a new store start weak and become strong in two days while fed. Otherwise building the store anew would cure neglected walls.
- 2026-12-22: Broken walls stand again after the raid. Raids cost a part and some goods, never a rebuilt base.
- 2026-12-22: During a raid nobody builds or takes down walls on the raided team's land, or a damaged wall could be swapped for a whole one. Goods a raider doesn't carry out alive go back to their owners.
- 2026-12-22: When a slow world doesn't get through the whole hour, the missing time is held against nobody.
- 2026-12-22: A parry is an extra beat from a raised guard, in the last 110 ms before contact. Too early, and the guard does not cover for a moment. Before, a guard that was simply up early did better than good timing.
- 2026-12-22: The server counts the lowest delay it measured in the last minutes, so delay that jumps up and down gains nothing. Someone who fakes a steady 100 ms still wins 60% in the model. Not solved.
- 2026-12-22: Key parts stay cheap, so a raider's sack holds half an hour of goods instead of a quarter.
- 2026-12-22: Raiders may take key parts from stores and racks too, not only out of machines, so taking parts out just before signing up hides nothing.
- 2026-12-22: A faked slow connection wins nothing in the model (47 to 52% for every weapon and skill). Strikes take 50 ms longer, so extra time is worth little, and half of the extra time also goes to the other fighter. This replaces the open point about 60% above. A lower cap on the wait hurt honest players and not the cheat.
- 2026-12-22: Half a team that goes raiding gets 70% of the bonus, so leaving a guard costs little and is no duty. One guard cuts how often a pair without an alarm is robbed from 82% to 24%. Pairs still both go most of the time.
- 2026-12-22: Somebody who goes out but never attacks the base counts 60% for the bonus. Otherwise small teams only empty open mines and nobody has to fear for a base.
- 2026-12-22: Reading a saved raid no longer looks at the content, so a changed balance number can't make a save unreadable.
- 2026-12-22: Defence tools have no dice. A tripwire rings for whoever walks through, geese for whoever comes within 12 m (3 m in soft boots), a bell at a blow against a wall, a mirror tower for whoever it sees within 150 m. After going off a tool is quiet for 30 seconds, so somebody else may slip through behind the first. Only the bell is heard in other worlds, and a mirror tower at the same site sends its message along with it. Only the mirror tower says where, and how many it sees.
- 2026-12-22: Everything that beats a tool takes four seconds at the tool, is used up, and is broken off by a hit or a step. Smoke blinds a mirror tower for a minute and bait keeps dogs busy for a minute and a half; everything else holds until the raid is over. After it all tools work again, so nobody rebuilds alarms every day.
- 2026-12-22: A false heart looks like a machine until somebody has pulled at it for the full time. Every refusal is the one a real machine gives, and the world must not tell clients which is which. A touchstone takes four seconds at a real machine too and is used up there, or trying would be free. A false heart costs raiders time and never their one key part.
- 2026-12-22: The homing stone takes one raider home in 20 seconds, once in a raid, without key part and with an empty sack. It is for defending, never a safe way out with loot.
- 2026-12-22: A portcullis shuts for everybody for two minutes when a key part is pulled at its site. It stays shut when the part has left, and opens early when the part is back in its machine or the gate is wedged.
- 2026-12-22: The gravel path is only a sound for players nearby. It raises no alarm and counts as no defence tool for this crate.
- 2026-12-22: Giving the faster fighter half of the extra time is too much in the game's own fight code: an honest slow connection wins only 34 to 39%. A smaller share is being measured. This corrects the entry about the faked connection above.
- 2026-12-22: Goods count as an attack on the base only when they come from the base, not from an open mine. Pulling at a false heart for the full time counts too. Whoever only holds off defenders without striking a wall counts as outside; that is a known gap.
- 2026-12-22: The delay the fight code uses for a player may not follow the rhythm of a fight. Claiming a slow line only while the other one strikes won 58 to 62% for weak fighters in the model; holding on to the higher delay for three seconds or more ended that (47 to 53%).
